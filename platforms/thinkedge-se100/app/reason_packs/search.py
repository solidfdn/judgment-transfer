"""SOLIFAN SE100 development kit v1.0 deterministic comparison evaluator."""
from __future__ import annotations

import itertools
from datetime import date, timedelta

class ContractError(ValueError):
    pass


def validate_facts(pack, facts):
    fields = pack["fields"]
    if set(facts) != set(fields):
        raise ContractError("Fact keys must match pack fields exactly")
    values = {}
    for key, spec in fields.items():
        value = facts[key]
        if value is None and spec.get("nullable", False):
            values[key] = None
            continue
        if spec["type"] == "enum":
            if not isinstance(value, str):
                raise ContractError(f"Invalid enum type for {key}")
            value = spec.get("aliases", {}).get(value, value)
            if value not in spec["values"]:
                raise ContractError(f"Invalid enum for {key}")
        elif spec["type"] == "int":
            if type(value) is not int or not spec["min"] <= value <= spec["max"]:
                raise ContractError(f"Invalid integer for {key}")
        elif spec["type"] == "date":
            parsed = parse_date(value)
            if spec.get("max") and parsed > parse_date(spec["max"]):
                raise ContractError(f"Future date for {key}")
        else:
            raise ContractError(f"Unsupported field type for {key}")
        values[key] = value
    return values


def parse_date(value):
    if not isinstance(value, str):
        raise ContractError("Expected ISO date")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ContractError("Invalid calendar date") from exc
    if parsed.isoformat() != value:
        raise ContractError("Expected YYYY-MM-DD")
    return parsed


def operand(expr, facts):
    if expr is None or type(expr) in (str, int):
        return expr
    if isinstance(expr, dict) and set(expr) == {"field"}:
        key = expr["field"]
        if key not in facts:
            raise ContractError(f"Unknown field {key}")
        return facts[key]
    if isinstance(expr, dict) and set(expr) == {"sub"} and len(expr["sub"]) == 2:
        left, right = (operand(arg, facts) for arg in expr["sub"])
        if type(left) is int and type(right) is int:
            return left - right
    if isinstance(expr, dict) and set(expr) == {"age_on"} and len(expr["age_on"]) == 2:
        birth, basis = (parse_date(operand(arg, facts)) for arg in expr["age_on"])
        if basis < birth:
            raise ContractError("Reference date precedes birth")
        return basis.year - birth.year - int((basis.month, basis.day) < (birth.month, birth.day))
    if isinstance(expr, dict) and set(expr) == {"band_start"} and len(expr["band_start"]) == 2:
        age_expr, starts = expr["band_start"]
        age = operand(age_expr, facts)
        if type(age) is not int or not isinstance(starts, list):
            raise ContractError("Invalid band input")
        if not starts or not all(type(item) is int for item in starts) or sorted(set(starts)) != starts:
            raise ContractError("Band starts must be a sorted list of unique integers")
        eligible = [number for number in starts if number <= age]
        if not eligible:
            raise ContractError("No listed band for supplied age")
        return max(eligible)
    raise ContractError("Invalid operand")


def condition(clause, facts):
    a, op, b = clause
    left, right = operand(a, facts), operand(b, facts)
    if left is not None and right is not None and type(left) != type(right):
        raise ContractError("Operands must have the same type")
    if op == "eq":
        return left == right
    if op == "ne":
        return left != right
    if type(left) is int and type(right) is int:
        if op == "le":
            return left <= right
        if op == "ge":
            return left >= right
        if op == "lt":
            return left < right
    raise ContractError("Invalid comparison")


def feasible(pack, facts):
    return all(condition(clause, facts) for clause in pack["feasibility"])


def decide(pack, group, facts, *, hypotheses=None):
    values = validate_facts(pack, facts)
    if not feasible(pack, values):
        raise ContractError("Infeasible fact tuple")
    if group == "approved":
        rules = pack["approved_rules"]
    else:
        if hypotheses is None:
            raise ContractError("Hypotheses must be supplied separately")
        rules = hypotheses[group]
    matched = [r for r in rules if all(condition(c, values) for c in r["when"])]
    if len(matched) != 1:
        raise ContractError(f"Expected exactly one matching rule, got {len(matched)}")
    rule = matched[0]
    result = pack["outcomes"][rule["action"]]
    extra = {key: operand(value, values) for key, value in rule.get("result_fields", {}).items()}
    response = {"rule": rule["id"], "action": rule["action"], "owner": result["owner"],
                "reason": rule["reason"], "refs": rule["refs"], **extra}
    response["decision_key"] = [response.get(key) for key in pack["decision_key_fields"]]
    return response


def comparison(pack, hypotheses, facts):
    return {name: decide(pack, name, facts, hypotheses=hypotheses)
            for name in ("predecessor", "successor")}


def calendar_days(year):
    cursor = date(year, 1, 1)
    days = []
    while cursor.year == year:
        days.append(cursor.isoformat())
        cursor += timedelta(days=1)
    return days


def date_ranges(values):
    spans = []
    for item in sorted(set(values)):
        day = parse_date(item)
        if spans and day - parse_date(spans[-1]["end"]) == timedelta(days=1):
            spans[-1]["end"] = item
        else:
            spans.append({"start": item, "end": item})
    return spans


def witness(pack, hypotheses, history, budget=4096, *, full_year=False):
    """Minimize changed field count; break ties by field order and search-domain order."""
    if type(budget) is not int or budget < 1:
        raise ContractError("Search budget must be a positive integer")
    if not history:
        raise ContractError("At least one observed training case is required")
    for case in history:
        decisions = comparison(pack, hypotheses, case["facts"])
        if any(d["decision_key"] != case["observed_key"] for d in decisions.values()):
            return {"status": "HISTORY_MISMATCH", "case_id": case["id"]}
    anchors = [validate_facts(pack, case["facts"]) for case in history]
    field_names = list(pack["search_domains"])
    domains = [pack["search_domains"][key] for key in field_names]
    audit = {}
    if full_year:
        config = pack.get("calendar_search")
        if not config:
            raise ContractError("No calendar search is defined for this pack")
        date_field, group_field = config["date_field"], config["group_field"]
        years = {parse_date(anchor[date_field]).year for anchor in anchors}
        groups = [anchor[group_field] for anchor in anchors]
        if len(years) != 1 or len(groups) != len(set(groups)):
            raise ContractError("Calendar audit requires one anchor per group from the same year")
        year = years.pop()
        fields = calendar_days(year)
        field_names, domains = [date_field], [fields]
        audit = {"year":year, "dates_per_group":len(fields), "budget":budget,
                 "by_group":{group: {"enumerated":0,"different_dates":[]} for group in groups}}
    candidates = []
    count = 0
    for anchor_id, anchor in enumerate(anchors):
        for index, vector in enumerate(itertools.product(*domains)):
            if count >= budget:
                return {"status": "SEARCH_LIMIT_REACHED", "evaluated_tuples": count}
            count += 1
            if full_year:
                group_audit = audit["by_group"][anchor[group_field]]
                group_audit["enumerated"] += 1
            facts = validate_facts(pack, {**anchor, **dict(zip(field_names, vector))})
            if not feasible(pack, facts):
                continue
            changed = [key for key in field_names if anchor[key] != facts[key]]
            if not changed:
                continue
            decisions = comparison(pack, hypotheses, facts)
            if decisions["predecessor"]["decision_key"] != decisions["successor"]["decision_key"]:
                candidates.append((len(changed), anchor_id, index, facts, changed, decisions))
                if full_year:
                    group_audit["different_dates"].append(facts[date_field])
    if full_year:
        audit["enumerated_tuples"] = count
        for group_audit in audit["by_group"].values():
            different = group_audit.pop("different_dates")
            group_audit["mismatch_days"] = len(different)
            group_audit["ranges"] = date_ranges(different)
    metadata = {"calendar_audit":audit} if full_year else {}
    if not candidates:
        return {"status": "NO_WITNESS_IN_DOMAIN", **metadata}
    _, anchor_id, _, facts, changed, decisions = min(candidates, key=lambda row: row[:3])
    anchor = anchors[anchor_id]
    return {"status": "FOUND", "anchor_id": history[anchor_id]["id"], "facts": facts,
            "diff": {key: [anchor[key], facts[key]] for key in changed},
            "interpretations": decisions, **metadata}


