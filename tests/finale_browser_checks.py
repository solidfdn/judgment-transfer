"""Browser checks for the public, bilingual finals walkthrough and its source documents."""
from hashlib import sha256
from urllib.parse import urljoin

from playwright.sync_api import expect


POLICY_HASH = '8f1a28de183aebad5e19d97bcfab8b67366b30c61b9394db1a553fe3491e415b'


def assert_layout(page):
    overflow = page.evaluate("""() => {
      const width = document.documentElement.clientWidth;
      if (document.documentElement.scrollWidth <= width + 1) return [];
      return Array.from(document.querySelectorAll('body *'))
        .filter(node => node.getBoundingClientRect().right > width + 1)
        .map(node => node.tagName + '.' + node.className).slice(0, 10);
    }""")
    assert not overflow, (page.url, page.viewport_size, overflow)


def verify_pdf(page, link, expected_filename):
    expect(link).to_be_visible()
    href = link.get_attribute('href')
    assert href.split('#')[0].endswith('/' + expected_filename), href
    response = page.request.get(urljoin(page.url, href))
    assert response.ok and response.body()[:5] == b'%PDF-', (expected_filename, response.status)


def exercise_audience_mode(page, language):
    stage = page.locator('#stage')
    enter = stage.locator('#try-jamie')
    alternatives = stage.get_by_role('button').and_(stage.locator('[data-jamie-route]'))
    for choice in ('manager', 'correct', 'evidence'):
        enter.focus()
        enter.press('Enter')
        expect(alternatives).to_have_count(3)
        expect(stage.get_by_role('heading', name='Casey Lee')).to_have_count(0)
        expect(stage.locator('#jamie-reveal')).to_be_hidden()
        verify_pdf(page, stage.locator('a[href*="USD-261006.pdf"]').first, 'USD-261006.pdf')
        assert_layout(page)
        target = stage.locator(f'button[data-jamie-route="{choice}"]')
        selected_label = target.inner_text()
        target.focus()
        target.press('Space')
        feedback = stage.locator('#jamie-reveal')
        expect(feedback).to_be_focused()
        expect(feedback).to_contain_text(selected_label)
        expect(feedback.locator('figcaption')).to_contain_text('8')
        for amount in ('424', '264', '160'):
            expect(stage).to_contain_text(amount)
        alternate = 'en' if language == 'ja' else 'ja'
        for lang in (alternate, language):
            page.locator(f'button[data-demo-lang="{lang}"]').click()
            expect(page.locator('html')).to_have_attribute('lang', lang)
            expect(feedback).to_be_visible()
            expect(stage.get_by_role('heading', name='Casey Lee')).to_have_count(0)
            assert_layout(page)
        stage.locator('#jamie-finish').click()
        expect(stage.get_by_role('heading', name='Casey Lee')).to_be_visible()
        expect(stage.get_by_role('heading', name='Jamie Patel')).to_be_visible()
        expect(enter).to_be_focused()


def run_finale(browser, base_url, language, width):
    ja = language == 'ja'
    with browser.new_context(viewport={'width': width, 'height': 900}) as context:
        page = context.new_page()
        errors = []
        walkthrough_posts = []

        def track_request(request):
            if request.method == 'POST':
                walkthrough_posts.append(request.url)

        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('request', track_request)
        page.goto(f'{base_url}/assets/demo/index.html?lang={language}#1')
        expect(page.locator('html')).to_have_attribute('lang', language)
        stage = page.locator('#stage')
        expect(stage).to_contain_text('$348.00')
        expect(stage.locator('.recorded-teaching')).to_contain_text('10')
        assert_layout(page)
        receipt = stage.locator('.teaching-materials .receipt-file')
        verify_pdf(page, receipt, 'USD-261002.pdf')
        assert receipt.get_attribute('href').endswith('#page=2')

        source = stage.locator('details[data-evidence-key="source"]')
        source.locator('> summary').click()
        original = source.locator('a[href$="expense_policy.txt"]')
        expect(original).to_be_visible()
        policy = page.request.get(urljoin(page.url, original.get_attribute('href')))
        assert policy.ok and sha256(policy.body()).hexdigest() == POLICY_HASH
        assert_layout(page)

        draft = stage.locator('details[data-evidence-key="rule-comparison"]')
        draft.locator('> summary').click()
        rules = draft.locator('.draft-rules li')
        expect(rules).to_have_count(2)
        expect(rules.nth(0)).to_contain_text('異なる' if ja else 'differs')
        expect(rules.nth(1)).to_contain_text('終了日' if ja else 'Both stay dates')
        expect(draft.locator('.signed-version')).to_contain_text('Shinji Okada')
        ids = draft.locator('details[data-evidence-key="rule-ids"]')
        ids.locator('> summary').click()
        for identifier in ('expense_employee_amount_mismatch', 'expense_employee_complete',
                           'trace_f9f3c07719a34994b3e288b1b45aceca',
                           'trace_52eacc5eecd444069f584491418499c9',
                           'record_8b433f905ca1d8c5d1168acfe18ddbb8'):
            expect(ids).to_contain_text(identifier)
        assert_layout(page)

        with page.expect_popup() as popup:
            stage.locator('.policy-workspace').click()
        workspace = popup.value
        expect(workspace.locator('html')).to_have_attribute('lang', language)
        expect(workspace.locator('#source-list')).to_contain_text('expense_policy.txt')
        assert POLICY_HASH in workspace.locator('#source-list').text_content()
        workspace.close()
        expect(draft.locator('.signed-version')).to_be_visible()

        page.locator('#next').click()
        expect(stage.locator('[data-record]')).to_have_count(4)
        expect(stage.locator('.jt-measures b')).to_have_text(['1', '2'])
        stage.get_by_role('button', name='Jordan Chen', exact=False).click()
        evidence = stage.locator('details[data-evidence="case"]')
        evidence.locator('> summary').click()
        verify_pdf(page, evidence.locator('a[href*="USD-261003-R2"]'), 'USD-261003-R2.pdf')
        assert_layout(page)
        direct = page.locator('#try-jamie-next')
        expect(direct).to_be_visible()
        direct.click()
        expect(stage.locator('#jamie-heading')).to_be_focused()
        expect(stage.locator('#jamie-reveal')).to_be_hidden()
        expect(stage.get_by_role('heading', name='Casey Lee')).to_have_count(0)
        page.locator('#previous').click()
        expect(stage.locator('[data-record]')).to_have_count(4)
        page.locator('#next').click()
        for name, filename, amounts in (('Casey Lee', 'USD-261005.pdf', ('$276.00',)),
                                       ('Jamie Patel', 'USD-261006.pdf', ('$424.00', '$264.00', '$160.00'))):
            card = stage.locator('article').filter(has=page.get_by_role('heading', name=name))
            for amount in amounts:
                expect(card).to_contain_text(amount)
            verify_pdf(page, card.locator('a[href*=".pdf"]'), filename)
        assert_layout(page)
        exercise_audience_mode(page, language)
        assert not walkthrough_posts, walkthrough_posts
        assert not errors, errors
        print(f'Finals walkthrough passed: {language}, {width}px', flush=True)


def check_slow_record(browser, base_url):
    """The saved record is usable while the hosted copy is pending."""
    for scenario in ('question', 'draft', 'offline'):
        with browser.new_context(viewport={'width': 390, 'height': 900}) as context:
            page = context.new_page()
            held = []
            page.route('**/api/v1/demo/expense', lambda route: held.append(route))
            page.goto(base_url + '/assets/demo/index.html?lang=en#1', wait_until='domcontentloaded')
            stage = page.locator('#stage')
            expect(stage.locator('.recorded-teaching')).to_be_visible(timeout=1800)
            page.wait_for_function("performance.getEntriesByType('resource').some(item => item.name.includes('evidence.js'))")
            record = page.evaluate('() => window.JT_DEMO_EVIDENCE')
            if scenario == 'draft':
                comparison = stage.locator('[data-evidence-key="rule-comparison"]')
                summary = comparison.locator('> summary')
                summary.click()
                summary.focus()
                record['guidance_draft'] = {
                    'trace_id': record['guidance_trace_id'],
                    'statements': ['Fixture original A', 'Fixture original B'],
                }
                held[0].fulfill(json=record)
                original = comparison.locator('[data-evidence-key="original-draft"]')
                expect(original.locator('> summary')).to_be_visible()
                expect(summary).to_be_focused()
                original.locator('> summary').click()
                expect(original).to_contain_text('Fixture original A')
                expect(original).to_contain_text('Fixture original B')
            else:
                page.locator('#next').click()
                field = stage.locator('input[type="text"]')
                field.fill('Why did Jordan stay on hold?')
                if scenario == 'offline':
                    held[0].abort('failed')
                else:
                    with page.expect_response(lambda r: r.url.endswith('/api/v1/demo/expense')):
                        held[0].fulfill(json=record)
                expect(field).to_be_focused()
                expect(field).to_have_value('Why did Jordan stay on hold?')
                expect(stage.locator('[data-record]')).to_have_count(4)
                page.locator('#try-jamie-next').click()
                expect(stage.locator('[data-jamie-route]')).to_have_count(3)
            assert_layout(page)
            print('Saved walkthrough available with pending network: ' + scenario, flush=True)
