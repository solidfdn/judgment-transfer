"""Read-only, local JT scenario lookup. No model, workspace or action executor."""

import hashlib
import json
import math
import re
from functools import lru_cache
from importlib import import_module
from pathlib import Path

from action_disposition import disposition
from core.models import permitted

REVISION = "235425cad2a3669573c23bae12e4ce6b784effdc"
BASE = f"https://github.com/solidfdn/judgment-transfer/blob/{REVISION}/"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
# Digest of each fixture's original policy, clarified policy and their two
# evidence files at REVISION. Hash sorted filename + NUL + raw file SHA-256.
FAMILIES = {
    "expense": ("EXP", "9b3f0f1bfa32c700e523d29fdfffa12882a2ee2e867ed1cc681a2e75e681aa3c"),
    "invoice": ("INV", "5571cb20f856b6b26b0df106c36dab646d6463686f177a4e27d0e632b5de1122"),
    "support": ("SUP", "2399b604f9a3ed434e2595a674400a0ec7755d2caf259a2392ff9ae2af22a697"),
}
MODE = "fixture_simulation"


def _locale(lang):
    if lang not in ("en", "ja"):
        raise ValueError("Unknown language.")
    return int(lang == "ja")


@lru_cache(maxsize=3)
def _module(family):
    if family not in FAMILIES:
        raise ValueError("Unknown scenario family.")
    return import_module(f"help_case_{family}")


def _count(module):
    return math.prod(len(options) for _, _, _, options in module.FIELDS)


def catalog(lang="en"):
    locale = _locale(lang)
    families = []
    for family in FAMILIES:
        module = _module(family)
        fields = []
        for key, en, ja, options in module.FIELDS:
            fields.append({"id": key, "label": (en, ja)[locale], "options": [
                {"value": slug, "label": (en_name, ja_name)[locale]} for slug, en_name, ja_name in options
            ]})
        families.append({"id": family, "label": module.LABEL[locale], "count": _count(module), "fields": fields})
    return {"revision": REVISION, "mode": MODE, "count": sum(f["count"] for f in families), "families": families}


@lru_cache(maxsize=3)
def _policies(family):
    module = _module(family)
    path = FIXTURES / module.FIXTURE
    filenames = {"domain_v0.json", module.POLICY_FILE, *module.SOURCE_FILES.values()}
    files = {}
    fingerprint = hashlib.sha256()
    for name in sorted(filenames):
        source = path / name
        if name == "domain_v1_reference.json" and not source.is_file():
            # Docker keeps scoring references out of normal workflow directories.
            # The two public help-only copies are verified against the same Git bytes.
            source = FIXTURES / "help_policies" / (module.FIXTURE + ".json")
        data = source.read_bytes()
        fingerprint.update(name.encode("utf-8") + b"\0" + hashlib.sha256(data).digest())
        files[name] = data.decode("utf-8")
    if fingerprint.hexdigest() != FAMILIES[family][1]:
        raise RuntimeError("The practice policies no longer match the cited revision.")
    return tuple(_policy(module, files, name) for name in ("domain_v0.json", module.POLICY_FILE))


def _policy(module, files, name):
    text = files[name]
    domain = json.loads(text)
    root = f"{BASE}app/fixtures/{module.FIXTURE}/"
    lines = text.splitlines()
    default_line = next(n for n, line in enumerate(lines, 1) if '"default_action_id":' in line)
    refs = {}
    for rule in domain["rules"]:
        evidence = []
        for ref in rule["source_refs"]:
            filename = module.SOURCE_FILES[ref["source_id"]]
            match = re.fullmatch(r"(?:line|human):(\d+)", ref["locator"])
            line = int(match[1]) if match else 0
            source_lines = files[filename].splitlines()
            if not (1 <= line <= len(source_lines) and ref["quote"] in source_lines[line - 1]):
                raise RuntimeError("A help scenario's rule no longer matches its source passage.")
            label = (("Original procedure", "元の手順") if filename == "source_sop.txt" else
                     ("Owner’s clarification", "担当者による条件の補足"))
            evidence.append((label, f"{root}{filename}#L{line}"))
        refs[rule["rule_id"]] = evidence
    refs[None] = [
        (("Default action in the policy", "条件に該当しないときの対応"), f"{root}{name}#L{default_line}"),
        (("How JT selects a rule or holds", "JTがルールを選択・保留する条件"), BASE + "app/core/models.py#L160-L179"),
    ]
    return domain, refs


def _case_id(family, rank):
    width = max(3, len(str(_count(_module(family)))))
    return f"{FAMILIES[family][0]}-{rank + 1:0{width}d}"


def _index_choices(module, choices, locale):
    fields = module.FIELDS
    if not isinstance(choices, dict) or set(choices) != {field[0] for field in fields}:
        raise ValueError("Specify exactly one option for each case field.")
    rank = 0
    descriptions = []
    for key, en_label, ja_label, options in fields:
        selection = next(((n, option) for n, option in enumerate(options) if option[0] == choices[key]), None)
        if selection is None:
            raise ValueError("Unknown field option.")
        ordinal, option = selection
        rank = rank * len(options) + ordinal
        label = (en_label, ja_label)[locale]
        descriptions.append(f"{label} {option[locale + 1]}")
    return rank, descriptions


def _run(policy, facts, module, locale):
    domain, refs = policy
    action, rules, _ = permitted(domain, facts)
    outcome = "HOLD" if disposition(domain, action) == "HOLD" else "PROPOSE"
    decision = {"action_id": action, "outcome": outcome, "rule_ids": rules}
    answer = module.ACTIONS[action][locale]
    sources = {}
    for rule in rules or [None]:
        for labels, url in refs[rule]:
            sources[url] = {"url": url, "label": labels[locale]}
    return decision, answer, list(sources.values())


def scenario(family, choices, lang="en"):
    """Evaluate only the selected synthetic case; user workspace state is never loaded."""
    locale = _locale(lang)
    module = _module(family)
    rank, descriptions = _index_choices(module, choices, locale)
    values = module.facts(choices)
    original, clarified = _policies(family)
    before, before_answer, before_sources = _run(original, values, module, locale)
    decision, answer, sources = _run(clarified, values, module, locale)
    # A matched rule that calls for a hold is distinct from a default hold.
    matched = decision["rule_ids"]
    if matched:
        reason = " ".join(dict.fromkeys(module.RULES[key][locale] for key in matched))
    else:
        reason = module.default_reason(choices, values, lang)
    question = ("この条件で次にどう対応しますか。\n" if locale else
                "Given these facts, what is the next action?\n") + "\n".join(descriptions)
    changed = before["action_id"] != decision["action_id"]
    return {"id": _case_id(family, rank), "family": family, "choices": dict(choices), "revision": REVISION,
            "mode": MODE, "question": question, "answer": answer, "reason": reason, "decision": decision,
            "before": {**before, "answer": before_answer, "sources": before_sources},
            "changed": changed, "sources": sources}


def scenario_by_id(identifier, lang="en"):
    if not isinstance(identifier, str):
        raise ValueError("Invalid case ID.")
    match = re.fullmatch(r"(EXP|INV|SUP)-(\d{3,4})", identifier, flags=re.ASCII)
    if not match:
        raise ValueError("Invalid case ID.")
    family = next(name for name, (prefix, _) in FAMILIES.items() if prefix == match[1])
    module = _module(family)
    rank = int(match[2]) - 1
    if not 0 <= rank < _count(module):
        raise ValueError("Case ID outside this family.")
    choices = {}
    for key, _, _, options in reversed(module.FIELDS):
        rank, ordinal = divmod(rank, len(options))
        choices[key] = options[ordinal][0]
    return scenario(family, choices, lang)
