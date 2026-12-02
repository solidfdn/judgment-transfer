"""Bundle the exact public Git passages cited by the bilingual help and examples."""
import argparse
import json
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "app"))
from help_sources import ADDITIONAL_SOURCES, PREFIX, REVISION, STORE, identifier
from help_cases import FAMILIES, _policies
from help_file_scenarios import BASE as FILE_BASE, REASONS


@lru_cache(maxsize=None)
def original(path):
    return subprocess.check_output(["git", "show", f"{REVISION}:{path}"], cwd=REPO)


def cited_passages():
    refs = {}
    def add(url, lang, label):
        if not url.startswith(PREFIX):
            raise ValueError(f"Unexpected revision in {url}")
        labels = refs.setdefault(url, {})
        if lang not in labels or not labels[lang]:
            labels[lang] = label

    for name in ("help_catalog", "help_edge_topics", "help_supplement"):
        catalog = json.loads((STORE.parent / (name + ".json")).read_text())
        assert catalog["revision"] == REVISION
        for entry in catalog["entries"]:
            for lang in ("en", "ja"):
                item = entry[lang]
                for source in item["sources"]:
                    add(source["url"], lang, source["label"])
                add(item["source_url"], lang, "")
    for extra in ADDITIONAL_SOURCES.values():
        for path, en, ja in extra:
            add(PREFIX + path, "en", en)
            ja_path = path.replace("06-changed-amount-en.jpg", "06-changed-amount.jpg")
            add(PREFIX + ja_path, "ja", ja)
    for family in FAMILIES:
        for _, rules in _policies(family):
            for sources in rules.values():
                for (en, ja), url in sources:
                    add(url, "en", en)
                    add(url, "ja", ja)
    for _, _, path in REASONS.values():
        add(FILE_BASE + path, "en", "File registration check")
        add(FILE_BASE + path, "ja", "資料登録の判定箇所")
    return refs


def generate():
    entries = {}
    files = {}
    for url, labels in sorted(cited_passages().items()):
        path, _, anchor = url[len(PREFIX):].partition("#")
        name = Path(path).name
        raw = original(path)
        record = {"path": path, "anchor": anchor, "labels": labels}
        if path.endswith((".jpg", ".pdf")):
            if path.startswith("app/web/samples/receipts/"):
                if (REPO / path).read_bytes() != raw:
                    raise ValueError("The bundled receipt differs from the pinned original: " + path)
                record["receipt"] = name
            else:
                files[name] = raw
                record["asset"] = name
        else:
            lines = raw.decode("utf-8").splitlines()
            if anchor.startswith("q"):
                start = lines.index(f'<a id="{anchor}"></a>') + 2
                while not lines[start - 1].strip():
                    start += 1
                end = start
                while end < len(lines) and not lines[end].startswith(("<a ", "## ", "[")):
                    end += 1
            elif anchor:
                match = re.fullmatch(r"L(\d+)(?:-L(\d+))?", anchor)
                if match:
                    start, end = int(match[1]), int(match[2] or match[1])
                else:
                    start = next(i for i, line in enumerate(lines, 1)
                                 if line.startswith("#") and line.lstrip("# ").lower().replace(" ", "-") == anchor)
                    end = start
                    while end < len(lines) and not lines[end].startswith("#"):
                        end += 1
            else:
                start, end = 1, len(lines)
            if not 1 <= start <= end <= len(lines):
                raise ValueError("Invalid line range: " + url)
            record.update(start=start, text="\n".join(lines[start-1:end]))
        key = identifier(url)
        if key in entries:
            raise ValueError("Duplicate public passage key.")
        entries[key] = record
    files["index.json"] = (json.dumps(entries, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n").encode()
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = generate()
    if args.check:
        if any(not (STORE / name).is_file() or (STORE / name).read_bytes() != raw for name, raw in files.items()):
            parser.exit(1, "Published citations and packaged evidence differ. Rebuild the source bundle.\n")
    else:
        STORE.mkdir(exist_ok=True)
        for name, raw in files.items():
            (STORE / name).write_bytes(raw)
    print(f"Verified {len(json.loads(files['index.json']))} cited passages.")
