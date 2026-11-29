import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import urllib.request

from playwright.sync_api import expect, sync_playwright

from finale_browser_checks import check_slow_record, run_finale


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'app'
CHROMIUM = os.environ.get('JT_TEST_CHROMIUM')


def seed(page):
    return page.evaluate('''async () => {
      const call = async (path, body) => {
        const response = await fetch('/api/v1'+path, body ? {
          method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf,
           'Idempotency-Key': crypto.randomUUID()}, body: JSON.stringify(body)
        } : {});
        const result = await response.json();
        if (!response.ok || result.error) throw Error(JSON.stringify({path,status:response.status,result}));
        return result;
      };
      const {csrf} = await call('/session');
      const workspace = await call('/workspaces', {sample: 'invoice_routing'});
      await call('/domains/approve', {draft_id:workspace.draft.draft_id, base_version:-1, reviewer_name:'Local QA'});
      const {run_id} = await call('/runs', {workspace_id:workspace.workspace_id, reviewer_name:'Local QA'});
      while (!(await call('/runs/'+run_id+'/step', {})).done) {}
      sessionStorage.setItem('jt-workspace',workspace.workspace_id);
      sessionStorage.setItem('jt-run',run_id);
      return {run_id, workspace_id:workspace.workspace_id};
    }''')


def run(browser, url, language):
    ja = language == 'ja'
    context = browser.new_context(viewport={'width': 1280 if ja else 393, 'height': 900})
    page = context.new_page()
    errors = []
    writes = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('request', lambda request: writes.append(request.url) if request.method == 'POST' else None)
    page.goto(url + '/?lang=' + language)
    expect(page.locator('html')).to_have_attribute('lang', language)
    link = page.locator('#entry-recorded-question')
    expect(link).to_be_visible()
    expect(link).to_contain_text('Gemini')
    assert link.get_attribute('href').endswith('?lang=' + language + '#1'), link.get_attribute('href')
    link.click()
    expect(page.locator('#stage')).to_be_visible()
    expect(page.locator('#stage')).to_contain_text('Gemini')
    assert page.url.endswith('?lang=' + language + '#1'), page.url
    assert not writes, writes
    page.go_back()

    ws = seed(page)
    page.reload()
    page.locator('#continue-saved').click()
    expect(page.locator('#saved-work')).to_be_hidden()
    page.locator('button[data-tab="teach"]').click()
    panel = page.locator('#contrast-teach-panel')
    expect(panel).to_be_visible()
    expect(panel.locator('summary').first).to_contain_text('2件' if ja else 'two cases')
    expect(page.locator('#ask')).to_be_visible()
    panel.locator('summary').first.click()
    first = page.locator('#contrast-case-1')
    second = page.locator('#contrast-case-2')
    expect(second).to_be_disabled()
    first.select_option('invoice_routing_dev_04')
    assert second.locator('option[value="invoice_routing_dev_04"]').is_disabled()
    second.select_option('invoice_routing_dev_07')
    assert first.locator('option[value="invoice_routing_dev_01"]').count() == 0
    page.locator('#contrast-action-1').select_option('PROCEED')
    page.locator('#contrast-action-2').select_option('PROCEED')
    submit = page.locator('#contrast-teach-submit')
    checkbox = page.locator('#contrast-same-expert')
    checkbox.check()
    count = len(writes)
    submit.click()
    assert len(writes) == count, writes
    page.locator('#contrast-action-2').select_option('HOLD')
    checkbox.uncheck()
    submit.click()
    assert len(writes) == count, writes
    checkbox.check()
    with page.expect_response(lambda r: r.url.endswith('/api/v1/questions') and r.request.method == 'POST') as queued:
        submit.click()
    assert queued.value.status == 200, queued.value.text()
    assert len(writes) == count + 1, writes
    assert queued.value.json()['question']['affected_dev_case_ids'] == ['invoice_routing_dev_04', 'invoice_routing_dev_07']

    expect(page.locator('#contrast-teach-origin')).to_contain_text('シミュレーション' if ja else 'Simulation')
    expect(page.locator('#contrast-teach-evidence')).to_be_visible()
    expect(page.locator('#contrast-evidence-1')).to_be_visible()
    expect(page.locator('#contrast-evidence-2')).to_be_visible()
    expect(page.locator('#contrast-teach-evidence')).to_contain_text('案件A' if ja else 'Case A')
    expect(page.locator('#contrast-teach-evidence')).to_contain_text('案件B' if ja else 'Case B')
    expect(page.locator('#answer')).to_be_focused()
    page.locator('#contrast-evidence-1 summary').click()
    assert page.locator('#contrast-evidence-1 div').first.is_visible()
    page.locator('#answer').fill('QA unsaved explanation')
    next_lang = 'en' if ja else 'ja'
    page.locator('button[data-workspace-lang="' + next_lang + '"]').first.click()
    expect(page.locator('html')).to_have_attribute('lang', next_lang)
    expect(page.locator('#answer')).to_have_value('QA unsaved explanation')
    expect(page.locator('#contrast-teach-origin')).to_contain_text('Simulation' if ja else 'シミュレーション')
    assert not errors, errors
    print(language, 'home → recorded facts/question, narrow/desktop layout, invalid inputs blocked, real local save, evidence and language switch verified', flush=True)
    context.close()


def run_all(url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROMIUM, headless=True, args=[
            '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-zygote',
        ])
        try:
            check_slow_record(browser, url)
            for language in ('en', 'ja'):
                run(browser, url, language)
                for width in (390, 1280, 1440):
                    run_finale(browser, url, language, width)
        finally:
            browser.close()


if __name__ == '__main__':
    with socket.socket() as server:
        server.bind(('127.0.0.1', 0))
        port = server.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    with TemporaryDirectory(prefix='jt_browser_qa_') as directory:
        env = dict(os.environ, JT_MODE='MOCK', JT_STORE='local', JT_DATA=directory, JT_BUCKET='', GOOGLE_CLOUD_PROJECT='', PORT=str(port))
        with (Path(directory) / 'browser-server.log').open('w') as log:
            process = subprocess.Popen([sys.executable, 'main.py'], cwd=APP, stdout=log, stderr=log, env=env)
            try:
                for _ in range(40):
                    try:
                        assert urllib.request.urlopen(url + '/api/v1/health', timeout=.3).status == 200
                        break
                    except OSError:
                        time.sleep(.1)
                else:
                    raise RuntimeError('Local Flask server did not start')
                run_all(url)
            finally:
                process.terminate()
                process.wait(timeout=5)
