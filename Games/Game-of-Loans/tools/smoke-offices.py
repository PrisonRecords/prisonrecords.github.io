#!/usr/bin/env python3
"""Exercise all office records in both languages after building.

python -m pip install playwright
python -m playwright install chromium
python tools/smoke-offices.py --build dist
An existing Chrome/Chromium binary can be used with --browser /path/to/chromium.
"""
import argparse
import json
import shutil
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def entry_url(target, **settings):
    if target.startswith(('http://', 'https://', 'file://')):
        addr = target
    else:
        local = Path(target).resolve()
        if local.is_dir():
            local = local / 'offices.html'
        if not local.is_file():
            raise FileNotFoundError(f'Build offices page not found: {local}')
        addr = local.as_uri()
    u = urlsplit(addr)
    path = u.path if u.path.endswith('.html') else u.path.rstrip('/') + '/offices.html'
    query = dict(parse_qsl(u.query))
    query.pop('entry', None)
    query.update(settings)
    return urlunsplit((u.scheme, u.netloc, path, urlencode(query), ''))


def run(browser, target, lang, viewport):
    context = browser.new_context(viewport=viewport, accept_downloads=True,
                                  reduced_motion='reduce')
    page = context.new_page()
    page.set_default_timeout(6000)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    body = page.locator('body')

    def scene():
        return body.get_attribute('data-scene')

    def points():
        return int(body.get_attribute('data-llcs'))

    def click(identifier):
        page.locator('#' + identifier).click()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'{identifier}: horizontal overflow'

    def save():
        with page.expect_download() as download:
            click('save')
        with download.value.path().open(encoding='utf-8') as stream:
            return json.load(stream)

    def load(snapshot):
        page.locator('#save-file').set_input_files({
            'name': 'chapter.json', 'mimeType': 'application/json',
            'buffer': json.dumps(snapshot).encode(),
        })

    page.goto(entry_url(target, lang=lang))
    assert scene() == 'gate', 'Direct entry must wait for a campaign unlock or imported save'
    page.goto(entry_url(target, entry='governor', lang=lang))
    assert scene() == 'docket'
    rules = page.evaluate('CONFIG.offices.map(({id,start,next})=>({id,start,next}))')
    seen = 0
    # Once the HTML is loaded all policy decisions, graphics and source receipts run locally.
    context.set_offline(True)
    for job in rules:
        assert body.get_attribute('data-office') == job['id'] and points() == job['start']
        docket = page.locator('#desk button[id^="open-"]').evaluate_all('xs => xs.map(x => x.id)')
        assert len(docket) >= 2, job['id']
        for identifier in reversed(docket):
            assert page.locator('#advance-office').count() == 0
            click(identifier)
            assert scene() == 'decision'
            click('choice-alternate')
            assert scene() == 'alternate'
            click('again')
            click('choice-actual')
            assert scene() == 'result'
            click('source-ding')
            assert scene() == 'receipt' and page.locator('.source-links a').count() > 0
            click('locale')
            click('locale')
            before = points()
            click('file-source')
            assert scene() == 'docket' and points() > before
            click(identifier)
            assert scene() == 'receipt' and page.locator('#file-source').count() == 0
            click('back-docket')
            seen += 1
        assert points() == job['next']
        click('advance-office')
        assert scene() == 'promotion'
        click('take-office')

    assert scene() == 'complete'
    finish_points = points()
    click('open-ledger')
    assert page.locator('.ledger-list li').count() == seen
    click('entry-0')
    click('open-ledger')
    complete = save()
    assert complete['complete'] and len(complete['filed']) == seen
    click('restart')
    click('confirm-restart')
    assert points() == rules[0]['start']
    damaged = {**complete, 'filed': list(reversed(complete['filed']))}
    load(damaged)
    page.wait_for_function("document.querySelector('#status').textContent.length > 0")
    assert scene() == 'docket' and points() == rules[0]['start']
    load(complete)
    page.wait_for_function("document.body.dataset.scene === 'ledger'")
    assert points() == finish_points
    assert not errors, errors
    context.close()
    print(f"{lang} at {viewport['width']}px: {len(rules)} offices, {seen} receipts, {finish_points} game LLCs; save round-trip passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', required=True, help='Compiled folder, offices.html file, or local web URL')
    parser.add_argument('--browser', help='Existing Chromium/Chrome executable')
    args = parser.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        parser.exit(2, 'Install the optional test dependency with python -m pip install playwright\n')
    options = {}
    if args.browser:
        options['executable_path'] = shutil.which(args.browser) or args.browser
    with sync_playwright() as p:
        browser = p.chromium.launch(**options)
        try:
            run(browser, args.build, 'en', {'width': 1366, 'height': 768})
            run(browser, args.build, 'es', {'width': 360, 'height': 740})
        finally:
            browser.close()


if __name__ == '__main__':
    main()
