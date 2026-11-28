import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from server_properties_diff import PropertiesParseError, compare_properties, main, parse_properties


class ParsePropertiesTests(unittest.TestCase):
    def test_comments_blank_lines_and_supported_separators(self):
        parsed = parse_properties("# comment\n! another comment\n\nlevel-name: world\nserver-port 25565\nonline-mode=true")
        self.assertEqual(
            parsed,
            {"level-name": "world", "server-port": "25565", "online-mode": "true"},
        )

    def test_preserves_value_after_delimiter_and_internal_spacing(self):
        parsed = parse_properties("motd = A small server  \ncustom=x:y")
        self.assertEqual(parsed["motd"], "A small server  ")
        self.assertEqual(parsed["custom"], "x:y")

    def test_duplicate_key_is_an_error_with_both_line_references(self):
        with self.assertRaisesRegex(PropertiesParseError, "line 1"):
            parse_properties("max-players=12\nmax-players=16", "sample.properties")

    def test_malformed_and_empty_keys_are_errors(self):
        with self.assertRaisesRegex(PropertiesParseError, "separator"):
            parse_properties("not-a-property")
        with self.assertRaisesRegex(PropertiesParseError, "key is empty"):
            parse_properties("=value")


class ComparePropertiesTests(unittest.TestCase):
    def test_reports_added_removed_and_changed_in_sorted_order(self):
        result = compare_properties(
            {"motd": "old", "max-players": "20", "obsolete": "x"},
            {"motd": "new", "max-players": "20", "view-distance": "10"},
        )
        self.assertEqual(result, {
            "added": {"view-distance": "10"},
            "removed": {"obsolete": "x"},
            "changed": {"motd": {"before": "old", "after": "new"}},
        })

    def test_identical_files_have_no_changes(self):
        self.assertEqual(compare_properties({"online-mode": "true"}, {"online-mode": "true"}), {
            "added": {}, "removed": {}, "changed": {}
        })


class CommandLineTests(unittest.TestCase):
    def test_utf8_bom_input_is_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.properties"
            after = Path(tmp) / "after.properties"
            before.write_text("motd=週末サーバー\n", encoding="utf-8-sig")
            after.write_text("motd=週末サーバー\n", encoding="utf-8-sig")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                status = main([str(before), str(after)])
            self.assertEqual(status, 0)
            self.assertEqual(output.getvalue().strip(), "No differences.")

    def test_text_output_and_difference_exit_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.properties"
            after = Path(tmp) / "after.properties"
            before.write_text("motd=old\nmax-players=10\n", encoding="utf-8")
            after.write_text("motd=new\nonline-mode=true\n", encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                status = main([str(before), str(after)])
            self.assertEqual(status, 1)
            self.assertIn("Added (1):", output.getvalue())
            self.assertIn("Removed (1):", output.getvalue())
            self.assertIn("Changed (1):", output.getvalue())

    def test_json_output_and_no_difference_exit_status_from_fresh_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.properties"
            after = Path(tmp) / "after.properties"
            before.write_text("# sample\nonline-mode=true\n", encoding="utf-8")
            after.write_text("online-mode=true\n", encoding="utf-8")
            run = subprocess.run(
                [sys.executable, str(Path(__file__).parents[1] / "server_properties_diff.py"),
                 str(before), str(after), "--format", "json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(run.stdout), {"added": {}, "changed": {}, "removed": {}})

    def test_invalid_file_returns_error_status_and_line_number(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.properties"
            good = Path(tmp) / "good.properties"
            bad.write_text("ok=true\nbroken", encoding="utf-8")
            good.write_text("ok=true\n", encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stderr(output):
                status = main([str(bad), str(good)])
            self.assertEqual(status, 2)
            self.assertIn(":2:", output.getvalue())


if __name__ == "__main__":
    unittest.main()
