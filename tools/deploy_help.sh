#!/usr/bin/env bash
# From the verified checkout: bash tools/deploy_help.sh VERSION GIT_COMMIT APPLICATION_SHA256
set -euo pipefail
umask 077
# Use the committed release, even when the working tree has local edits.
repo=$(git -C "${JT_DEPLOY_CHECKOUT:-$PWD}" rev-parse --show-toplevel)
case ${1:-} in
  1.0.105|1.0.106|1.0.107) release_version=$1; shift ;;
  *) echo 'Supply a supported release version: 1.0.105, 1.0.106 or 1.0.107.' >&2; exit 2 ;;
esac
if [[ "$release_version" == "1.0.107" ]]; then
  case ${JT_DEPLOY_PHASE:-} in
    stage|promote) ;;
    *) echo 'Set JT_DEPLOY_PHASE=stage to test the candidate, then promote after testing its voice input.' >&2; exit 2 ;;
  esac
fi
if (( $# > 2 )); then echo 'Usage: bash tools/deploy_help.sh VERSION GIT_COMMIT APPLICATION_SHA256' >&2; exit 2; fi
release_commit=${1:-${JT_RELEASE_COMMIT:-}}
release_digest=${2:-${JT_RELEASE_DIGEST:-}}
if [[ ! "$release_digest" =~ ^[0-9a-f]{64}$ ]]; then echo 'Supply the reviewed application SHA-256.' >&2; exit 2; fi
if [[ ! "$release_commit" =~ ^[0-9a-f]{40}$ || "$(git -C "$repo" rev-parse HEAD)" != "$release_commit" ]]; then
  echo 'The selected checkout does not match the reviewed release commit.' >&2
  exit 1
fi
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/checkout"
git -C "$repo" archive "$release_commit" | tar -x -C "$work/checkout"
cd "$work/checkout"
bash jt verify
JT_RELEASE_VERSION="$release_version" JT_EXPECTED_DIGEST="$release_digest" python3 - <<'PY'
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

PROJECT = 'jt-261013-a79fce'
REGION = 'asia-northeast1'
SERVICE = 'judgment-transfer'
BASE = 'https://judgment-transfer-unql76xapq-an.a.run.app'
VERSION = os.environ['JT_RELEASE_VERSION']
BASELINES = {
    '1.0.105': ('1.0.104', '64a6b187421c0a3b8c367997b5e3c972a904dad4c0aa16ccb4f9d45c336f341a'),
    '1.0.106': ('1.0.105', 'b4a916e82639141fa6ecaf01958c6557048b4ac5d01ccd4e4d1db3e7c0791684'),
    '1.0.107': ('1.0.106', '2cf6874c8893055b80b1f6cabc5ae22b47597f553a39b2fbc34f88d23b37809b'),
}


def release_tag(version, digest):
    return 'help' + version.split('.')[-1] + '-' + digest[:12]


OLD_VERSION, OLD_HASH = BASELINES[VERSION]
PHASE = os.environ.get('JT_DEPLOY_PHASE') if VERSION == '1.0.107' else 'release'
VOICE_ENV = {}
if VERSION == '1.0.107':
    location = os.environ.get('JT_SPEECH_LOCATION', 'us')
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,38}', location) or location == 'global':
        raise ValueError('Supply a Chirp 3 regional location.')
    VOICE_ENV = {'JT_ASK_VOICE_ENABLED': '1', 'JT_SPEECH_LOCATION': location}
OLD_TAG = release_tag(OLD_VERSION, OLD_HASH)
OLD_REVISION = SERVICE + '-' + OLD_TAG
FIXED = 'TRAFFIC_TARGET_ALLOCATION_TYPE_REVISION'
WORKER_PATH = '/internal/review-jobs/dispatch'
REGISTRY = f'{REGION}-docker.pkg.dev/{PROJECT}/cloud-run-source-deploy/{SERVICE}'
API = 'https://run.googleapis.com/v2/'
RESOURCE = f'projects/{PROJECT}/locations/{REGION}/services/{SERVICE}'
CLOUD = ['--project', PROJECT, '--region', REGION]
FIRST_VOICE_IMAGE = REGISTRY + '@sha256:3d6bc6f01d977a4423b1a30d6122d65eda4aad6a866181c4a7c299a0e0ebd695'
FIRST_VOICE_HASH = '73e8c03bf2983abc46de4e76dd3779b86764a54ba3f9f2086728d6c433c62498'
ROWAN_DIGEST = '1622f3e4b215e2b3bc06b23454f9217400dd581260b3da4f1f0370e651755fb9'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def fetch(url, *, method='GET', body=None, headers=None):
    request = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(),
                                     method=method, headers=headers or {})
    with urllib.request.urlopen(request, timeout=35) as response:
        return response.read()


def read_json(url):
    return json.loads(fetch(url))


def gcloud(*args):
    return subprocess.check_output(['gcloud', *args], text=True).strip()


def revision(name):
    return json.loads(gcloud('run', 'revisions', 'describe', name, *CLOUD, '--format=json'))


def tag_url(tag):
    return BASE.replace('https://', f'https://{tag}---', 1)


def check_revision(name, digest, url):
    data = revision(name)
    containers = data['spec']['containers']
    require(len(containers) == 1, 'Unexpected container layout.')
    env = {v['name']: v.get('value') for v in containers[0]['env']}
    require(env.get('JT_CODE_HASH') == digest and env.get('JT_REVIEW_WORKER_URL') == url + WORKER_PATH,
            'The revision hash or its signed queue worker target differs from the expected revision.')
    image = data['status']['imageDigest']
    require(re.fullmatch(re.escape(REGISTRY) + r'@sha256:[a-f0-9]{64}', image),
            'Unexpected source image registry or digest.')
    return image


def stable_env(container):
    entries = container.get('env', [])
    require(len({e['name'] for e in entries}) == len(entries), 'Duplicate environment entries.')
    return {e['name']:e for e in entries if e['name'] not in ('JT_CODE_HASH','JT_REVIEW_WORKER_URL')}


def runtime_config(name, exclude=()):
    spec = revision(name)['spec']
    require(len(spec['containers']) == 1, 'Unexpected container layout.')
    container = spec['containers'][0]
    container.pop('image')
    container['env'] = {key: value for key, value in stable_env(container).items() if key not in exclude}
    return spec


def run_api(path, body=None):
    # Only the official Cloud Run API receives this short-lived local gcloud credential.
    token = gcloud('auth', 'print-access-token')
    return json.loads(fetch(API + path, method='GET' if body is None else 'PATCH', body=body,
                            headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'}))


def state():
    s = run_api(RESOURCE)
    require(not s.get('reconciling') and s.get('etag'), 'Service is changing. Rerun after reconciliation.')
    require(s.get('traffic') and all(t.get('type') == FIXED and t.get('revision') for t in s['traffic']),
            'A desired target follows LATEST or lacks a revision. Stopping.')
    return s


def active(s):
    targets = [t for t in s['trafficStatuses'] if t.get('percent', 0)]
    require(len(targets) == 1 and targets[0].get('percent') == 100, 'Existing traffic is split. Stopping.')
    return targets[0]['revision'].rsplit('/', 1)[-1]


def tagged(s, tag):
    return next((t for t in s['trafficStatuses'] if t.get('tag') == tag), {})


def patch_service(service, mask, changes):
    op = run_api(RESOURCE + '?updateMask=' + mask,
                 {'name': RESOURCE, 'etag': service['etag'], **changes})
    for _ in range(180):
        if op.get('done'):
            require('error' not in op, 'Cloud Run declined the conditional service update.')
            return
        time.sleep(2)
        op = run_api(op['name'])
    raise RuntimeError('Cloud Run is still reconciling; inspect state before retrying.')


def switch(from_revision, to_revision):
    s = state()
    require(active(s) == from_revision, 'Traffic changed concurrently. Stopping.')
    require(s.get('latestCreatedRevision','').rsplit('/',1)[-1] == candidate,
            'A separate candidate was staged. Inspect before changing traffic.')
    targets = copy.deepcopy(s['traffic'])
    selected = False
    for entry in targets:
        require(entry.get('type') == 'TRAFFIC_TARGET_ALLOCATION_TYPE_REVISION' and entry.get('revision'),
                'An existing target follows latest instead of a fixed revision. Stopping.')
        entry['percent'] = 0
        if entry['revision'].rsplit('/', 1)[-1] == to_revision and not selected:
            entry['percent'] = 100
            selected = True
    require(selected, 'Target revision is not registered.')
    targets = [t for t in targets if t.get('percent') or t.get('tag')]
    patch_service(s, 'traffic', {'traffic': targets})
    require(active(state()) == to_revision, 'The expected traffic update could not be confirmed.')


def check_health(url, version, digest):
    health = read_json(url + '/api/v1/health')
    require((health.get('package_version'), health.get('code_hash'), health.get('mode')) ==
            (version, digest, 'LIVE'), 'Live health differs from the expected version, digest or mode.')


def demo(url):
    record = read_json(url + '/api/v1/demo/expense')
    return {k:record[k] for k in ('scenario_id','cases','source_hash','baseline_run_id','after_run_id',
                                  'holdout_run_id','model_calls')}


class Navigation(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.language = ''
        self.ids = {}
        self.text = []
        self.skip_text = False
        self.links = []
        self.targets = {}
        self.forms = {}
        self.position = 0
        self.feed(html.decode('utf-8'))

    def handle_starttag(self, tag, attrs):
        self.position += 1
        if tag in ('script', 'style'):
            self.skip_text = True
        values = dict(attrs)
        if tag == 'html':
            self.language = values.get('lang', '')
        if 'id' in values:
            self.ids[values['id']] = self.position
        if tag == 'form':
            self.forms[values.get('id')] = values.get('action', '')
        if tag == 'a' and values.get('href'):
            self.links.append((self.position, values['href']))
            self.targets[self.position] = values.get('target', '_self') or '_self'

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.skip_text = False

    def handle_data(self, data):
        if not self.skip_text:
            self.text.append(data)

    def check_product_wording(self):
        require(not re.search(r'決勝|審査員|決勝審査|\b(?:jury|finale|final judging)\b', ' '.join(self.text), re.I),
                f'{self.language}: the product help shows competition-specific wording.')

    def local_links(self, base):
        origin = urllib.parse.urlsplit(base)
        for position, href in self.links:
            link = urllib.parse.urlsplit(urllib.parse.urljoin(base, href))
            if (link.scheme, link.netloc) == (origin.scheme, origin.netloc):
                yield position, link


def check_navigation(url, lang):
    home_url = f'{url}/?lang={lang}'
    help_url = f'{url}/help/?lang={lang}'
    home = Navigation(fetch(home_url))
    page = Navigation(fetch(help_url))
    page.check_product_wording()
    require(any(link.path.rstrip('/') == '/help' and link.fragment == 'ask-jt'
                and urllib.parse.parse_qs(link.query).get('lang', [lang]) == [lang]
                for _, link in home.local_links(home_url)), f'{lang}: no home link to Ask.')
    require(page.language == lang and 'ask-jt' in page.ids and 'what-if' in page.ids
            and page.forms.get('ask-form') == '/api/v1/help/answer'
            and page.forms.get('scenario-form') == '/api/v1/help/scenarios'
            and page.ids['ask-jt'] < page.ids['ask-form'] < page.ids['what-if'] < page.ids['scenario-form'],
            f'{lang}: localized Ask and scenario forms are missing or out of order.')
    if VOICE_ENV:
        require({'ask-voice', 'ask-voice-toggle', 'ask-voice-language', 'ask-voice-cancel',
                 'ask-voice-status'}.issubset(page.ids), f'{lang}: Ask JT voice controls are missing.')
    links = list(page.local_links(help_url))
    require(any(link.path.rstrip('/') == '/help/questions' and
                urllib.parse.parse_qs(link.query).get('lang') == [lang] and page.targets[pos] == '_self'
                for pos, link in links),
            f'{lang}: no path from Ask to browsing the question groups.')
    require(any(link.path == '/' and link.fragment == 'workbench'
                and urllib.parse.parse_qs(link.query).get('lang') == [lang] for _, link in links),
            f'{lang}: missing return link to the localized workbench.')
    require(any(pos > page.ids['scenario-form'] and link.path.rstrip('/') in
                ('/help/materials','/help/approval','/help/compare','/help/resume','/help/troubleshooting')
                for pos, link in links), f'{lang}: no work guide after the scenario form.')
    require(all(urllib.parse.urlsplit(href).hostname not in ('github.com', 'raw.githubusercontent.com')
                for _, href in page.links), f'{lang}: help navigation depends on GitHub.')


def check_question_browse(url, lang):
    location = f'{url}/help/questions?lang={lang}'
    index = Navigation(fetch(location))
    index.check_product_wording()
    require(index.language == lang, 'Wrong language on question index.')
    basics = [link.geturl() for pos, link in index.local_links(location)
              if link.path.rstrip('/') == '/help/questions' and index.targets[pos] == '_self'
              and urllib.parse.parse_qs(link.query).get('group') == ['basics']
              and urllib.parse.parse_qs(link.query).get('lang') == [lang]]
    require(basics, f'{lang}: no same-tab link to the JT basics questions.')
    group = Navigation(fetch(basics[0]))
    group.check_product_wording()
    questions = {}
    for pos, link in group.local_links(basics[0]):
        params = urllib.parse.parse_qs(link.query)
        if (link.path.rstrip('/') == '/help' and link.fragment == 'ask-jt' and
                params.get('lang') == [lang] and params.get('answer')):
            require(group.targets[pos] == '_self', f'{lang}: question opens in a new tab.')
            questions[params['answer'][0]] = link.geturl()
    require(questions and all(re.fullmatch(r'[QGEK][0-9]{2,3}', item) for item in questions),
            f'{lang}: the group does not contain valid, readable questions.')
    selected_id, selected_url = next(iter(questions.items()))
    page = Navigation(fetch(selected_url))
    require(page.language == lang and 'ask-initial' in page.ids,
            f'{lang}: linked question {selected_id} has no initial answer.')
    page = Navigation(fetch(f'{url}/help/?lang={lang}&answer=Q01'))
    require(page.language == lang and 'ask-initial' in page.ids,
            f'{lang}: the linked Rowan answer is missing on first page load.')
    return page


def check_evidence(url, lang, page, sources):
    location = f'{url}/help/?lang={lang}&answer=Q01'
    links = {link.geturl() for pos, link in page.local_links(location) if page.targets[pos] == '_self'}
    record = next((source for source in sources if source['url'].endswith('/rowan-review.json#L1-L75')), None)
    require(record and record.get('read_url'), f'{lang}: no in-app link to the two original review records.')
    viewer = urllib.parse.urljoin(location, record['read_url'])
    require(viewer in links and re.fullmatch(r'/help/sources/[a-f0-9]{32}', urllib.parse.urlsplit(viewer).path),
            f'{lang}: the evidence link is missing or opens outside the answer tab.')
    with urllib.request.urlopen(viewer, timeout=35) as response:
        resolved = urllib.parse.urlsplit(response.geturl())
        require(resolved.netloc == urllib.parse.urlsplit(url).netloc and resolved.scheme == 'https',
                f'{lang}: the evidence viewer redirects outside JT.')
        body = response.read()
    require(b'MH-7614' in body and b'Rowan Ellis' in body, f'{lang}: the cited Rowan record is unavailable.')


def check_release_answers(url, lang, ask):
    comparison = 'NotebookLMとJTは何が違うの？' if lang == 'ja' else 'How is JT different from NotebookLM?'
    receipt = ('初めて使います。領収書の原本はどこで開けますか' if lang == 'ja'
               else 'How does someone using the app for the first time find the original receipt?')
    for key, query in (('Q04', comparison), ('Q24', 'Q24'), ('Q31', receipt)):
        response = ask(query)
        matches = response.get('matches', [])
        require(response.get('status') == 'answered' and len(matches) == 1 and matches[0]['id'] == key,
                f'{lang}: the query did not resolve to {key}.')
        location = f'{url}/help/?lang={lang}&answer={key}'
        page = Navigation(fetch(location))
        require(page.language == lang and 'ask-initial' in page.ids, f'{lang}: the shared {key} answer is missing.')
        links = {link.geturl() for pos, link in page.local_links(location) if page.targets[pos] == '_self'}
        sources = matches[0]['sources']
        require(any(urllib.parse.urljoin(location, source['read_url']) in links for source in sources),
                f'{lang}: no in-app evidence link on {key}.')
        if key == 'Q31':
            receipt_source = next((source for source in sources if source['url'].endswith('/USD-261002.pdf')), {})
            pdf_url = urllib.parse.urljoin(location, receipt_source.get('read_url', ''))
            require(pdf_url in links and urllib.parse.urlsplit(pdf_url).fragment == 'page=2',
                    f'{lang}: the receipt link on {key} does not open page 2 in JT.')
            require(fetch(pdf_url) == Path('app/web/samples/receipts/USD-261002.pdf').read_bytes(),
                    f'{lang}: the linked PDF differs from Sam’s original receipt.')


def smoke(url, digest, reference):
    check_health(url, VERSION, digest)
    require(demo(url) == reference, 'Published expense outcomes changed.')
    for lang in ('ja', 'en'):
        check_navigation(url, lang)
        shared = check_question_browse(url, lang)
        def ask(question):
            return read_json(url + '/api/v1/help/answer?' + urllib.parse.urlencode({'lang':lang, 'q':question}))
        if VERSION in ('1.0.106', '1.0.107'):
            check_release_answers(url, lang, ask)
        sample = '手順書に書かれていない判断条件を本当に見つけられるのか' if lang == 'ja' else 'Can Gemini find a decision rule that the procedure never states?'
        rowan = ask(sample)
        require(rowan['status'] == 'answered' and '286' in rowan['matches'][0]['answer'],
                f'{lang}: the Rowan answer changed.')
        check_evidence(url, lang, shared, rowan['matches'][0]['sources'])
        if lang == 'ja':
            typed = ask('ローワンのテストでは、規程に抜けがあると何を根拠に気づいたのでしょう。')
            expected_id, amounts = 'Q01', ['286']
        else:
            typed = ask('In the other Sam reading, did the claimed amount stay the same even after the receipt changed?')
            expected_id, amounts = 'Q06', ['348', '349']
        require(typed['status'] == 'answered' and len(typed['matches']) == 1 and
                typed['matches'][0]['id'] == expected_id and typed['matches'][0]['sources'] and
                all(amount in typed['matches'][0]['answer'] for amount in amounts),
                f'{lang}: natural-language answer or evidence changed.')
        rate = ask('請求書014の契約上の月額報酬はいくらでしたか。' if lang=='ja'
                   else 'For INV-014, what was the monthly rate in its contract?')
        require(rate['status'] == 'answered' and rate['matches'][0]['id'] == 'K115' and
                rate['matches'][0]['sources'], 'Expected sourced sample-contract rate.')
        sam = ask('Q06')
        require(sam['status'] == 'answered' and '349' in sam['matches'][0]['answer'], 'Sam receipt check failed.')
        require(ask('enterprise license cost per month')['status'] == 'unavailable', 'Unexpected price answer.')
        path = url + '/api/v1/help/scenarios?'
        families = read_json(path + 'lang=' + lang)
        require(families['count'] == 2298 and len(families['families']) == 4, 'Scenario catalog changed.')
        for deadline, case_id, action in (('120m', 'SUP-005', 'route_high'), ('121m', 'SUP-008', 'route_standard')):
            facts = dict(lang=lang, family='support', verified='yes', interrupted='yes', affected_users='19',
                         time_critical='yes', hours_to_deadline=deadline, workaround='no')
            case = read_json(path + urllib.parse.urlencode(facts))
            saved = read_json(path + urllib.parse.urlencode(dict(lang=lang, id=case_id)))
            require(case == saved and case['id'] == case_id and case['before']['action_id'] == 'hold_case'
                    and case['decision']['action_id'] == action and case['sources'],
                    f'{lang}: shared scenario and evaluation differ at the {deadline} boundary.')
    print('Verified bilingual questions, evidence, scenario catalog and saved expense records at', url, flush=True)


def build_image(base_image, tag):
    # Keep the verified baseline runtime, replace the app tree including removed files, restore its UID.
    context = Path('../build')
    context.mkdir()
    shutil.copytree('app', context / 'app')
    shutil.copy('.dockerignore', context)
    dockerfile = f"""FROM {base_image}
USER root
WORKDIR /srv
RUN rm -rf /srv/app
COPY app /srv/app
WORKDIR /srv/app
RUN chgrp -R "$(id -g jt)" /srv/app && chmod -R u=rwX,g=rX,o= /srv/app
USER 10001
RUN d=$(mktemp -d) && JT_MODE=MOCK JT_STORE=local JT_BUCKET= JT_DATA="$d" python -c "import os; from expense_demo_replay import booking_only; booking_only(); from main import app; c=app.test_client(); assert os.geteuid() == 10001 and c.get('/api/v1/health').get_json()['mode'] == 'MOCK' and c.get('/help/?lang=en').status_code == 200 and c.get('/help/?lang=ja').status_code == 200" && rm -rf "$d"
"""
    (context / 'Dockerfile').write_text(dockerfile)
    image = REGISTRY + ':' + tag
    build = Path('../cloudbuild.json')
    build.write_text(json.dumps({'steps':[{'name':'gcr.io/cloud-builders/docker','args':['build','-t',image,'.']}],
        'images':[image], 'options':{'logging':'CLOUD_LOGGING_ONLY'}}))
    account = f'projects/{PROJECT}/serviceAccounts/jt-build@{PROJECT}.iam.gserviceaccount.com'
    print(f'Building v{VERSION} from verified base:', OLD_REVISION, flush=True)
    built = json.loads(gcloud('builds','submit',str(context),*CLOUD,'--config',str(build),
                              '--service-account',account,'--suppress-logs','--format=json','--quiet'))
    results = [r for r in built.get('results',{}).get('images',[]) if r.get('name') == image]
    require(built.get('status') == 'SUCCESS' and len(results) == 1 and
            re.fullmatch(r'sha256:[a-f0-9]{64}',results[0].get('digest','')), 'No immutable build output.')
    return REGISTRY + '@' + results[0]['digest']


manifest = json.loads(Path('package-manifest.json').read_text())
digest = os.environ['JT_EXPECTED_DIGEST']
require(not VOICE_ENV or digest != FIRST_VOICE_HASH,
        'Use the reviewed .107 application digest with the final speech vocabulary.')
require(manifest.get('app_version') == VERSION and manifest.get('code_hash') == digest and
        manifest.get('previous_code_hash') in (OLD_HASH, digest), f'Expected the reviewed {VERSION} release based on {OLD_VERSION}.')
require(hashlib.sha256(Path('Dockerfile').read_bytes()).hexdigest() ==
        'cbf1f12bc86bedcc469ef835f1e8a42433c6a6571d1327727d8d37f11a8046e0' and
        hashlib.sha256(Path('requirements.lock').read_bytes()).hexdigest() ==
        '2d64f9b4f7529fc975c2e2c4d5c3e3298617849b8bd8d28c07e892b22bd8ddeb',
        'Runtime dependencies changed; use a reviewed full build.')
initial = state()
serving = active(initial)
code_tag = release_tag(VERSION, digest)
tag = code_tag + '-' + location if VOICE_ENV else code_tag
candidate = SERVICE + '-' + tag
require(len(candidate) <= 63 and not tag.endswith('-'), 'Invalid region-qualified revision name.')
require(serving in (OLD_REVISION, candidate), f'Serving revision is not the known {OLD_REVISION} or this release candidate.')
candidate_url, old_url = tag_url(tag), tag_url(OLD_TAG)
old_service = tagged(initial, OLD_TAG)
require(old_service.get('uri') == old_url and old_service.get('revision','').rsplit('/',1)[-1] == OLD_REVISION,
        'The previous revision tag differs from its known baseline.')
check_health(old_url, OLD_VERSION, OLD_HASH)
if serving == OLD_REVISION:
    check_health(BASE, OLD_VERSION, OLD_HASH)
base_image = check_revision(OLD_REVISION, OLD_HASH, old_url)
reference = demo(old_url)
rowan = Path('docs/qa/rowan-review.json').read_bytes()
require(hashlib.sha256(rowan).hexdigest() == ROWAN_DIGEST, 'The original Rowan evidence could not be verified.')
def voice_predecessor(service):
    # The first speech revision was tested at zero traffic. Its US candidate
    # shares the immutable image with its Tokyo counterpart.
    first_tag = release_tag(VERSION, FIRST_VOICE_HASH)
    previous_tag = first_tag + '-us'
    previous = tagged(service, previous_tag)
    if not previous:
        return OLD_REVISION, OLD_HASH, old_url, None
    previous_revision = SERVICE + '-' + previous_tag
    previous_url = tag_url(previous_tag)
    require(not previous.get('percent') and previous.get('uri') == previous_url and
            previous.get('revision', '').rsplit('/', 1)[-1] == previous_revision,
            'The prior US speech tag is not the reviewed zero-traffic candidate.')
    check_health(previous_url, VERSION, FIRST_VOICE_HASH)
    previous_image = check_revision(previous_revision, FIRST_VOICE_HASH, previous_url)
    require(previous_image == FIRST_VOICE_IMAGE, 'The prior US speech image digest differs from its verified build.')
    previous_env = stable_env(revision(previous_revision)['spec']['containers'][0])
    require(previous_env.get('JT_ASK_VOICE_ENABLED', {}).get('value') == '1' and
            previous_env.get('JT_SPEECH_LOCATION', {}).get('value') == 'us' and
            runtime_config(previous_revision, VOICE_ENV) == runtime_config(OLD_REVISION, VOICE_ENV),
            'The prior US speech candidate differs from its reviewed runtime configuration.')
    original = tagged(service, first_tag)
    original_revision = SERVICE + '-' + first_tag
    require(original.get('uri') == tag_url(first_tag) and not original.get('percent') and
            original.get('revision', '').rsplit('/', 1)[-1] == original_revision and
            check_revision(original_revision, FIRST_VOICE_HASH, tag_url(first_tag)) == previous_image,
            'The prior US speech candidate does not use the verified original image.')
    return previous_revision, FIRST_VOICE_HASH, previous_url, previous_image


if not tagged(initial, tag):
    require(PHASE != 'promote', 'Stage and verify this exact candidate before promoting.')
    require(serving == OLD_REVISION, 'Unexpected route before staging.')
    predecessor, predecessor_hash, predecessor_url, previous_image = (
        voice_predecessor(initial) if VOICE_ENV else (OLD_REVISION, OLD_HASH, old_url, None))
    latest = initial.get('latestCreatedRevision','').rsplit('/',1)[-1]
    ready = initial.get('latestReadyRevision','').rsplit('/',1)[-1]
    require(latest == predecessor and ready == predecessor,
            'Another revision is staged. Inspect it before deployment.')
    prior_container = run_api(RESOURCE + '/revisions/' + predecessor)['containers'][0]
    if previous_image:
        require(prior_container.get('image') == previous_image,
                'The previous speech revision does not reference the verified image.')
    built_image = build_image(base_image, tag)
    s = state()
    require(s['etag'] == initial['etag'] and active(s) == OLD_REVISION,
            'Service changed during build. No revision staged.')
    # One ETag-guarded template+traffic PATCH stages the named revision with a zero-traffic tag.
    # Service-level settings, IAM, runtime account, queue config and secret references are preserved.
    template = copy.deepcopy(s['template'])
    require(len(template['containers']) == 1, 'Unexpected service container count.')
    container = template['containers'][0]
    env = {entry['name']: entry for entry in container.get('env', [])}
    binding = (env.get('JT_CODE_HASH',{}).get('value'),env.get('JT_REVIEW_WORKER_URL',{}).get('value'))
    expected_binding = (predecessor_hash, predecessor_url + WORKER_PATH)
    require(binding == expected_binding and stable_env(container) == stable_env(prior_container)
            and (not previous_image or container.get('image') == previous_image),
            'Template bindings or unrelated environment differ from the verified runtime.')
    container['image'] = built_image
    env['JT_CODE_HASH']['value'] = digest
    env['JT_REVIEW_WORKER_URL']['value'] = candidate_url + WORKER_PATH
    for name, value in VOICE_ENV.items():
        env[name] = {'name': name, 'value': value}
    container['env'] = list(env.values())
    template['revision'] = candidate
    traffic = copy.deepcopy(s['traffic'])
    traffic.append({'type':FIXED, 'revision':candidate, 'tag':tag, 'percent':0})
    patch_service(s,'template,traffic',{'template':template,'traffic':traffic})
else:
    built_image = None
s = state()
require(s.get('latestCreatedRevision','').rsplit('/',1)[-1] == candidate and
        s.get('latestReadyRevision','').rsplit('/',1)[-1] == candidate, 'Candidate is not latest and ready.')
require(active(s) == serving, 'Traffic changed during staging or resume.')
target = tagged(s,tag)
require(target.get('uri') == candidate_url and target.get('revision','').rsplit('/',1)[-1] == candidate,
        'Candidate tag does not resolve to the intended revision.')
resolved_image = check_revision(candidate,digest,candidate_url)
require(runtime_config(candidate, VOICE_ENV) == runtime_config(OLD_REVISION, VOICE_ENV),
        'Candidate changed unrelated runtime settings.')
if VOICE_ENV:
    candidate_env = stable_env(revision(candidate)['spec']['containers'][0])
    require(all(candidate_env.get(k, {}).get('value') == v for k, v in VOICE_ENV.items()),
            'Candidate speech configuration differs from the reviewed settings.')
if built_image is not None:
    require(resolved_image == built_image, 'Candidate differs from the immutable build output.')
if PHASE == 'stage':
    smoke(candidate_url,digest,reference)
    require(active(state()) == serving, 'Traffic changed during candidate checks.')
    print('Candidate verified:', candidate_url, 'Serving:', serving, flush=True)
    raise SystemExit(0)
if serving == OLD_REVISION:
    smoke(candidate_url,digest,reference)
    switch(OLD_REVISION,candidate)
try:
    if serving == candidate:
        smoke(candidate_url,digest,reference)
    require(active(state()) == candidate, 'Traffic changed before final verification.')
    try:
        smoke(BASE,digest,reference)
    except (OSError, RuntimeError):
        time.sleep(3)
        smoke(BASE,digest,reference)
except Exception:
    if active(state()) == candidate:
        switch(candidate,OLD_REVISION)
        check_health(BASE,OLD_VERSION,OLD_HASH)
        print('Restored verified baseline:', OLD_REVISION, flush=True)
    raise
print('Production verified:', candidate, '100%', digest)
PY
