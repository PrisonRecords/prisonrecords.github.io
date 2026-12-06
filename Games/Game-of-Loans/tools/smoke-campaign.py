#!/usr/bin/env python3
"""Smoke-test the built opening campaign in English and Spanish.

python -m pip install playwright
python -m playwright install chromium
python tools/smoke-campaign.py --build dist
Supply --browser for an existing Chrome executable and --captures for optional review stills.
"""
import argparse
import json
import shutil
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def game_url(target, lang):
    if target.startswith(('http://', 'https://', 'file://')):
        addr = target
    else:
        path = Path(target).resolve()
        if path.is_dir():
            path /= 'index.html'
        if not path.is_file():
            raise FileNotFoundError(f'Compiled index.html not found: {path}')
        addr = path.as_uri()
    parts = urlsplit(addr)
    location = parts.path if parts.path.endswith('.html') else parts.path.rstrip('/') + '/index.html'
    params = dict(parse_qsl(parts.query), lang=lang)
    return urlunsplit((parts.scheme, parts.netloc, location, urlencode(params), ''))


def run(browser, target, language, mobile, captures):
    size = {'width': 360, 'height': 740} if mobile else {'width': 1366, 'height': 768}
    context = browser.new_context(viewport=size, has_touch=mobile, accept_downloads=True,
                                  reduced_motion='reduce' if mobile else 'no-preference')
    page = context.new_page()
    page.set_default_timeout(6000)
    failures = []
    page.on('pageerror', lambda error: failures.append(str(error)))
    page.goto(game_url(target, language))
    context.set_offline(True)
    body = page.locator('body')

    def at(name):
        assert body.get_attribute('data-scene') == name, (name, body.get_attribute('data-scene'))

    def go(button, destination=None):
        target = page.locator('#' + button)
        if mobile:
            target.tap()
        else:
            target.click()
        if destination:
            at(destination)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'{button}: horizontal overflow'

    def download(button='save'):
        with page.expect_download() as event:
            go(button)
        return json.loads(event.value.path().read_text(encoding='utf-8'))

    def upload(data):
        page.locator('#save-file').set_input_files({
            'name': 'chapter.json', 'mimeType': 'application/json',
            'buffer': json.dumps(data).encode(),
        })

    def still(key):
        if captures:
            captures.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=captures / f'{language}-{key}.png')

    at('title')
    assert page.locator('#play-governor').count() == 0
    go('start', 'creator')
    assert page.locator('#creator-continue').is_disabled()
    go('creator-male')
    go('creator-white')
    go('creator-continue', 'street')
    go('reed', 'blocked')
    go('next', 'choice')
    go('walk', 'walk')
    assert 'Tulsi Gabbard' in page.locator('main').inner_text()
    go('retry', 'choice')
    go('form', 'level')
    go('return', 'sheriffDesk')
    go('sheriff-review' if mobile else 'sheriff-sign', 'sheriffTrace')
    for step in range(3):
        go('sheriff-transfer', 'sheriffTrace' if step < 2 else 'sheriffIdentify')
    go('sheriff-wrong', 'sheriffIdentify')
    go('sheriff-right', 'sheriffRecord')
    assert page.locator('#panel a.source').count() >= 2
    go('sheriff-advance', 'auditDesk')
    go('audit-open', 'auditWarnings')
    # Verify each delivery is visible; a third invocation cannot claim a third delivery.
    for count in (1, 2):
        go('audit-warning', 'auditWarnings')
        assert f'{count} / 3' in page.locator('.delivery-stamp').inner_text()
    before = page.locator('#audit-third')
    before.scroll_into_view_if_needed()
    start = before.bounding_box()
    assert start and (start['width'] > 30)
    if mobile:
        before.tap()
    else:
        # The target escapes on real pointer approach, before an actual third click.
        page.mouse.move(2, 2, steps=20)
        at('auditWarnings')  # Retreating after warning two does not count as a third attempt.
        page.mouse.move(start['x'] + min(15, start['width'] / 4), start['y'] + start['height'] / 2)
    at('auditDodge')
    modal = page.locator('#audit-bug')
    ghost = page.locator('#audit-decoy')
    assert ghost.is_visible() and ghost.is_disabled()
    assert not modal.evaluate('d => d.open'), 'The dodge must be visible before the error modal'
    assert '2 / 3' in page.locator('.delivery-stamp').inner_text()
    page.wait_for_function("document.querySelector('#audit-bug').open", timeout=3500)
    assert page.locator('#audit-close').is_visible() and page.locator('#audit-close').is_enabled()
    assert page.locator('#audit-close').evaluate('b => document.activeElement === b')
    final = ghost.bounding_box()
    assert abs(final['x'] - start['x']) + abs(final['y'] - start['y']) >= 15, 'Third button did not move'
    visible = page.locator('#bug-quote').evaluate('''e=>{
      const r=e.getBoundingClientRect(),d=e.closest('dialog').getBoundingClientRect();
      return e.innerText.trim().length>30 && r.width>100 && r.height>=20 && r.top>=d.top &&
        r.bottom<=d.bottom+1 && r.left>=d.left && r.right<=d.right+1 &&
        d.left>=0 && d.top>=0 && d.bottom<=innerHeight+1 && d.right<=innerWidth+1;
    }''')
    assert visible, 'Audit dialogue copy is clipped from the modal'
    still('audit-error')
    checkpoint = download('audit-save')
    assert checkpoint['role'] == 'auditor' and checkpoint['llcs'] == 2
    assert checkpoint['auditor']['warnings'] == 2 and not checkpoint['auditor']['filed']
    go('audit-close', 'auditRecord')
    assert page.locator('a.source[href*="lla.la.gov"]').count() > 0
    assert page.locator('#panel').inner_text().count('35') >= 1
    still('audit-record')
    go('audit-advance', 'senate')
    go('senate-keep' if mobile else 'senate-raise', 'senateVote')
    go('file-bill', 'senateRecord')
    assert page.locator('#panel a.source').count() >= 2
    go('leave-senate', 'return')
    go('pike', 'received')
    go('garage', 'garage')
    go('turns', 'clock')
    for index, person in enumerate(('reed', 'pike', 'reed')):
        go(person, 'deadline' if index == 2 else 'clock')
    go('extend', 'honest')
    go('retry', 'deadline')
    go('raise', 'cap')
    go('run', 'scoldRun')
    go('retry', 'cap')
    go('fraud', 'loan')
    go('forgive', 'forgiven')
    go('go-gov', 'scoldFraud')
    go('retry', 'cap')
    go('both', 'loan')
    go('forgive', 'forgiven')
    go('go-gov', 'gov')
    assert page.locator('#play-governor').get_attribute('href') == f'offices.html?entry=governor&lang={language}'
    end = download()
    assert end['wallet'] == 16053 and end['role'] == 'governor' and end['llcs'] == 8
    assert end['sheriff']['filed'] and end['auditor']['filed'] and end['senate']['filed']
    assert end['loan']['forgiven'] and end['loan']['intentionallyFalseClaim']
    go('records', 'record')
    while page.locator('#next-record').count():
        assert page.locator('#panel a.source').count() > 0
        go('next-record', 'record')
    go('back', 'gov')
    upload({**end, 'auditor': {**end['auditor'], 'filed': False}})
    page.wait_for_function("document.querySelector('#message').textContent.length > 0")
    at('gov')
    upload(checkpoint)
    page.wait_for_function("document.body.dataset.scene === 'auditDodge' && document.querySelector('#audit-bug').open")
    go('audit-close', 'auditRecord')
    upload(end)
    page.wait_for_function("document.body.dataset.scene === 'gov'")
    assert not failures, failures
    context.close()
    print(f'{language} {size["width"]}px: opening, sheriff, auditor, Legislature, governor unlock, saves and modal passed.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', required=True, help='Built folder, index.html file or URL')
    parser.add_argument('--browser', help='Optional existing Chrome/Chromium executable')
    parser.add_argument('--captures', type=Path, help='Optional directory for the auditor review stills')
    args = parser.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        parser.exit(2, 'Optional test dependency missing. Run python -m pip install playwright\n')
    options = {'executable_path': shutil.which(args.browser) or args.browser} if args.browser else {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**options)
        try:
            run(browser, args.build, 'en', False, args.captures)
            run(browser, args.build, 'es', True, args.captures)
        finally:
            browser.close()


if __name__ == '__main__':
    main()
