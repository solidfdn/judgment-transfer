import json
import os
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from smoke_contrast_api import Api


def check_stream(directory):
    from adapters.model import Budget, LiveAdapter
    from google.genai import types
    from main import create_app
    from storage.repository import Blobs, LocalRepository

    passed = {}
    def count_tokens(model, contents, config):
        passed['input'] = json.loads(contents.parts[0].text)
        return SimpleNamespace(total_tokens=120)

    async def generate_content_stream(model, contents, config):
        passed['schema'] = config.response_json_schema
        plan = json.dumps({'angle': 'CONDITION', 'focus_field_ids': ['distinct_delivery']})
        async def chunks():
            for fragment in (plan[:12], plan[12:]):
                yield types.GenerateContentResponse(candidates=[types.Candidate(
                    content=types.Content(role='model', parts=[types.Part.from_text(text=fragment)]),
                    finish_reason='STOP' if fragment == plan[12:] else None)],
                    usage_metadata=types.GenerateContentResponseUsageMetadata(prompt_token_count=120, candidates_token_count=23))
        return chunks()

    async def aclose():
        passed['closed'] = True

    repo = LocalRepository(directory)
    blobs = Blobs(directory)
    adapter = LiveAdapter.__new__(LiveAdapter)
    adapter.repo, adapter.blobs, adapter.types, adapter.budget = repo, blobs, types, Budget(repo)
    adapter.client = SimpleNamespace(models=SimpleNamespace(count_tokens=count_tokens))
    adapter._new_stream_client = lambda: SimpleNamespace(
        aio=SimpleNamespace(models=SimpleNamespace(generate_content_stream=generate_content_stream), aclose=aclose),
        close=lambda: None,
    )
    app = create_app(repo=repo, adapter=adapter, blobs=blobs, testing=True)
    api = Api(app.test_client())
    a, b = 'invoice_routing_dev_04', 'invoice_routing_dev_07'
    _, run = api.initialize([a, b])
    api.complete(run)
    saved = api.post('/questions', {'run_id': run, 'initiation': 'contrast', 'same_expert_confirmed': True,
                                    'observations': [{'case_id': a, 'action': 'PROCEED'}, {'case_id': b, 'action': 'HOLD'}]})
    assert saved['comparison']['model_mode'] == 'LIVE'
    assert saved['comparison']['focus_fields'] == ['distinct_delivery']
    assert passed['input']['question_kind'] == 'same_expert_contrast'
    assert [case['case_id'] for case in passed['input']['development_cases']] == [a, b]
    assert [case['observed_action'] for case in passed['input']['development_cases']] == ['PROCEED','HOLD']
    assert set(passed['schema']['properties']) == {'angle','focus_field_ids'}
    assert passed['closed']
    trace = repo.get('traces', saved['trace_id'])
    assert trace['attempts'][0]['chunk_count'] == 2 and trace['attempts'][0]['finish_reason'] == 'STOP', trace['attempts'][0]
    assert trace['attempts'][0]['status'] == 'OK', trace['attempts'][0]
    assert repo.get('budget','global')['calls'] == 1
    print('Actual adapter with local stub count/stream calls passed JSON schema, source scope, trace and budget accounting. No Gemini network call.')


if __name__ == '__main__':
    with TemporaryDirectory(prefix='jt_sdk_qa_') as directory:
        os.environ.update(JT_MODE='MOCK', JT_STORE='local', JT_DATA=directory, JT_BUCKET='', GOOGLE_CLOUD_PROJECT='')
        check_stream(directory)
