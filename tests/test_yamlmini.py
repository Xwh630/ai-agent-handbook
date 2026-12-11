import _bootstrap  # noqa: F401
import unittest

from agent_handbook.ros import yamlmini


class YamlSubsetTests(unittest.TestCase):
    def test_nested_mapping_and_list(self):
        document = """
version: 1
agent:
  name: "demo # not a comment"
  entrypoint: agent.py
dimensions:
  outcome:
    claim: 'it''s checked'
    evidence:
      - kind: file
        path: tests/test_outcome.py
      - kind: eval
        path: evidence/eval.json
        assert:
          json_path: failed
          equals: 0
"""
        parsed = yamlmini.loads(document)
        self.assertEqual(parsed["version"], 1)
        self.assertEqual(parsed["agent"]["name"], "demo # not a comment")
        self.assertEqual(parsed["dimensions"]["outcome"]["claim"], "it's checked")
        items = parsed["dimensions"]["outcome"]["evidence"]
        self.assertEqual(items[0], {"kind": "file", "path": "tests/test_outcome.py"})
        self.assertEqual(items[1]["assert"], {"json_path": "failed", "equals": 0})

    def test_scalars(self):
        parsed = yamlmini.loads("a: true\nb: false\nc: null\nd: 3\ne: 1.5\nf: plain text\n")
        self.assertEqual(parsed, {"a": True, "b": False, "c": None, "d": 3, "e": 1.5, "f": "plain text"})

    def test_comments_are_stripped_outside_quotes(self):
        parsed = yamlmini.loads("# top\na: value # trailing\nb: \"x # y\"\n")
        self.assertEqual(parsed, {"a": "value", "b": "x # y"})

    def test_duplicate_key_is_rejected(self):
        with self.assertRaises(yamlmini.YamlError):
            yamlmini.loads("a: 1\na: 2\n")

    def test_tab_indentation_is_rejected(self):
        with self.assertRaises(yamlmini.YamlError):
            yamlmini.loads("a:\n\tb: 1\n")

    def test_flow_collections_are_rejected(self):
        with self.assertRaises(yamlmini.YamlError):
            yamlmini.loads("a: [1, 2]\n")

    def test_block_scalars_are_rejected(self):
        with self.assertRaises(yamlmini.YamlError):
            yamlmini.loads("a: |\n  text\n")

    def test_document_markers_are_rejected(self):
        with self.assertRaises(yamlmini.YamlError):
            yamlmini.loads("---\na: 1\n")

    def test_inconsistent_indentation_is_rejected(self):
        with self.assertRaises(yamlmini.YamlError):
            yamlmini.loads("a:\n    b: 1\n  c: 2\n")

    def test_empty_document_is_empty_mapping(self):
        self.assertEqual(yamlmini.loads(""), {})
        self.assertEqual(yamlmini.loads("# only a comment\n"), {})
