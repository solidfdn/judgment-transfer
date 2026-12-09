"""Prepare the exact SE100 dictation files from local wheels and a Whisper model."""
import argparse
from hashlib import file_digest, sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile


PLATFORM = Path(__file__).resolve().parent
LIBRARY = 'voice/python/'
MODEL = 'voice/ggml-base.bin'


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def check(path, expected):
    if not path.is_file() or digest(path) != expected:
        raise SystemExit(f'File does not match the SE100 voice release: {path}')


def prepare(model, wheels):
    expected = {
        name: checksum
        for checksum, name in (line.split('  ', 1) for line in (PLATFORM / 'APP.sha256').read_text().splitlines())
        if name.startswith('voice/')
    }
    library = {name.removeprefix(LIBRARY): value for name, value in expected.items() if name.startswith(LIBRARY)}
    voice = PLATFORM / 'voice'
    check(model, expected[MODEL])
    for name, checksum in expected.items():
        if name.startswith('voice/LICENSE-'):
            check(PLATFORM / name, checksum)
    pinned = {
        line.rpartition('sha256:')[2]
        for line in (PLATFORM / 'requirements-se100-voice.lock').read_text().splitlines()
        if line
    }
    matching = [path for path in sorted(wheels.glob('*.whl')) if digest(path) in pinned]
    if {digest(path) for path in matching} != pinned:
        raise SystemExit('The three hash-pinned Linux x86-64 Python 3.12 voice wheels are required.')

    # Only files named in the accepted application manifest go into the device library.
    voice.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix='.voice-preparation-', dir=PLATFORM) as stage:
        staging = Path(stage)
        entries = dict(library)
        for wheel in matching:
            with ZipFile(wheel) as archive:
                for name in archive.namelist():
                    if name not in entries:
                        continue
                    data = archive.read(name)
                    if sha256(data).hexdigest() != entries.pop(name):
                        raise SystemExit(f'Wheel entry does not match the SE100 voice release: {name}')
                    dest = staging / 'python' / name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(data)
        if entries:
            raise SystemExit(f'Voice wheels are missing accepted files: {", ".join(sorted(entries))}')
        if (voice / 'python').exists():
            for name, checksum in library.items():
                check(voice / 'python' / name, checksum)
        else:
            (staging / 'python').rename(voice / 'python')
        if (PLATFORM / MODEL).exists():
            check(PLATFORM / MODEL, expected[MODEL])
        else:
            candidate = staging / 'ggml-base.bin'
            copyfile(model, candidate)
            check(candidate, expected[MODEL])
            candidate.rename(PLATFORM / MODEL)
    print('SE100_VOICE_ASSETS=PASS')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path, help='Path to the accepted ggml-base.bin file')
    parser.add_argument('wheels', type=Path, help='Directory with the three hash-pinned voice wheels')
    args = parser.parse_args()
    prepare(args.model, args.wheels)
