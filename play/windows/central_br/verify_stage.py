"""Exercise both effects and all four actors in the standalone preview."""
from pathlib import Path
import os
import sys
from playwright.sync_api import sync_playwright


def verify(path):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM'))
        page = browser.new_page(viewport=dict(width=1366, height=768), reduced_motion='reduce')
        errors, external = [], []
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        page.on('request', lambda r: external.append(r.url) if r.url.startswith('http') else None)
        page.goto(path.resolve().as_uri())
        for key, expected in [('water', [74, 3, [21], 71, 24]), ('fire', [88, 7, [38, 40], 81, 24])]:
            page.click('#'+key)
            page.wait_for_function('ready')
            for skin in ('0', '1'):
                page.select_option('#skin', skin)
                page.wait_for_function('ready')
                actual = page.evaluate('[total,actor.start,actor.hits,fx.frames.length,fx.fps]')
                assert actual == expected, (key, skin, actual)
                assert page.evaluate('fx.frames[actor.hits[0]-actor.start].length > 0')
                page.evaluate('for(let i=0; i<total; i++) seek(i)')
                page.click('#next')
                assert page.input_value('#slider') == '0'
                for i, frame in enumerate([expected[1], *expected[2]]):
                    page.locator('#marks button').nth(i).click()
                    assert page.input_value('#slider') == str(frame)
                print(key, skin, actual)
            page.click('#speed')
            page.click('#play')
            page.wait_for_function('run && f!==actor.hits.at(-1)')
            page.click('#play')
        page.set_viewport_size(dict(width=390, height=830))
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors and not external, (errors, external)
        browser.close()


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
