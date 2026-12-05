"""Capture the actual interactive map views used on the bilingual landing pages."""
import argparse
from pathlib import Path
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
VIEWS = (
    ("catahoula", "local", "public-card-0012"),
    ("phones", "Phones & commissary", "public-card-0048"),
    ("winn", "Winn contribution", "r-victory"),
)


def capture(chromium_path=None):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=chromium_path)
        for name, view, record in VIEWS:
            page = browser.new_page(
                viewport={"width": 1190, "height": 815},
                device_scale_factor=1.45,
            )
            fragment = urlencode({"view": view, "id": record, "center": record})
            page.goto((ROOT / "map.html").as_uri() + "#" + fragment)
            page.locator(f'#net button.current[data-id="{record}"]').wait_for()
            output = ROOT / "assets" / "home" / f"map-{name}.png"
            page.locator("#stage").screenshot(path=output)
            print(output.relative_to(ROOT))
            page.close()
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", help="Path to a compatible Chromium executable")
    capture(parser.parse_args().chromium)
