"""Render the link-preview images (worker/public/og/*.png) from card.html.

    pip install playwright && playwright install chromium   # dev only
    python tools/og/render.py

Also writes worker/public/apple-touch-icon.png from favicon.svg.
"""

from __future__ import annotations

import os
import pathlib

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
PUBLIC = HERE.parent.parent / "worker" / "public"


def main() -> None:
    (PUBLIC / "og").mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
        page = browser.new_page(viewport={"width": 1200, "height": 630})
        for name in ("home", "kreis"):
            for lang in ("de", "en"):
                page.goto(f"{(HERE / 'card.html').as_uri()}?page={name}&lang={lang}")
                page.wait_for_timeout(300)  # web font
                page.screenshot(path=PUBLIC / "og" / f"{name}-{lang}.png")
                print(f"wrote worker/public/og/{name}-{lang}.png")
        # The SVG has only a viewBox, so opened directly it fills the 180 px viewport.
        icon = browser.new_page(viewport={"width": 180, "height": 180})
        icon.goto((PUBLIC / "favicon.svg").as_uri())
        icon.screenshot(path=PUBLIC / "apple-touch-icon.png")
        print("wrote worker/public/apple-touch-icon.png")
        browser.close()


if __name__ == "__main__":
    main()
