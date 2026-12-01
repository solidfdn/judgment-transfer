"""Ask the running SE100 service two public comparison questions and time each response."""
import json
import os
import subprocess
import tempfile
import time
import uuid
from pathlib import Path


def main():
    package = Path(__file__).resolve().parent
    socket_path = os.environ.get('JT_SE100_VERIFY_SOCKET', '/run/jt-se100-workspace/jt.sock')
    with tempfile.TemporaryDirectory() as work:
        cookies = Path(work) / 'session'
        cookies.touch(mode=0o600)

        def request(path, body=None, csrf=None):
            command = ['curl', '--silent', '--show-error', '--fail', '--max-time', '20',
                       '--unix-socket', socket_path, '--cookie', str(cookies), '--cookie-jar', str(cookies)]
            if body is not None:
                command += ['-H', 'Content-Type: application/json', '-H', 'X-CSRF-Token: ' + csrf,
                            '-H', 'Idempotency-Key: ' + uuid.uuid4().hex, '--data-binary', '@-']
            response = subprocess.run(command + ['http://localhost/api/v1/' + path],
                                      input=json.dumps(body).encode() if body is not None else None,
                                      stdout=subprocess.PIPE)
            if response.returncode:
                raise SystemExit(f'FAIL JTの応答を取得できませんでした ({path}; curl {response.returncode})')
            return json.loads(response.stdout)

        health = request('health')
        version = (package / 'VERSION').read_text().strip()
        code_hash = (package / 'CODE_HASH').read_text().strip()
        if (health.get('status'), health.get('mode'), health.get('package_version'), health.get('code_hash')) != (
                'ok', 'LOCAL_OV', version, code_hash):
            raise SystemExit('FAIL 配布版と稼働中のSE100の版が一致しません。')
        csrf = request('session')['csrf']
        for question, expected in [('Samの保留の理由は', ('当初は本人宛ての領収書を受け付ける条件がなく', '上長')),
                                   ('Samの申請額はいくらですか？', ('申請額（米ドル）：348',))]:
            start = time.perf_counter()
            result = request('comparison-questions', {'selection': {'kind':'expense_demo'}, 'language':'ja',
                                                       'question':question}, csrf)
            elapsed = (time.perf_counter() - start) * 1000
            if (result.get('method') != 'record_lookup'
                    or [c.get('name') for c in result.get('cases', [])] != ['Sam Rivera']
                    or not all(part in result.get('answer','') for part in expected)):
                raise SystemExit('FAIL 稼働中のSE100がこの質問に期待する記録を返しませんでした。 ' + question)
            print(f'PASS {question} （稼働中のサービス応答 {elapsed:.0f} ミリ秒）')
        print(f'SE100_LIVE_COMPARISON=PASS ({version})')


if __name__ == '__main__':
    main()
