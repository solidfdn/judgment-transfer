#!/usr/bin/env bash
# From the verified checkout: bash tools/deploy_help_104.sh GIT_COMMIT APPLICATION_SHA256
set -euo pipefail
umask 077
# Use the committed release, even when the working tree has local edits.
repo=$(git -C "${JT_DEPLOY_CHECKOUT:-$PWD}" rev-parse --show-toplevel)
if (( $# > 2 )); then echo 'Usage: bash tools/deploy_help_104.sh GIT_COMMIT APPLICATION_SHA256' >&2; exit 2; fi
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
JT_EXPECTED_COMMIT="$release_commit" JT_EXPECTED_DIGEST="$release_digest" python3 - <<'PY'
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
OLD_VERSION = '1.0.103'
OLD_HASH = '6d48398140237afa6611dbd91080208dfc762f4431153685ce7eef16b76bc403'
OLD_TAG = 'help103b-101-6d4839814023'
OLD_REVISION = SERVICE + '-' + OLD_TAG
FIXED = 'TRAFFIC_TARGET_ALLOCATION_TYPE_REVISION'
WORKER_PATH = '/internal/review-jobs/dispatch'
REGISTRY = f'{REGION}-docker.pkg.dev/{PROJECT}/cloud-run-source-deploy/{SERVICE}'
API = 'https://run.googleapis.com/v2/'
RESOURCE = f'projects/{PROJECT}/locations/{REGION}/services/{SERVICE}'
CLOUD = ['--project', PROJECT, '--region', REGION]
SOURCE = 'https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/qa/rowan-review.json'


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


def runtime_config(name):
    spec = revision(name)['spec']
    require(len(spec['containers']) == 1, 'Unexpected container layout.')
    container = spec['containers'][0]
    container.pop('image')
    container['env'] = stable_env(container)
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
        self.links = []
        self.forms = {}
        self.position = 0
        self.feed(html.decode('utf-8'))

    def handle_starttag(self, tag, attrs):
        self.position += 1
        values = dict(attrs)
        if tag == 'html':
            self.language = values.get('lang', '')
        if 'id' in values:
            self.ids[values['id']] = self.position
        if tag == 'form':
            self.forms[values.get('id')] = values.get('action', '')
        if tag == 'a' and values.get('href'):
            self.links.append((self.position, values['href']))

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
    require(any(link.path.rstrip('/') == '/help' and link.fragment == 'ask-jt'
                and urllib.parse.parse_qs(link.query).get('lang', [lang]) == [lang]
                for _, link in home.local_links(home_url)), f'{lang}: no home link to Ask.')
    require(page.language == lang and 'ask-jt' in page.ids and 'what-if' in page.ids
            and page.forms.get('ask-form') == '/api/v1/help/answer'
            and page.forms.get('scenario-form') == '/api/v1/help/scenarios'
            and page.ids['ask-jt'] < page.ids['ask-form'] < page.ids['what-if'] < page.ids['scenario-form'],
            f'{lang}: localized Ask and scenario forms are missing or out of order.')
    links = list(page.local_links(help_url))
    require(any(link.path.rstrip('/') == '/help/questions' and
                urllib.parse.parse_qs(link.query).get('lang') == [lang] for _, link in links),
            f'{lang}: no path from Ask to browsing the question groups.')
    require(any(link.path == '/' and link.fragment == 'workbench'
                and urllib.parse.parse_qs(link.query).get('lang') == [lang] for _, link in links),
            f'{lang}: missing return link to the localized workbench.')
    require(any(pos > page.ids['scenario-form'] and link.path.rstrip('/') in
                ('/help/materials','/help/approval','/help/compare','/help/resume','/help/troubleshooting')
                for pos, link in links), f'{lang}: no work guide after the scenario form.')
    for guide in ('product-qa','jury-qa'):
        require(any(urllib.parse.urlsplit(href).hostname == 'github.com' and
                    urllib.parse.urlsplit(href).path.endswith(f'/docs/qa/{guide}-{lang}.md')
                    for _, href in page.links), f'{lang}: missing {guide}.')


def check_question_browse(url, lang):
    location = f'{url}/help/questions?lang={lang}'
    index = Navigation(fetch(location))
    require(index.language == lang, 'Wrong language on question index.')
    groups = [link for _, link in index.local_links(location)
              if link.path.rstrip('/') == '/help/questions' and
              urllib.parse.parse_qs(link.query).get('group') and
              urllib.parse.parse_qs(link.query).get('lang') == [lang]]
    require(groups, 'No localized question groups on the index.')
    selected = groups[0].geturl()
    group = Navigation(fetch(selected))
    require(any(link.path.rstrip('/') == '/help' and link.fragment == 'ask-jt'
                and urllib.parse.parse_qs(link.query).get('lang') == [lang]
                and re.fullmatch(r'[QGEK][0-9]{2,3}', urllib.parse.parse_qs(link.query).get('answer', [''])[0])
                for _, link in group.local_links(selected)), f'{lang}: no published answer in the selected group.')
    shared = Navigation(fetch(f'{url}/help/?lang={lang}&answer=Q01'))
    require(shared.language == lang and 'ask-initial' in shared.ids
            and any(href.split('#')[0] == SOURCE for _, href in shared.links),
            f'{lang}: shared answer or original evidence is missing from first page load.')


def smoke(url, digest, reference):
    check_health(url, '1.0.104', digest)
    require(demo(url) == reference, 'Published expense outcomes changed.')
    for lang in ('ja', 'en'):
        check_navigation(url, lang)
        check_question_browse(url, lang)
        def ask(question):
            return read_json(url + '/api/v1/help/answer?' + urllib.parse.urlencode({'lang':lang, 'q':question}))
        sample = '手順書に書かれていない判断条件を本当に見つけられるのか' if lang == 'ja' else 'Can Gemini find a decision rule that the procedure never states?'
        rowan = ask(sample)
        require(rowan['status'] == 'answered' and '286' in rowan['matches'][0]['answer'] and
                any(src['url'].split('#')[0] == SOURCE for src in rowan['matches'][0]['sources']),
                f'{lang} missing-rule answer or pinned source changed.')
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


manifest = json.loads(Path('package-manifest.json').read_text())
digest = os.environ['JT_EXPECTED_DIGEST']
commit = os.environ['JT_EXPECTED_COMMIT']
require(manifest.get('app_version') == '1.0.104' and manifest.get('code_hash') == digest and
        manifest.get('previous_code_hash') == OLD_HASH, 'Expected the reviewed 1.0.104 release based on 1.0.103.')
require(hashlib.sha256(Path('Dockerfile').read_bytes()).hexdigest() ==
        'cbf1f12bc86bedcc469ef835f1e8a42433c6a6571d1327727d8d37f11a8046e0' and
        hashlib.sha256(Path('requirements.lock').read_bytes()).hexdigest() ==
        '2d64f9b4f7529fc975c2e2c4d5c3e3298617849b8bd8d28c07e892b22bd8ddeb',
        'Runtime dependencies changed; use a reviewed full build.')
for lang in ('ja', 'en'):
    for guide in ('product-qa', 'jury-qa'):
        name = f'docs/qa/{guide}-{lang}.md'
        raw = 'https://raw.githubusercontent.com/solidfdn/judgment-transfer/' + commit + '/' + name
        require(fetch(raw) == Path(name).read_bytes(), 'Published guide differs: ' + name)
initial = state()
serving = active(initial)
tag = 'help104-' + digest[:12]
candidate = SERVICE + '-' + tag
require(serving in (OLD_REVISION, candidate), 'Serving revision is not the known v103 or this v104 candidate.')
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
raw_source = SOURCE.replace('https://github.com/', 'https://raw.githubusercontent.com/').replace('/blob/', '/')
require(hashlib.sha256(rowan).hexdigest() == '1622f3e4b215e2b3bc06b23454f9217400dd581260b3da4f1f0370e651755fb9'
        and fetch(raw_source) == rowan, 'The original Rowan evidence could not be verified.')
if not tagged(initial, tag):
    require(serving == OLD_REVISION, 'Unexpected route before staging.')
    latest = initial.get('latestCreatedRevision','').rsplit('/',1)[-1]
    ready = initial.get('latestReadyRevision','').rsplit('/',1)[-1]
    require(latest == OLD_REVISION and ready == OLD_REVISION,
            'Another revision is staged. Inspect it before deployment.')
    prior_container = run_api(RESOURCE + '/revisions/' + OLD_REVISION)['containers'][0]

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
    print('Building v1.0.104 from verified base:', OLD_REVISION, flush=True)
    built = json.loads(gcloud('builds','submit',str(context),*CLOUD,'--config',str(build),
                              '--service-account',account,'--suppress-logs','--format=json','--quiet'))
    results = [r for r in built.get('results',{}).get('images',[]) if r.get('name') == image]
    require(built.get('status') == 'SUCCESS' and len(results) == 1 and
            re.fullmatch(r'sha256:[a-f0-9]{64}',results[0].get('digest','')), 'No immutable build output.')
    built_image = REGISTRY + '@' + results[0]['digest']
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
    require(binding == (OLD_HASH, old_url + WORKER_PATH) and stable_env(container) == stable_env(prior_container),
            'Template bindings or unrelated environment differ from the verified runtime.')
    container['image'] = built_image
    env['JT_CODE_HASH']['value'] = digest
    env['JT_REVIEW_WORKER_URL']['value'] = candidate_url + WORKER_PATH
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
require(runtime_config(candidate) == runtime_config(OLD_REVISION), 'Candidate changed unrelated runtime settings.')
if built_image is not None:
    require(resolved_image == built_image, 'Candidate differs from the immutable build output.')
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
