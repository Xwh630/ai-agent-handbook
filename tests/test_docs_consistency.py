"""Tests for the cheap documentation consistency gate."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("check_docs_consistency", ROOT / "scripts" / "check_docs_consistency.py")
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class DocsConsistencyTests(unittest.TestCase):
    def test_repository_docs_are_consistent(self):
        errors, stats = CHECKER.check(ROOT)
        self.assertEqual(errors, [])
        self.assertGreaterEqual(stats["markdown_files"], 70)
        self.assertGreaterEqual(stats["internal_links"], 150)
        self.assertEqual(stats["chapters"], 32)

    def test_slug_and_anchor_rules(self):
        self.assertEqual(CHECKER.slugify("`Outcome Contract` 结果合同"), "outcome-contract-结果合同")
        anchors = CHECKER.headings("# Title\n\n## Same\n\n## Same\n")
        self.assertIn("same", anchors)
        self.assertIn("same-1", anchors)

    def test_code_fences_do_not_create_headings_or_links(self):
        text = "```md\n# Fake\n[bad](missing.md)\n```\n# Real\n"
        self.assertEqual(CHECKER.headings(text), {"real"})
        self.assertNotIn("[bad]", CHECKER.strip_code(text))

    def test_nav_parser_ignores_comments_and_requires_markdown(self):
        nav = CHECKER.nav_targets(ROOT / "mkdocs.yml")
        self.assertIn("docs/v2-quickstart.md", nav)
        self.assertIn("chapters/99-glossary.md", nav)
        self.assertTrue(all(target.endswith(".md") for target in nav))

    def test_checker_reports_missing_links_and_root_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "docs").mkdir()
            (root / "mkdocs.yml").write_text("nav: []\n", encoding="utf-8")
            (root / "docs" / "v2-quickstart.md").write_text(
                "# Quickstart\n[missing](missing.md)\n[escape](../../outside.md)\n", encoding="utf-8"
            )
            errors, _ = CHECKER.check(root)
            self.assertTrue(any("missing link target missing.md" in error for error in errors))
            self.assertTrue(any("link escapes root ../../outside.md" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
