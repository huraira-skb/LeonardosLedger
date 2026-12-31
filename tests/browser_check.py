"""Exercise the project's standalone HTML offline with Playwright, including mobile layouts."""

import argparse
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check(page, width, capture):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_viewport_size({"width": width, "height": 760})
    page.goto((ROOT / "index.html").as_uri())
    page.wait_for_selector("#level", timeout=5000)
    assert page.locator("#level").inner_text() == "$382.22"
    if capture:
        page.screenshot(path=ROOT / "docs" / "Sunflower.png", full_page=True)
    page.locator('[data-ratio="0.382"]').click()
    assert page.locator("#level").inner_text() == "$406.30"
    page.fill("#low", "500")
    assert page.locator("#level").inner_text() == ""
    page.click("#reset")
    for view in ("nature", "case", "replay", "evidence"):
        page.locator(f'nav [data-page="{view}"]').click()
        page.locator("#" + view).wait_for(state="visible", timeout=3000)
        assert page.evaluate("document.body.scrollWidth <= window.innerWidth"), view
        if view == "case":
            assert "+3.88%" in page.inner_text("#stocks") and "-4.64%" in page.inner_text("#stocks")
            if capture:
                page.screenshot(path=ROOT / "docs" / "CaseStudy.png", full_page=True)
            page.click('[data-kind="usd"]')
            assert "$396.38" in page.inner_text("#comparison")
        elif view == "replay":
            assert page.locator("#pick option").count() == 9
            for i in range(9):
                page.select_option("#pick", value=str(i))
                assert page.locator("#outcome").is_hidden()
                page.click("#see")
                assert page.locator("#outcome").is_visible()
                assert "Your call" in page.inner_text("#table")
                assert page.locator("#single circle").count() == 6
            with page.expect_download() as observed:
                page.click("#save")
            assert observed.value.suggested_filename.endswith("_replay.json")
            page.click("#next")
            assert page.locator("#outcome").is_hidden()
        elif view == "evidence":
            for band, answer in [
                ("0.0025", "30 of 58"),
                ("0.005", "45 of 93"),
                ("0.01", "68 of 127"),
            ]:
                page.click(f'[data-band="{band}"]')
                assert answer in page.inner_text("#metrics")
            assert "0.2564" in page.inner_text("#scores")
    assert not errors, errors
    print(f"Dashboard passed at {width}px")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--screenshots", action="store_true", help="Regenerate the two documentation images"
    )
    args = parser.parse_args()
    with sync_playwright() as tool:
        browser = tool.chromium.launch(
            executable_path=os.environ.get("CHROMIUM_PATH"), headless=True
        )
        for width in (1140, 390):
            page = browser.new_page(device_scale_factor=1.5 if width > 800 else 1, offline=True)
            check(page, width, args.screenshots and width == 1140)
            page.close()
        browser.close()
