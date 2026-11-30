"""The generated English pages must match their German sources."""

from __future__ import annotations

import re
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
        self.assertIn('<a href="/en/kreis">Look it up by address →</a>', page)
        self.assertNotIn("data-en-", page)
        self.assertNotIn(">Kopieren<", page)

    def test_language_switcher_is_shared(self) -> None:
        def switcher(name: str) -> str:
            text = (build_pages.PUBLIC / name).read_text(encoding="utf-8")
            return re.search(r"// Language switching, shared with kreis.html\..*?\n}\n", text, re.S).group(0)
        self.assertEqual(switcher("index.html"), switcher("kreis.html"))


if __name__ == "__main__":
    unittest.main()
