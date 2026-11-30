"""The generated English pages must match their German sources."""

from __future__ import annotations

import unittest

from tools import build_pages


class GeneratedPagesTest(unittest.TestCase):
    def test_english_pages_are_up_to_date(self) -> None:
        self.assertEqual(build_pages.main(["--check"]), 0, "run `python -m tools.build_pages`")

    def test_render_sets_english_head_and_text(self) -> None:
        source = (build_pages.PUBLIC / "index.html").read_text(encoding="utf-8")
        page = build_pages.render("index.html", source)
        self.assertIn('<html lang="en">', page)
        self.assertIn('<link rel="canonical" href="https://entsorgung-rappi.coster.li/en/">', page)
        self.assertIn('<a href="/en/" hreflang="en" lang="en" data-lang="en" aria-current="page">', page)
        self.assertIn('<a href="/en/kreis">Look it up by address</a>', page)
        self.assertNotIn("data-en-", page)
        self.assertNotIn(">Kopieren<", page)

    def test_pages_load_the_shared_script_and_styles(self) -> None:
        for name in ("index.html", "kreis.html"):
            text = (build_pages.PUBLIC / name).read_text(encoding="utf-8")
            self.assertIn('<script src="/site.js"></script>', text, name)
            self.assertIn('<link rel="stylesheet" href="/site.css">', text, name)
            self.assertIn('<link rel="stylesheet" href="/vendor/98/98.css">', text, name)
            self.assertNotIn("function initLanguage", text, f"{name}: use the one in site.js")
        shared = (build_pages.PUBLIC / "site.js").read_text(encoding="utf-8")
        self.assertIn("function initLanguage", shared)
        self.assertIn("const Kreise", shared)

if __name__ == "__main__":
    unittest.main()
