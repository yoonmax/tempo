"""Browser smoke test. Run after building the showcase and starting a preview."""
import argparse
from pathlib import Path
from playwright.sync_api import expect, sync_playwright


def exercise(browser, url, mobile, folder):
    name = 'mobile' if mobile else 'desktop'
    viewport = {'width': 390, 'height': 844} if mobile else {'width': 1440, 'height': 900}
    context = browser.new_context(viewport=viewport, is_mobile=mobile, has_touch=mobile)
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('response', lambda response: errors.append(f'{response.status} {response.url}')
            if response.status >= 400 else None)
    page.on('console', lambda message: errors.append(message.text) if message.type == 'error' else None)

    def button(label):
        return page.get_by_role('button', name=label, exact=True)

    def snapshot(label):
        page.wait_for_function('document.fonts.status === "loaded"')
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        page.screenshot(path=folder / f'{name}-{label}.png', animations='disabled')

    def visit(section):
        if mobile:
            button('Menu').tap()
        page.get_by_role('link', name=section, exact=True).click()

    page.goto(url)
    expect(page.get_by_role('heading', level=1)).to_be_visible()
    page.wait_for_function('document.querySelector("picture img").naturalWidth > 0')
    page.wait_for_timeout(2100)
    snapshot('hero')
    button('Ambient music').click()
    page.wait_for_function('document.querySelector("audio").currentTime > 0')
    button('Play film, 45 seconds').click()
    video = page.locator('video')
    expect(video).to_be_visible()
    page.wait_for_function('document.querySelector("video")?.currentTime > .5')
    assert video.evaluate('v => v.videoWidth === 1920 && v.videoHeight === 1080 && Math.abs(v.duration - 45) < .1')
    assert page.locator('audio').evaluate('a => a.paused')
    page.keyboard.press('Escape')
    expect(video).to_have_count(0)
    page.wait_for_function('!document.querySelector("audio").paused')
    button('Ambient music').click()

    visit('Explore in 3D')
    expect(button('Reset view')).to_be_visible(timeout=20000)
    expect(page.locator('canvas')).to_be_visible()
    page.wait_for_timeout(900)
    snapshot('assembled')
    canvas = page.locator('canvas').bounding_box()
    x, y = canvas['x'] + canvas['width'] / 2, canvas['y'] + canvas['height'] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 76, y + 24, steps=4)
    page.mouse.up()
    button('Zoom in').click()
    button('Reset view').click()

    slider = page.get_by_role('slider', name='Watch assembly')
    slider.fill('100')
    expect(button('Exploded')).to_have_attribute('aria-pressed', 'true')
    page.wait_for_timeout(700)
    snapshot('exploded')
    button('Movement').click()
    expect(slider).to_have_value('200')
    page.wait_for_timeout(700)
    snapshot('movement')
    page.locator('.speed').click()
    expect(page.locator('.speed')).to_have_text('0.25×')
    for target in ['Wheels', 'Spring', 'Balance']:
        button('Inspect ' + target).click()
        expect(button('Inspect ' + target)).to_have_attribute('aria-pressed', 'true')
    page.wait_for_timeout(700)
    snapshot('balance')
    button('Reset view').click()

    visit('Gallery')
    page.wait_for_timeout(1100)
    page.wait_for_function('Array.from(document.querySelectorAll("#gallery img")).every(img => img.naturalWidth > 0)')
    snapshot('gallery')
    page.locator('#gallery button').first.click()
    expect(page.get_by_role('dialog')).to_be_visible()
    page.keyboard.press('ArrowRight')
    expect(page.locator('dialog img')).to_have_attribute('src', '/detail.webp')
    button('Previous photograph').click()
    expect(page.locator('dialog img')).to_have_attribute('src', '/macro.webp')
    button('Close').click()
    expect(page.get_by_role('dialog')).to_have_count(0)
    context.close()
    assert not errors, errors
    print(name, 'passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url', nargs='?', default='http://localhost:4173/')
    args = parser.parse_args()
    output = Path(__file__).parent / 'output' / 'playwright'
    output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as runtime:
        chrome = runtime.chromium.launch(channel='chrome', headless=True)
        for mobile in [False, True]:
            exercise(chrome, args.url, mobile, output)
        chrome.close()
