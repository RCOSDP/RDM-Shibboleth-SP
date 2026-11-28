"""Log in through the test IdP to a protected page of the SP and check the released attributes."""
import argparse
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

SP_PAGE = 'http://localhost:18088/cgi-bin/attrs'
EXPECTED = {
    'REMOTE_USER': 'testuser1@e2e.test',
    'eppn': 'testuser1@e2e.test',
    'displayName': 'Test User 1',
    'mail': 'testuser1@example.com',
    'entitlement': 'urn:rdm:e2e:member',
    'Shib_Identity_Provider': 'http://localhost:18089/idp/shibboleth',
}
TIMEOUT = 60000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result', type=Path)
    args = parser.parse_args()
    args.result.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        # Slowed down so that each step can be followed in the recording.
        browser = playwright.chromium.launch(slow_mo=500)
        context = browser.new_context(record_video_dir=str(args.result), viewport={'width': 1280, 'height': 720})
        page = context.new_page()
        try:
            page.goto(SP_PAGE)
            expect(page.locator('#username')).to_be_editable(timeout=TIMEOUT)
            page.screenshot(path=args.result / '01-idp-login.png')
            page.locator('#username').fill('testuser1')
            page.locator('#password').fill('ci-fixture-password')
            page.locator('//button[@type = "submit"]').click()
            expect(page.locator('#_shib_idp_doNotRememberConsent')).to_be_enabled(timeout=TIMEOUT)
            page.screenshot(path=args.result / '02-idp-consent.png')
            page.locator('#_shib_idp_doNotRememberConsent').click()
            page.locator('//*[@name="_eventId_proceed"]').click()
            page.wait_for_url(SP_PAGE, timeout=TIMEOUT)
            page.screenshot(path=args.result / '03-sp-attributes.png')
            body = page.locator('body').inner_text()
            page.wait_for_timeout(2000)
        finally:
            context.close()
            page.video.save_as(args.result / 'login.webm')
            page.video.delete()
            browser.close()
    (args.result / 'attributes.txt').write_text(body)
    actual = dict(line.split('=', 1) for line in body.splitlines() if '=' in line)
    mismatches = {key: (value, actual.get(key)) for key, value in EXPECTED.items() if actual.get(key) != value}
    if mismatches:
        raise AssertionError(f'unexpected attributes (expected, actual): {mismatches}')
    print(body)


if __name__ == '__main__':
    main()
