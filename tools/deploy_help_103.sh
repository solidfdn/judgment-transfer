#!/usr/bin/env bash
# From the release checkout: bash jt03-repair-ship.sh GIT_COMMIT APPLICATION_SHA256
set -euo pipefail
umask 077
# The reviewed wrapper lives outside the checkout. Run it from the release tree.
repo=$(git -C "${JT_DEPLOY_CHECKOUT:-$PWD}" rev-parse --show-toplevel)
if (( $# > 2 )); then echo 'Usage: bash jt03-repair-ship.sh GIT_COMMIT APPLICATION_SHA256' >&2; exit 2; fi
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
from pathlib import Path

PROJECT = 'jt-261013-a79fce'
REGION = 'asia-northeast1'
SERVICE = 'judgment-transfer'
BASE = 'https://judgment-transfer-unql76xapq-an.a.run.app'
BASELINES = {
    '101': ('judgment-transfer-00142-nur', 'a58ea0bbd474e0b93995120a3d80822c609e3cd4298e301c6e864baef5fc7b53', 'help101-a58ea0bb'),
    '102': ('judgment-transfer-help102-fb155bec0733', 'fb155bec07333c6df5196b292d54765293248493400d1e45be2f905a710365da', 'help102-fb155bec0733'),
}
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


def verified_failed_attempt(prior, attempted, attempted_tag, digest):
    original = revision(prior)
    failed = revision(attempted)
    configs = []
    for item in (original, failed):
        spec = copy.deepcopy(item['spec'])
        require(len(spec['containers']) == 1, 'Unexpected baseline or attempted container layout.')
        container = spec['containers'][0]
        if item is failed:
            env = {e['name']:e.get('value') for e in container.get('env', [])}
            require(env.get('JT_CODE_HASH') == digest and env.get('JT_REVIEW_WORKER_URL') ==
                    tag_url(attempted_tag) + WORKER_PATH, 'Prior attempt has unexpected release bindings.')
            require(re.fullmatch(re.escape(REGISTRY) + r'@sha256:[a-f0-9]{64}', container['image']),
                    'Prior attempt does not use an immutable image in the expected registry.')
        container.pop('image')
        container['env'] = stable_env(container)
        configs.append(spec)
    require(configs[0] == configs[1], 'Prior attempt changed unrelated runtime settings.')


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


def smoke(url, digest, reference):
    check_health(url, '1.0.103', digest)
    require(demo(url) == reference, 'Published expense outcomes changed.')
    for lang in ('ja', 'en'):
        require(b'ask-jt' in fetch(url + '/?lang=' + lang) and
                b'id="ask-form"' in fetch(url + '/help/?lang=' + lang), 'Missing JT help entry point.')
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
                f'{lang} v1.0.102 natural-language evidence regression.')
        page = fetch(url + '/help/?lang=' + lang)
        for guide in ('product-qa', 'jury-qa'):
            require(f'docs/qa/{guide}-{lang}.md'.encode() in page, 'Missing bilingual guide link.')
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
        case = read_json(path + urllib.parse.urlencode(dict(lang=lang, family='support', verified='yes',
            interrupted='yes', affected_users='19', time_critical='yes', hours_to_deadline='120m', workaround='no')))
        require(case['before']['action_id'] == 'hold_case' and case['decision']['action_id'] == 'route_high'
                and case['sources'], 'Scenario verification failed.')
    print('Verified bilingual questions, evidence, scenario catalog and saved expense records at', url, flush=True)


manifest = json.loads(Path('package-manifest.json').read_text())
digest = os.environ['JT_EXPECTED_DIGEST']
commit = os.environ['JT_EXPECTED_COMMIT']
require(manifest.get('app_version') == '1.0.103' and manifest.get('code_hash') == digest and
        manifest.get('previous_code_hash') in (BASELINES['102'][1], digest), 'Expected reviewed v103 based on v102.')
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
old_key = None
for key, (prior, _, _) in BASELINES.items():
    if serving in (prior, SERVICE + f'-help103b-{key}-{digest[:12]}'):
        old_key = key
        break
require(old_key is not None, 'Expected the reviewed v101/v102 baseline or this exact v103 candidate.')
old_revision, old_hash, old_tag = BASELINES[old_key]
old_version = '1.0.' + old_key
tag = f'help103b-{old_key}-{digest[:12]}'
failed_tag = f'help103-{old_key}-{digest[:12]}'
failed_revision = SERVICE + '-' + failed_tag
candidate = SERVICE + '-' + tag
candidate_url, old_url = tag_url(tag), tag_url(old_tag)
old_service = tagged(initial, old_tag)
require(old_service.get('uri') == old_url and old_service.get('revision','').rsplit('/',1)[-1] == old_revision,
        'The previous revision tag differs from its known baseline.')
check_health(old_url, old_version, old_hash)
if serving == old_revision:
    check_health(BASE, old_version, old_hash)
base_image = check_revision(old_revision, old_hash, old_url)
reference = demo(old_url)
rowan = Path('docs/qa/rowan-review.json').read_bytes()
raw_source = SOURCE.replace('https://github.com/', 'https://raw.githubusercontent.com/').replace('/blob/', '/')
require(hashlib.sha256(rowan).hexdigest() == '1622f3e4b215e2b3bc06b23454f9217400dd581260b3da4f1f0370e651755fb9'
        and fetch(raw_source) == rowan, 'The original Rowan evidence could not be verified.')
if not tagged(initial, tag):
    require(serving == old_revision, 'Unexpected route before staging.')
    latest = initial.get('latestCreatedRevision','').rsplit('/',1)[-1]
    ready = initial.get('latestReadyRevision','').rsplit('/',1)[-1]
    require(latest in (old_revision, failed_revision) and ready in (old_revision, failed_revision),
            'An unrelated revision is the latest or latest ready revision.')
    attempted = [item for item in initial['traffic'] + initial['trafficStatuses']
                 if item.get('tag') == failed_tag or item.get('revision','').rsplit('/',1)[-1] == failed_revision]
    repairing = latest == failed_revision or bool(attempted)
    if repairing:
        require(attempted and all(item.get('tag') == failed_tag and not item.get('percent', 0)
                    and item.get('revision','').rsplit('/',1)[-1] == failed_revision
                    and item.get('uri', tag_url(failed_tag)) == tag_url(failed_tag) for item in attempted),
                'Prior attempt is not the exact zero-traffic tagged revision.')
        verified_failed_attempt(old_revision, failed_revision, failed_tag, digest)
    else:
        require(latest == old_revision and ready == old_revision, 'Unexpected revision state.')
    prior_container = run_api(RESOURCE + '/revisions/' + old_revision)['containers'][0]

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
    print('Building v1.0.103 from verified base:', old_revision, flush=True)
    built = json.loads(gcloud('builds','submit',str(context),*CLOUD,'--config',str(build),
                              '--service-account',account,'--suppress-logs','--format=json','--quiet'))
    results = [r for r in built.get('results',{}).get('images',[]) if r.get('name') == image]
    require(built.get('status') == 'SUCCESS' and len(results) == 1 and
            re.fullmatch(r'sha256:[a-f0-9]{64}',results[0].get('digest','')), 'No immutable build output.')
    built_image = REGISTRY + '@' + results[0]['digest']
    s = state()
    require(s['etag'] == initial['etag'] and active(s) == old_revision,
            'Service changed during build. No revision staged.')
    # One ETag-guarded template+traffic PATCH stages the named revision with a zero-traffic tag.
    # Service-level settings, IAM, runtime account, queue config and secret references are preserved.
    template = copy.deepcopy(s['template'])
    require(len(template['containers']) == 1, 'Unexpected service container count.')
    container = template['containers'][0]
    env = {entry['name']: entry for entry in container.get('env', [])}
    binding = (env.get('JT_CODE_HASH',{}).get('value'),env.get('JT_REVIEW_WORKER_URL',{}).get('value'))
    allowed = [(old_hash,old_url + WORKER_PATH)]
    if repairing:
        allowed.append((digest,tag_url(failed_tag) + WORKER_PATH))
    require(binding in allowed and stable_env(container) == stable_env(prior_container),
            'Template bindings or unrelated environment differ from verified runtime.')
    container['image'] = built_image
    env['JT_CODE_HASH']['value'] = digest
    env['JT_REVIEW_WORKER_URL']['value'] = candidate_url + WORKER_PATH
    template['revision'] = candidate
    # Retire only the validated failed zero-percent tag. Leave all other routes intact.
    traffic = [copy.deepcopy(t) for t in s['traffic'] if not (repairing and t.get('tag') == failed_tag)]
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
if built_image is not None:
    require(resolved_image == built_image, 'Candidate differs from the immutable build output.')
if serving == old_revision:
    smoke(candidate_url,digest,reference)
    switch(old_revision,candidate)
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
        switch(candidate,old_revision)
        check_health(BASE,old_version,old_hash)
        print('Restored verified baseline:', old_revision, flush=True)
    raise
print('Production verified:', candidate, '100%', digest)
PY
