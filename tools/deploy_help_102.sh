#!/usr/bin/env bash
# Run from a v1.0.102 checkout in Cloud Shell: bash tools/deploy_help_102.sh
set -euo pipefail
umask 077
repo=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/checkout"
git -C "$repo" archive HEAD | tar -x -C "$work/checkout"
cd "$work/checkout"
bash jt verify
python3 - <<'PY'
import copy
import hashlib
import json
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
OLD_REVISION = 'judgment-transfer-00142-nur'
OLD_HASH = 'a58ea0bbd474e0b93995120a3d80822c609e3cd4298e301c6e864baef5fc7b53'
OLD_TAG = 'help101-a58ea0bb'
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


def run_api(path, body=None):
    # Only the official Cloud Run API receives this short-lived local gcloud credential.
    token = gcloud('auth', 'print-access-token')
    return json.loads(fetch(API + path, method='GET' if body is None else 'PATCH', body=body,
                            headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'}))


def state():
    s = run_api(RESOURCE)
    require(not s.get('reconciling') and s.get('etag'), 'Service is changing. Rerun after reconciliation.')
    return s


def active(s):
    targets = [t for t in s['trafficStatuses'] if t.get('percent', 0)]
    require(len(targets) == 1 and targets[0].get('percent') == 100, 'Existing traffic is split. Stopping.')
    return targets[0]['revision'].rsplit('/', 1)[-1]


def tagged(s, tag):
    return next((t for t in s['trafficStatuses'] if t.get('tag') == tag), {})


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
    op = run_api(RESOURCE + '?updateMask=traffic', {'name':RESOURCE, 'etag':s['etag'], 'traffic':targets})
    for _ in range(90):
        if op.get('done'):
            require('error' not in op, 'Cloud Run declined the traffic update.')
            break
        time.sleep(2)
        op = run_api(op['name'])
    else:
        raise RuntimeError('Traffic update has not settled. Rerun to inspect its outcome.')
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
    check_health(url, '1.0.102', digest)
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
digest = manifest['code_hash']
require(manifest.get('app_version') == '1.0.102' and re.fullmatch(r'[0-9a-f]{64}', digest), 'Expected JT 1.0.102.')
tag = 'help102-' + digest[:12]
candidate = SERVICE + '-' + tag
candidate_url = tag_url(tag)
old_url = tag_url(OLD_TAG)
initial = state()
serving = active(initial)
require(serving in (OLD_REVISION, candidate), 'This rollout targets v1.0.101 or this exact candidate only.')
old_service = tagged(initial, OLD_TAG)
require(old_service.get('uri') == old_url and old_service.get('revision', '').rsplit('/',1)[-1] == OLD_REVISION,
        'Previous revision tag differs from the recorded baseline.')
check_health(old_url, '1.0.101', OLD_HASH)
if serving == OLD_REVISION:
    check_health(BASE, '1.0.101', OLD_HASH)
base_image = check_revision(OLD_REVISION, OLD_HASH, old_url)
reference = demo(old_url)
rowan = Path('docs/qa/rowan-review.json').read_bytes()
raw_source = SOURCE.replace('https://github.com/', 'https://raw.githubusercontent.com/').replace('/blob/', '/')
require(hashlib.sha256(rowan).hexdigest() == '1622f3e4b215e2b3bc06b23454f9217400dd581260b3da4f1f0370e651755fb9'
        and fetch(raw_source) == rowan, 'The original Rowan reading evidence could not be verified.')
if not tagged(initial, tag):
    require(serving == OLD_REVISION and initial.get('latestCreatedRevision', '').rsplit('/',1)[-1] == OLD_REVISION,
            'A separate candidate is present. Inspect it before deployment.')
    context = Path('../build')
    context.mkdir()
    shutil.copytree('app', context / 'app')
    shutil.copy('.dockerignore', context)
    (context / 'Dockerfile').write_text(f'FROM {base_image}\nCOPY app /srv/app\n')
    build = Path('../cloudbuild.json')
    image = REGISTRY + ':' + tag
    build.write_text(json.dumps({'steps':[{'name':'gcr.io/cloud-builders/docker','args':['build','-t',image,'.']}],
                                 'images':[image], 'options':{'logging':'CLOUD_LOGGING_ONLY'}}))
    account = f'projects/{PROJECT}/serviceAccounts/jt-build@{PROJECT}.iam.gserviceaccount.com'
    subprocess.run(['gcloud','builds','submit',str(context),*CLOUD,'--config',str(build),
                    '--service-account',account,'--quiet'],check=True)
    s = state()
    require(s['etag'] == initial['etag'] and active(s) == OLD_REVISION, 'Service changed during the build.')
    subprocess.run(['gcloud','run','deploy',SERVICE,*CLOUD,'--image',image,'--revision-suffix',tag,'--tag',tag,
                    '--update-env-vars',f'JT_CODE_HASH={digest},JT_REVIEW_WORKER_URL={candidate_url}{WORKER_PATH}',
                    '--no-traffic','--quiet'],check=True)
s = state()
target = tagged(s,tag)
require(target.get('uri') == candidate_url and target.get('revision','').rsplit('/',1)[-1] == candidate,
        'Candidate tag did not resolve to its pinned revision.')
check_revision(candidate,digest,candidate_url)
smoke(candidate_url,digest,reference)
if active(s) == OLD_REVISION:
    switch(OLD_REVISION,candidate)
try:
    require(active(state()) == candidate, 'Traffic changed before final verification.')
    try:
        smoke(BASE,digest,reference)
    except (OSError, RuntimeError):
        time.sleep(3)
        smoke(BASE,digest,reference)
except Exception:
    if active(state()) == candidate:
        switch(candidate,OLD_REVISION)
        check_health(BASE,'1.0.101',OLD_HASH)
        print('Restored verified v1.0.101.', flush=True)
    raise
print('Production verified:', candidate, '100%', digest)
PY
