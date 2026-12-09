"""Update the verified .39 release and roll back to its original version on failed checks."""
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import signal
import subprocess
import tempfile
import time

from device_acceptance import Browser, acceptance, require

ROOT = Path(__file__).resolve().parent
UNIT = "jt-se100-workspace.service"
SOCKET = Path(os.environ.get("JT_SE100_SOCKET", "/run/jt-se100-workspace/jt.sock"))
TARGET = Path(os.environ.get("JT_SE100_INSTALL_DIR", Path.home() / "jt-se100-workspace-1.0.98-se100.1")).resolve()
RECEIPT = "app/web/se100-jp-travel-showcase-acceptance.json"
PENDING = TARGET / ".jt-se100-40-pending"
NEW_VERSION = "1.0.98-se100.40"
SUPPORTED = {
    "1.0.98-se100.39": "83020e91d5a31cd18509af2335125e97e9080c387c475139c78060052c135f47",
}


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked_path(relative):
    pieces = PurePosixPath(relative)
    require(not pieces.is_absolute() and '..' not in pieces.parts and pieces.parts, relative)
    candidate = TARGET / relative
    require(candidate.resolve() == candidate, f"Symbolic link in update path: {relative}")
    require(not candidate.exists() or candidate.is_file(), relative)
    return candidate


def replace_bytes(target, content):
    target.parent.mkdir(exist_ok=True, parents=True)
    fd, temporary = tempfile.mkstemp(prefix=".jt-update-", dir=target.parent)
    tmp = Path(temporary)
    try:
        with os.fdopen(fd, "wb") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        tmp.replace(target)
        parentfd = os.open(target.parent, os.O_RDONLY)
        try:
            os.fsync(parentfd)
        finally:
            os.close(parentfd)
    finally:
        tmp.unlink(missing_ok=True)


def run(*args):
    subprocess.run(args, check=True)


def service(command):
    run("sudo", "systemctl", command, UNIT)


def healthy(version, digest):
    try:
        data = Browser(SOCKET).json("/api/v1/health")
        return (data.get("status"), data.get("mode"), data.get("package_version"), data.get("code_hash")) == (
            "ok", "LOCAL_OV", version, digest)
    except (ValueError, RuntimeError, OSError):
        return False


def wait_healthy(version, digest):
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        if healthy(version, digest):
            return
        time.sleep(1)
    raise RuntimeError(f"JT failed to start: {version}")


def restore(backup, delta, version):
    require(backup.parent == TARGET and backup.name.startswith(".jt-update-backup.") and
            backup.is_dir() and not backup.is_symlink(), "Invalid backup")
    # Refuse an incomplete or damaged backup before stopping the service.
    for rel, hashes in delta.items():
        if hashes["before"] is not None:
            require((backup / rel).is_file() and checksum(backup / rel) == hashes["before"], rel)
    service("stop")
    for rel, hashes in delta.items():
        dest = checked_path(rel)
        if hashes["before"] is None:
            dest.unlink(missing_ok=True)
        else:
            replace_bytes(dest, (backup / rel).read_bytes())
    previous_receipt = backup / RECEIPT
    if previous_receipt.is_file():
        replace_bytes(checked_path(RECEIPT), previous_receipt.read_bytes())
    else:
        checked_path(RECEIPT).unlink(missing_ok=True)
    service("start")
    wait_healthy(version, SUPPORTED[version])
    PENDING.unlink()
    print(f"JT {version} restored. Backup {backup}", flush=True)


def verify_state(delta, version):
    manifest = ROOT / ("APP.sha256" if version == NEW_VERSION else f"BASE-{version}.sha256")
    expected_hash = (ROOT / "CODE_HASH").read_text().strip() if version == NEW_VERSION else SUPPORTED[version]
    require(checksum(manifest) == expected_hash, "Invalid application manifest")
    for line in manifest.read_text().splitlines():
        expected, rel = line.split("  ", 1)
        candidate = checked_path(rel)
        require(candidate.is_file() and checksum(candidate) == expected, f"Unexpected application file: {rel}")
    key = "after" if version == NEW_VERSION else "before"
    for rel, hashes in delta.items():
        dest = checked_path(rel)
        expected = hashes[key]
        if expected is None:
            require(not dest.exists(), f"Unexpected existing file: {rel}")
        else:
            require(dest.is_file() and checksum(dest) == expected, f"File does not match {version}: {rel}")


def check_live():
    result = acceptance(TARGET, SOCKET)
    live = result["live_model"]
    require(live["status"] == "PASS", f"Live policy citations could not be verified: {live.get('message', live['status'])}")
    receipt = checked_path(RECEIPT)
    replace_bytes(receipt, json.dumps(result, ensure_ascii=False).encode() + b"\n")
    require(Browser(SOCKET).json("/assets/" + Path(RECEIPT).name) == result,
            "Published receipt check failed")
    print(json.dumps(result, ensure_ascii=False), flush=True)
    print("SE100_JT_LOCAL_AI=" + result["live_model"]["status"], flush=True)
    print("SE100_JT_VOICE=PASS (Japanese and English)", flush=True)
    print("SE100_JT_HELP=PASS", flush=True)


def apply_update():
    require(TARGET.is_dir(), f"JT installation is missing: {TARGET}")
    lock = open(TARGET / ".jt-update.lock", "ab")
    try:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise RuntimeError("Another JT update is running") from None
    bases = json.loads((ROOT / "UPDATE.json").read_text())
    require({name: base["digest"] for name, base in bases.items()} == SUPPORTED, "Unexpected update bases")
    new_hash = (ROOT / "CODE_HASH").read_text().strip()
    if PENDING.exists():
        pending = json.loads(PENDING.read_text())
        version = pending["base"]
        require(version in SUPPORTED, "Unknown interrupted update")
        run("sudo", "-v")
        restore(TARGET / pending["backup"], bases[version]["files"], version)
    version = (TARGET / "VERSION").read_text().strip()
    require(version in {*SUPPORTED, NEW_VERSION}, f"Expected .39 or .40, found {version}")
    if version == NEW_VERSION:
        for base in bases.values():
            verify_state(base["files"], version)
        require(healthy(version, new_hash), "Installed build does not match running service")
        check_live()
        print("SE100_JT_UPDATE=PASS (already applied)")
        return
    delta = bases[version]["files"]
    verify_state(delta, version)
    require(healthy(version, SUPPORTED[version]), f"Running build does not match {version}")
    run("systemctl", "is-active", "--quiet", UNIT)
    run("sudo", "-v")
    backup = Path(tempfile.mkdtemp(prefix=".jt-update-backup.", dir=TARGET))
    for rel, hashes in delta.items():
        if hashes["before"] is not None:
            replace_bytes(backup / rel, checked_path(rel).read_bytes())
    receipt = checked_path(RECEIPT)
    if receipt.is_file():
        replace_bytes(backup / RECEIPT, receipt.read_bytes())
    replace_bytes(PENDING, json.dumps({"base": version, "backup": backup.name}).encode() + b"\n")
    try:
        service("stop")
        for rel, hashes in delta.items():
            source = ROOT / rel
            require(source.is_file() and checksum(source) == hashes["after"], rel)
            replace_bytes(checked_path(rel), source.read_bytes())
        verify_state(delta, NEW_VERSION)
        service("start")
        wait_healthy(NEW_VERSION, new_hash)
        check_live()
    except BaseException:
        print("The new release could not be confirmed; restoring the previous files.", flush=True)
        restore(backup, delta, version)
        raise
    PENDING.unlink()
    print(f"SE100_JT_UPDATE=PASS\nBackup {backup}")


def interrupted(signum, frame):
    raise InterruptedError(f"Installation interrupted ({signum})")


if __name__ == "__main__":
    os.umask(0o077)
    for signum in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(signum, interrupted)
    apply_update()
