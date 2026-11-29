"""Tracks the inputs that can change a decision within an approved case."""
from core.models import digest


CYCLE_MESSAGE = ('The case would return to decision information it has already used under '
                 'these approved conditions. Review the last action and its ending or next condition.')


def decision_fields(domain):
    fields = set()
    for rule in domain['rules']:
        for condition in rule['when']['all'] + rule['when']['any']:
            fields.add(condition['field_id'])
            if 'rhs_field_id' in condition:
                fields.add(condition['rhs_field_id'])
    return tuple(sorted(fields))


def state_key(fields, case, state):
    # permitted() uses the same merged values, treats missing and null as unknown,
    # and considers numerically equivalent integers and floats equal.
    values = {**case['facts'], **state}
    projection = []
    for field in fields:
        value = values.get(field)
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        projection.append(value)
    return digest(projection)
