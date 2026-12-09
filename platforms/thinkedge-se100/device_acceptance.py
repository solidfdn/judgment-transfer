"""Exercise the live service with a new browser cookie on the local Unix socket."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
from http.client import HTTPConnection
from http.cookies import SimpleCookie
from html.parser import HTMLParser
import json
from pathlib import Path
import socket
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4


ENDPOINT = "/api/v1/demo/domestic-expense"
PAGE = "/demo/domestic-expense"
PEOPLE = {"JP-001":"引 輝美", "JP-002":"麗 登", "JP-003":"永 愛", "JP-004":"真紅 瑛士"}
EXPECTED = {
    "JP-001": ("ready_for_approval", "ready_for_approval"),
    "JP-002": ("hold_addressee", "ready_for_approval"),
    "JP-003": ("hold_evidence", "hold_evidence"),
    "JP-004": ("return_for_correction", "return_for_correction"),
}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


class LocalConnection(HTTPConnection):
    def __init__(self, path, timeout=8):
        super().__init__("localhost", timeout=timeout)
        self.path = str(path)

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)


class Browser:
    def __init__(self, sock):
        self.sock = sock
        self.cookies = SimpleCookie()
        self.token = ""

    def request(self, path, body=None, *, timeout=8):
        connection = LocalConnection(self.sock, timeout)
        headers = {"Cookie": "; ".join(f"{k}={v.value}" for k, v in self.cookies.items())}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers.update({"Content-Type": "application/json", "X-CSRF-Token": self.token,
                            "Idempotency-Key": uuid4().hex})
        try:
            connection.request("GET" if body is None else "POST", path, data, headers)
            response = connection.getresponse()
            result = response.read()
            for key, value in response.getheaders():
                if key.lower() == "set-cookie":
                    self.cookies.load(value)
            require(response.status == 200, f"{path} HTTP {response.status}")
            return result
        finally:
            connection.close()

    def json(self, path, body=None, *, timeout=8):
        return json.loads(self.request(path, body, timeout=timeout))


class Paths(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.assets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag == "script" and "src" in attrs:
            self.assets.append(attrs["src"])
        if tag == "link" and attrs.get("rel") == "stylesheet" and attrs.get("href"):
            self.assets.append(attrs["href"])


def check_assets(browser, page, platform):
    markup = Paths()
    markup.feed(page)
    for url in markup.assets:
        parsed = urlsplit(url)
        require(not parsed.scheme and not parsed.netloc and parsed.path.startswith("/assets/"),
                f"External or unexpected demo asset: {url}")
        relative = parsed.path.removeprefix("/assets/")
        candidate = (platform / "app/web" / relative).resolve()
        require(candidate.is_relative_to((platform / "app/web").resolve()) and candidate.is_file(), url)
        require(sha256(browser.request(url)).digest() == sha256(candidate.read_bytes()).digest(), url)
    require(any(urlsplit(u).path.endswith(".js") for u in markup.assets), "Missing demo script")


def valid_citation(cite, originals):
    doc = originals.get(cite.get("document_id"))
    line = cite.get("line")
    return (doc is not None and type(line) is int and 1 <= line <= len(doc["lines"]) and
            doc["lines"][line-1] == cite.get("quote"))


def check_model(browser, draft):
    # Separate proof for the optional live inference. Readiness alone cannot verify generation.
    try:
        result = browser.json(ENDPOINT+"/source-question", {"revision":draft["revision"]}, timeout=75)
        require(result.get("method")=="local_openvino" and result.get("trace_id") and result.get("model"), "Model trace missing")
        require(result.get("revision")==draft["revision"], "Unexpected source revision")
        passages = result["passages"]
        require(len(passages)==2 and {p["case_id"] for p in passages}=={"JP-002", "JP-003"}, "Case selection mismatch")
        policy = draft["policy"]
        original_hash = sha256(("\n".join(policy["lines"]) + "\n").encode()).hexdigest()
        for p in passages:
            require(PEOPLE[p["case_id"]]==p["name"], "Unexpected model passage owner")
            require(valid_citation(p["source"], {policy["id"]:policy}) and
                    p["source"].get("version_hash")==original_hash, "Model citation differs from procedure")
            eligible = {(r["document_id"],r["line"]) for r in draft["before"][p["case_id"]]["refs"]}
            require((p["source"]["document_id"],p["source"]["line"]) in eligible, "Citation does not support this case")
        return {"status":"PASS", "method":result["method"], "model":result["model"],
                "elapsed_ms":result.get("elapsed_ms"), "trace_id":result["trace_id"], "passages":passages}
    except (RuntimeError, OSError, KeyError, ValueError, TypeError) as exc:
        return {"status":"UNCONFIRMED", "message":str(exc)}


def check_voice_and_help(browser, platform):
    import time

    require(browser.json("/api/v1/readiness")["capabilities"].get("voice"), "Local voice model is missing")
    shown = browser.request("/help/?lang=ja").decode()
    require("JTに質問する" in shown and "条件を変えて判断を試す" in shown and
            "se100-voice.js" in shown, "Japanese SE100 Help is incomplete")
    require("Ask JT" in browser.request("/help/?lang=en").decode(), "English Help is missing")
    require("音声入力" in browser.request("/help/questions?lang=ja&group=voice").decode(), "Questions list is missing")
    topic = browser.json("/api/v1/help/answer?lang=ja&id=Q10")
    require(topic["status"] == "answered" and "18,600円" in topic["matches"][0]["answer"], "Cited Help answer is missing")
    check_assets(browser, shown, platform)
    for ref in topic["matches"][0]["sources"]:
        require(b"<!doctype html>" in browser.request(ref["read_url"]), "Help citation does not open")
    case = browser.json("/api/v1/help/scenarios?lang=ja&id=EXP-004")
    require(case["changed"] and case["decision"]["action_id"] == "ready_for_approval", "Travel help example does not match the rule engine")
    timings = {}
    for lang, clue in [("ja", "金額"), ("en", "receipt")]:
        wave = Path(__file__).with_name("voice-test-" + lang + ".wav").read_bytes()
        connection = LocalConnection(browser.sock, timeout=55)
        started = time.monotonic()
        try:
            cookies = "; ".join(f"{key}={value.value}" for key, value in browser.cookies.items())
            connection.request("POST", "/api/v1/voice/transcribe?lang=" + lang, wave, {
                "Content-Type": "audio/wav", "Cookie": cookies, "Origin": "http://localhost",
                "Idempotency-Key": uuid4().hex, "X-CSRF-Token": browser.token})
            response = connection.getresponse()
            require(response.status == 200 and clue in json.loads(response.read())["text"].lower(),
                    "Local transcription failed: " + lang)
        finally:
            connection.close()
        timings[lang] = round(time.monotonic() - started, 2)
    return {"voice": {"status": "PASS", "language_seconds": timings}, "help": "PASS"}


def acceptance(platform, sock):
    browser = Browser(sock)
    version = (platform / "VERSION").read_text().strip()
    hash_value = (platform / "CODE_HASH").read_text().strip()
    health = browser.json("/api/v1/health")
    require((health["package_version"], health["code_hash"], health["mode"], health["status"])
            == (version, hash_value, "LOCAL_OV", "ok"), "Unexpected live service")
    require(browser.json("/api/v1/readiness").get("status") == "ready", "Device is not ready")
    home = Paths()
    home_text = browser.request("/?lang=ja").decode()
    home.feed(home_text)
    require(any(urlsplit(u).path == PAGE for u in home.links), "Japanese home has no demo link")
    linked = {case_id for u in home.links if urlsplit(u).path == PAGE
              for case_id in parse_qs(urlsplit(u).query).get("case", [])}
    require(linked == PEOPLE.keys(), "Missing named home deep links")
    require(all(name in home_text for name in PEOPLE.values()), "Missing applicant names on home page")
    for cid in PEOPLE:
        browser.request(PAGE+"?case="+cid)
    demo_markup = browser.request(PAGE).decode()
    require("本人の立替金額が分かりますか？" in demo_markup, "Updated receipt comparison heading not found")
    require(all(f'id="{name}"' in demo_markup for name in
                ("compare-amount", "same-amount-comparison", "replay-table")), "Comparison presentation incomplete")
    require(demo_markup.index('class="compare-detail"') < demo_markup.index('id="replay-table"'),
            "Selected-case comparison must precede the complete list")
    check_assets(browser, demo_markup, platform)
    guide = "/assets/demo/jp-travel-stage-guide.pdf"
    require(guide in demo_markup, "Presentation guide has no link")
    guide_bytes = browser.request(guide)
    require(guide_bytes.startswith(b"%PDF-") and
            sha256(guide_bytes).digest()==sha256((platform/"app/web/demo/jp-travel-stage-guide.pdf").read_bytes()).digest(),
            "Presentation guide was not served")
    browser.token = browser.json("/api/v1/session")["csrf"]
    feature_check = check_voice_and_help(browser, platform)
    original_workspaces = browser.json("/api/v1/workspaces")["workspaces"]
    require(not original_workspaces, "Acceptance session is not isolated")
    draft = browser.json(ENDPOINT)
    require(draft["after"] is None and draft["approval"] is None, "Unexpected preexisting approval")
    require(draft["default_case_id"] == "JP-002", "Unexpected selected case")
    require({case["id"]:case["name"] for case in draft["cases"]} == PEOPLE, "Unexpected applicants")
    documents = {doc["id"]:doc for case in draft["cases"] for doc in case["documents"]}
    documents.update({draft[key]["id"]:draft[key] for key in ("policy", "supplement")})
    require(len(documents)==18, "Expected 16 case originals and two procedure sources")
    model_check = check_model(browser, draft)
    approved = browser.json(ENDPOINT + "/approve", {"revision": draft["revision"], "confirmed": True})
    try:
        require(bool(approved["approval"]), "Approval was not recorded")
        saved = browser.json(ENDPOINT)
        require(saved["after"] == approved["after"] and saved["approval"] == approved["approval"],
                "Approved demo did not reopen")
        for cid, expected in EXPECTED.items():
            a, b = saved["before"][cid], saved["after"][cid]
            require((a["action_id"], b["action_id"]) == expected, f"Unexpected decision for {cid}")
            require(a["refs"] and b["refs"] and b["case_refs"] and b["recipient"], f"Missing evidence for {cid}")
            for result in (a,b):
                for cite in result["refs"] + result["case_refs"]:
                    require(valid_citation(cite, documents), f"Original citation mismatch for {cid}")
        probe = browser.json(ENDPOINT + "/evaluate", {"case_id": "JP-002", "claim_yen": 18601,
                                                      "revision": approved["revision"]})
        require(probe["before"]["action_id"] == probe["after"]["action_id"] == "return_for_correction",
                "Changed yen claim did not return for correction")
        statement = browser.json(ENDPOINT + "/statement", {"case_id":"JP-003", "revision":approved["revision"]})
        require(statement["claim_yen"]==18600 and statement["before"]["action_id"]=="hold_evidence" and
                statement["after"]["action_id"]=="ready_for_approval", "Additional payment evidence did not resolve case")
        evidence = browser.json(ENDPOINT + "/statement")
        require(statement["document"]==evidence and statement["name"]==PEOPLE["JP-003"], "Statement identity mismatch")
        exported = {f"01_元の手順/{draft['policy']['title']}.txt":draft['policy'],
                    f"02_担当者の補足/{draft['supplement']['title']}.txt":draft['supplement'],
                    f"04_追加提出/JP-003/{evidence['title']}.txt":evidence}
        for person in draft["cases"]:
            for doc in person["documents"]:
                exported[f"03_案件原本/{person['id']}/{doc['title']}.txt"] = doc
        with ZipFile(BytesIO(browser.request(PAGE+"/materials.zip"))) as materials:
            require(len(materials.namelist())==19 and set(materials.namelist())==exported.keys(), "Originals archive contains unexpected files")
            for rel, doc in exported.items():
                require(materials.read(rel)==("\n".join(doc['lines'])+"\n").encode(), "Original bytes mismatch: "+rel)
        resolved_refs = [r for r in statement["after"]["case_refs"] if r["document_id"]==evidence["id"]]
        require(resolved_refs and all(valid_citation(r, {evidence["id"]:evidence}) for r in resolved_refs),
                "Replayed decision does not cite the submitted statement")
        require(browser.json(ENDPOINT) == saved, "Additional evidence changed the original exercise")
        require(browser.json("/api/v1/workspaces")["workspaces"] == original_workspaces,
                "Training evaluation changed regular workspace list")
    finally:
        reset = browser.json(ENDPOINT + "/reset", {"revision": approved["revision"], "confirmed": True})
        require(reset["after"] is None and reset["approval"] is None, "Demo session reset failed")
    return {**feature_check, "outcome":"SE100_JP_TRAVEL_SHOWCASE_PASS","version":version,"code_hash":hash_value,
            "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "cases":len(EXPECTED),"people":PEOPLE,"changed_cases":[cid for cid, pair in EXPECTED.items() if pair[0] != pair[1]],
            "statement_resolved_hold":True, "application":"PASS", "baseline_originals":len(documents), "verified_archive_documents":len(exported),"live_model":model_check,"personal_receipt_yen":18600,"edited_claim_yen":18601,
            "approval_reopened":True,"changed_claim_returned":True,"regular_workspaces_unchanged":True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("platform", type=Path)
    parser.add_argument("socket", type=Path)
    args = parser.parse_args()
    print(json.dumps(acceptance(args.platform, args.socket), ensure_ascii=False))
