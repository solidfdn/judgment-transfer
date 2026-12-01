"""Replay the public file examples against JT's actual source registration method."""
import argparse
import io
import json
import sys
import tempfile
from pathlib import Path

from PIL import Image
from pypdf import PdfWriter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
from core.models import JTError
from help_file_scenarios import PROFILES, REASONS, STATES
from service import Service
from storage.repository import Blobs, LocalRepository

REVISION = "235425cad2a3669573c23bae12e4ce6b784effdc"
OUTPUT = ROOT / "app/fixtures/help_file_checks.json"


def pdf(pages, locked=False):
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(200, 200)
    if locked:
        writer.encrypt("sample-document")
    data = io.BytesIO()
    writer.write(data)
    return data.getvalue()


def samples():
    with Image.new("RGB", (64, 64), "white") as image:
        png, jpg = io.BytesIO(), io.BytesIO()
        image.save(png, "PNG")
        image.save(jpg, "JPEG")
    return {
        "valid-txt": ("procedure.txt", b"Review the file.", "text/plain"),
        "blank-txt": ("empty.txt", b" \n \t", "text/plain"),
        "bad-encoding": ("other.txt", "Source".encode("utf-16"), "text/plain"),
        "empty-txt": ("zero.txt", b"", "text/plain"),
        "oversized-txt": ("large.txt", b"a" * (1024**2 + 1), "text/plain"),
        "valid-pdf": ("receipt.pdf", (ROOT / "docs/qa/AQ-4176.pdf").read_bytes(), "application/pdf"),
        "scanned-pdf": ("unsearchable.pdf", pdf(1), "application/pdf"),
        "locked-pdf": ("locked.pdf", pdf(1, locked=True), "application/pdf"),
        "eleven-pages": ("long.pdf", pdf(11), "application/pdf"),
        "valid-png": ("photo.png", png.getvalue(), "image/png"),
        "corrupt-png": ("wrong.png", jpg.getvalue(), "image/png"),
        "corrupt-jpeg": ("truncated.jpeg", jpg.getvalue()[:-30], "image/jpeg"),
        "valid-video": ("walkthrough.mp4", (ROOT / "app/fixtures/invoice_routing/media/synthetic_invoice_walkthrough_15s.mp4").read_bytes(), "video/mp4"),
        "wrong-mime": ("wrong-type.txt", b"Review the file.", "application/pdf"),
        "unsupported-xlsx": ("sheet.xlsx", b"unsupported file type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    }


def trial(state, sample):
    with tempfile.TemporaryDirectory() as directory:
        repo = LocalRepository(directory)
        svc = Service(repo, Blobs(directory), None)
        wid = "public-help-example"
        ctx = {"owner": "example", "operation": "file-example"}
        ws = {"workspace_id": wid, "owner": ctx["owner"], "source_ids": [], "human_source_ids": [],
              "version": -1, "frozen": False, "status": "EMPTY"}
        repo.put("workspaces", wid, ws)
        for i in range({"four-files": 4, "five-files": 5}.get(state, 0)):
            svc.add_source(wid, "notes.txt", b"Prior file", "text/plain", ctx, source_id=f"prior_{i}")
        if state in ("approved", "frozen"):
            ws = repo.get("workspaces", wid)
            ws.update(version=1, frozen=state == "frozen")
            repo.put("workspaces", wid, ws)
        try:
            svc.add_source(wid, *sample, ctx, source_id="new_file")
        except JTError as error:
            return getattr(error, "file_issue", error.code)
        return "stale" if repo.get("workspaces", wid)["status"] == "STALE" else "accepted"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = samples()
    assert files.keys() == PROFILES.keys()
    results = {name: {state: trial(state, files[name]) for state in STATES} for name in PROFILES}
    assert all(outcome in REASONS for states in results.values() for outcome in states.values())
    body = json.dumps({"revision": REVISION, "results": results}, indent=2, ensure_ascii=False) + "\n"
    if args.check and OUTPUT.read_text(encoding="utf-8") != body:
        raise SystemExit("The published file examples differ from the JT source-registration results.")
    if not args.check:
        OUTPUT.write_text(body, encoding="utf-8")
    print(f"Verified {len(files) * len(STATES)} source-registration examples.")


if __name__ == "__main__":
    main()
