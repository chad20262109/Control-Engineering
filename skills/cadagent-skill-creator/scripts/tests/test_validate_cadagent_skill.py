import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

script = Path(__file__).resolve().parents[1] / "validate_cadagent_skill.py"
spec = importlib.util.spec_from_file_location("cadagent_validator", script)
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


class PackageValidation(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name) / "method"
        self.root.mkdir()

    def write(self, metadata, body="说明。\n"):
        (self.root / "SKILL.md").write_text("---\n" + metadata + "\n---\n" + body, encoding="utf-8")

    def test_cadagent_extensions_and_conditional_reference(self):
        self.write("name: method\ndescription: 方法\nplatforms: [windows]\nrelated_skills: [other]\nmetadata:\n  cadagent:\n    requires_tools: [script_list]\n  version: '1'", "[引用](references/detail.md)\n")
        (self.root / "references").mkdir()
        (self.root / "references/detail.md").write_text("实际内容\n", encoding="utf-8")
        self.assertEqual(validator.validate(self.root)["errors"], [])

    def test_unicode_name_and_empty_description_are_not_runtime_errors(self):
        self.write("name: 中文方法\ndescription: ''\nmetadata: {vendor: {custom: true}}")
        result = validator.validate(self.root)
        self.assertEqual(result["errors"], [])
        self.assertTrue(result["warnings"])

    def test_invalid_condition_syntax_types_and_duplicates(self):
        for extra in ("platforms: [win32]", "platforms: [windows, windows]", "platforms: windows", "metadata: {cadagent: {platforms: [windows]}}", "metadata: {cadagent: {requires_tools: [true]}}", "metadata: {cadagent: {requires_tools: ['two tools']}}"):
            with self.subTest(extra=extra):
                self.write("name: method\ndescription: 方法\n" + extra)
                self.assertTrue(validator.validate(self.root)["errors"])

    def test_duplicate_yaml_keys_rejected(self):
        self.write("name: method\nname: other\ndescription: 方法")
        self.assertTrue(validator.validate(self.root)["errors"])

    def test_cross_package_and_missing_reference_rejected(self):
        outside = self.root.parent / "outside.md"
        outside.write_text("不能当包内资源", encoding="utf-8")
        for target in ("../outside.md", "%2e%2e/outside.md", "references/missing.md", "C:/server/secret.md", "file:///server/secret.md", "//server/share/secret.md"):
            with self.subTest(target=target):
                self.write("name: method\ndescription: 方法", f"[引用]({target})\n")
                self.assertTrue(validator.validate(self.root)["errors"])

    def test_non_mapping_ordinary_metadata_is_authoring_warning(self):
        for extra in ("metadata: custom", "metadata: {cadagent: custom}"):
            with self.subTest(extra=extra):
                self.write("name: method\ndescription: 方法\n" + extra)
                result = validator.validate(self.root)
                self.assertEqual(result["errors"], [])
                self.assertTrue(result["warnings"])

    def test_example_links_are_not_package_dependencies(self):
        examples = (
            "示例语法 `[说明](references/generated.md)`。\n"
            "```json\n"
            '{"content":"[样例](references/example.md)"}\n'
            "```\n"
        )
        self.write("name: method\ndescription: 方法", examples)
        self.assertEqual(validator.validate(self.root)["errors"], [])
        self.write("name: method\ndescription: 方法", examples + "[实际引用](references/missing.md)\n")
        self.assertTrue(validator.validate(self.root)["errors"])

    def test_python_checked_without_execution(self):
        self.write("name: method\ndescription: 方法", "```python\nraise RuntimeError('must not execute')\n```\n")
        self.assertEqual(validator.validate(self.root)["errors"], [])
        self.write("name: method\ndescription: 方法", "```python\nif broken\n```\n")
        self.assertTrue(validator.validate(self.root)["errors"])

    def test_entry_link_is_never_read(self):
        self.write("name: method\ndescription: 方法")
        original = Path.is_symlink
        with patch.object(Path, "is_symlink", lambda path: path == self.root / "SKILL.md" or original(path)):
            with patch.object(Path, "read_bytes", side_effect=AssertionError("rejected link must not be opened")):
                self.assertTrue(validator.validate(self.root)["errors"])

    def test_parent_link_stops_before_scan(self):
        self.write("name: method\ndescription: 方法")
        original = Path.is_symlink
        with patch.object(Path, "is_symlink", lambda path: path == self.root.parent or original(path)):
            with patch.object(validator.os, "walk", side_effect=AssertionError("must not scan through parent link")):
                self.assertTrue(validator.validate(self.root)["errors"])


if __name__ == "__main__":
    unittest.main()
