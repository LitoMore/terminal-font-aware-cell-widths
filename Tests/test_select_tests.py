"""Keep test coverage and publication triggers independent."""

import unittest

from scripts.select_tests import select


class TestSelection(unittest.TestCase):
    def test_paths(self):
        cases = {
            "README.md": set(),
            "docs/PROPOSAL.md": set(),
            "demo/glyph_width.py": {"query"},
            "Tests/test_glyph_width.py": {"query"},
            "patches/04-glyph-width-query.patch": {"kitty"},
            "patches/terminal-font-aware-cell-widths.patch": {"kitty"},
            "Sources/main.m": {"libvterm"},
            "Vendor/libvterm/src/screen.c": {"libvterm"},
            "Makefile": {"kitty", "libvterm"},
            "ratatui/src/lib.rs": {"web", "publish"},
            "ratatui/code7.ttf": {"web", "publish"},
            "ratatui/examples/icons.rs": {"web"},
            "ratatui/Cargo.lock": {"web"},
            "web/tests/wasm.test.js": {"web"},
            "web/site/music/tracks.json": {"web", "publish"},
            "web/site/public/social-preview.png": {"web", "publish"},
            "web/src/lib.rs": {"web", "publish"},
            "Resources/DISCLAIMER.md": {"web", "publish"},
            "demo/grid.json": {"kitty", "web", "publish"},
            "font/PromptSymbols-Regular.ttf": {"kitty", "web", "publish"},
            "font/StarfallMono-Regular.ttf": {"kitty", "web", "publish"},
            "Resources/SimpleIcons-Fit.otf": {"kitty", "libvterm", "web", "publish"},
            ".github/workflows/tests.yml": {"query", "kitty", "libvterm", "web"},
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                result = select([path])
                self.assertEqual({job for job, run in result.items() if run}, expected)

    def test_combined_changes(self):
        result = select(["demo/glyph_width.py", "web/tests/wasm.test.js", "README.md"])
        self.assertTrue(result["query"])
        self.assertTrue(result["web"])
        self.assertFalse(result["publish"])
