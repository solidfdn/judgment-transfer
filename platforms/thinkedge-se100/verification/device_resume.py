"""Reuse the same physical CPU's recorded outputs for identical synthetic verification requests."""
import json
import threading

PACKED = '854403b7468862776de7cb336ca613cb4c6f2a138c961c5f562c8c9e7f21d1e5'
PREVIOUS_SINGLE = '563e1f5dd6f384c98667c0cc84740570f9e076310c846e9a1f4439efd97a3446'
PREVIOUS = 'c2326ff01d19ea13fb5a6c3f29df577635f9b99301e469f706d8d740b5e5936a'


def read_local(path, maximum):
    with path.open('rb') as stream:
        data = stream.read(maximum + 1)
    return json.loads(data) if len(data) <= maximum else {}


def recorded(directory, policy_hash, current_hash):
    result = {}
    if directory is None:
        return result
    for path in sorted(directory.glob('detail-*.json'), key=lambda f: f.stat().st_mtime, reverse=True):
        try:
            detail = read_local(path, 4 * 1024**2)
            rid = detail['run_id']
            if (path.name != 'detail-' + rid + '.json' or detail.get('code_hash') not in (PREVIOUS, PREVIOUS_SINGLE, PACKED, current_hash)
                    or detail.get('synthetic_only') is not True or detail.get('policy_hash') != policy_hash):
                continue
            raw = read_local(directory / ('raw-' + rid + '.json'), 16 * 1024**2)
            if raw['policy_hash'] != policy_hash or raw['run_id'] != rid:
                continue
            visible = {t['trace_id']: t for t in detail['traces']}
            for t in raw['traces']:
                published = visible.get(t['trace_id'])
                if not published or t.get('mode') != 'LOCAL_OV' or t.get('source_checkpoint'):
                    continue
                purpose, settings = t['purpose'], t['settings']
                if (published['purpose'] != purpose or settings.get('device') != 'CPU'
                        or (purpose not in ('draft_catalog','draft_rules_section') and
                            not (purpose == 'extract' and settings.get('max_new_tokens') == 320))):
                    continue
                steps = t.get('attempts') or []
                brief = published.get('attempts') or []
                if (not steps or len(steps) != len(brief) or any(
                        a.get(k) != b.get(k) for a,b in zip(steps,brief)
                        for k in ('status','elapsed_ms','output_chars'))):
                    continue
                if steps[-1].get('status') == 'SUCCEEDED' and isinstance(t.get('result'), dict):
                    output = json.dumps(t['result'], ensure_ascii=False)
                else:
                    if detail['code_hash'] != current_hash:
                        continue
                    diag = t.get('output_diagnostics') or {}
                    output = diag.get('raw_preview')
                    if (steps[-1].get('status') != 'GENERATED' or diag.get('stage') not in ('json_parse','json_schema')
                            or not isinstance(output,str) or len(output) != steps[-1].get('output_chars')):
                        continue
                key = (purpose, settings.get('model'), t.get('prompt_hash'), settings.get('max_new_tokens'))
                result.setdefault(key, (output, {'run_id':rid,'trace_id':t['trace_id'],
                                  'code_hash':detail['code_hash'],'previous_status':steps[-1]['status']}))
        except (OSError, TypeError, ValueError, KeyError):
            continue
    return result


def attach(adapter, cache):
    """Instrument only this isolated test. Production inputs and case reads remain live."""
    from adapters.local_ov import LocalModel, MODEL
    from core.models import JTError, digest
    original = adapter.processor
    state = threading.local()
    counts = {'reused_outputs':0, 'new_inferences':0, 'recovered_parse_outputs':0}
    class ResumeProcessor(LocalModel):
        def __init__(self):
            self.base = original
        @property
        def ready(self):
            return self.base.ready
        def stop(self):
            self.base.stop()
        def __call__(self, prompt, shape, limit, *, timeout=175):
            item = cache.get((state.purpose, MODEL, digest(prompt), limit))
            if item is None:
                counts['new_inferences'] += 1
                return self.base(prompt, shape, limit, timeout=timeout)
            text, state.source = item
            counts['reused_outputs'] += 1
            return text, 0
    generate = adapter.generate
    def keep_provenance(trace, successful):
        if state.source is None:
            return
        trace['source_checkpoint'] = state.source
        if successful and state.source['previous_status'] != 'SUCCEEDED':
            counts['recovered_parse_outputs'] += 1
        for attempt in trace.get('attempts', []):
            attempt['status'] = 'REUSED_VALID' if successful else 'REUSED_REJECTED'
        adapter.repo.put('traces', trace['trace_id'], trace)
    def run(purpose, *args, **kwargs):
        state.purpose, state.source = purpose, None
        try:
            result, trace = generate(purpose,*args,**kwargs)
        except JTError as error:
            if getattr(error,'trace',None):
                keep_provenance(error.trace, False)
            raise
        keep_provenance(trace, True)
        return result,trace
    adapter.processor = ResumeProcessor()
    adapter.generate = run
    return counts
