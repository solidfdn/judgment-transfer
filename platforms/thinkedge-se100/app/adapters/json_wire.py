"""An alternative JSON wire grammar for CPU runtimes with regex-only structured generation.

The application's JSON Schema and domain validators still run after decoding.
Unsupported refinements, such as key-specific patterns, are never treated as
validated merely because the generated text parsed.
"""
import json
import re

STRING = r'"([^"\\\x00-\x1f]|\\["\\/bfnrt]|\\u[0-9a-fA-F]{4})*"'
INTEGER = r'-?(0|[1-9][0-9]*)'
NUMBER = INTEGER + r'(\.[0-9]+)?([eE][+-]?[0-9]+)?'


def pattern(shape):
    def literal(value):
        # Escape only true regex metacharacters. Some runtime regex parsers
        # reject unnecessary escapes for spaces, hyphens, and Unicode letters.
        raw=json.dumps(value,ensure_ascii=False,separators=(',',':'))
        return re.sub(r'([\\.\^$*+?{}\[\]|()])',r'\\\1',raw)
    if 'const' in shape:return literal(shape['const'])
    if 'enum' in shape:return '('+'|'.join(literal(v) for v in shape['enum'])+')'
    if 'anyOf' in shape:return '('+'|'.join(pattern(v) for v in shape['anyOf'])+')'
    kind=shape['type']
    if isinstance(kind,list):return '('+'|'.join(pattern({**shape,'type':v}) for v in kind)+')'
    if kind=='object':
        props=shape['properties']
        if set(props)!=set(shape['required']):raise ValueError('Optional object members require native JSON Schema')
        return r'\{'+','.join(literal(k)+':'+pattern(props[k]) for k in props)+r'\}'
    if kind=='array':
        if 'prefixItems' in shape:
            return r'\['+','.join(pattern(v) for v in shape['prefixItems'])+r'\]'
        item=pattern(shape['items']);low=shape.get('minItems',0);high=shape.get('maxItems')
        if high==0:return r'\[\]'
        tail='('+','+item+')'+'{'+str(max(0,low-1))+','+(str(high-1) if high is not None else '')+'}'
        return r'\['+'('+item+tail+')'+('?' if low==0 else '')+r'\]'
    return {'string':STRING,'number':NUMBER,'integer':INTEGER,'boolean':'(true|false)','null':'null'}[kind]
