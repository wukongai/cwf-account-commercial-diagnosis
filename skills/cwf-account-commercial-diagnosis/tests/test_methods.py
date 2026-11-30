"""Behavior tests use temporary registries, not the candidate's production table."""

import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_methods.py"
if SCRIPT.is_file():
    SPEC = importlib.util.spec_from_file_location("cwf_validate_methods", SCRIPT)
    MODULE = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(MODULE)
else:
    MODULE = None

CORE_FIELDS = [
    "account_goal", "user_value", "personal_basis", "sector_type",
    "content_expression", "business_handoff",
]
INPUT_TYPES = [
    "user_context", "audience_signals", "peer_samples", "own_samples",
    "native_metrics", "profile_surface", "delivery_context",
]


class MethodRegistryTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(MODULE, "method registry validator has not been implemented")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        document = self.root / "references" / "methods" / "fit.md"
        document.parent.mkdir(parents=True)
        document.write_text("# Fit assessment\nA bounded analytical aid.\n", encoding="utf-8")
        self.registry = {
            "schema_version": "1.0",
            "core_version": "1.0",
            "core_fields": list(CORE_FIELDS),
            "input_types": list(INPUT_TYPES),
            "methods": [{
                "id": "personal-fit", "version": "1.0.0",
                "purpose": "Assess evidence for creator fit.",
                "entries": ["blank", "existing"],
                "requires": ["user_context"],
                "targets": ["personal_basis", "sector_type"],
                "document": "references/methods/fit.md",
                "output": "finding", "maturity": "candidate",
                "conflict_rule": "core_decides",
            }],
        }

    def validated(self):
        self.assertEqual(MODULE.validate_registry(self.root, self.registry), [])
        return self.registry

    def test_classify_blank_existing_and_unknown(self):
        self.assertEqual(MODULE.classify_entry(False), "blank")
        self.assertEqual(MODULE.classify_entry(True), "existing")
        self.assertEqual(MODULE.classify_entry(None), "clarify")

    def test_classify_rejects_truthy_values_including_integer_boolean_aliases(self):
        for value in (0, 1, "true", [], {}, 1.0):
            with self.subTest(value=value), self.assertRaises(ValueError):
                MODULE.classify_entry(value)

    def test_valid_registry_is_accepted_without_mutating_it(self):
        before = copy.deepcopy(self.registry)
        self.assertEqual(MODULE.validate_registry(self.root, self.registry), [])
        self.assertEqual(before, self.registry)

    def test_rejects_non_object_registry(self):
        for value in (None, [], "registry", 42):
            with self.subTest(value=value):
                self.assertTrue(MODULE.validate_registry(self.root, value))

    def test_rejects_every_missing_top_level_field(self):
        for field in self.registry:
            value = copy.deepcopy(self.registry)
            del value[field]
            with self.subTest(field=field):
                self.assertTrue(MODULE.validate_registry(self.root, value))

    def test_rejects_empty_and_non_list_top_level_arrays(self):
        for field in ("core_fields", "input_types", "methods"):
            for invalid in ([], None, "items", {}):
                value = copy.deepcopy(self.registry)
                value[field] = invalid
                with self.subTest(field=field, invalid=invalid):
                    self.assertTrue(MODULE.validate_registry(self.root, value))

    def test_rejects_changed_or_duplicate_core_and_input_identifiers(self):
        for field in ("core_fields", "input_types"):
            for invalid in (["unknown"], self.registry[field] + [self.registry[field][0]]):
                value = copy.deepcopy(self.registry)
                value[field] = invalid
                with self.subTest(field=field, invalid=invalid):
                    self.assertTrue(MODULE.validate_registry(self.root, value))

    def test_rejects_duplicate_method_ids(self):
        self.registry["methods"].append(copy.deepcopy(self.registry["methods"][0]))
        self.assertTrue(MODULE.validate_registry(self.root, self.registry))

    def test_rejects_every_missing_method_field(self):
        for field in self.registry["methods"][0]:
            value = copy.deepcopy(self.registry)
            del value["methods"][0][field]
            with self.subTest(field=field):
                self.assertTrue(MODULE.validate_registry(self.root, value))

    def test_rejects_undeclared_directives_and_core_overwrite_fields(self):
        for field in ("override_core", "auto_run", "command"):
            for location in ("registry", "method"):
                value = copy.deepcopy(self.registry)
                target = value if location == "registry" else value["methods"][0]
                target[field] = "unsupported instruction"
                with self.subTest(field=field, location=location):
                    self.assertTrue(MODULE.validate_registry(self.root, value))
                    with self.assertRaises(ValueError):
                        MODULE.eligible_methods(value, "existing", ["user_context"])

    def test_rejects_non_object_methods(self):
        self.registry["methods"] = [None, "method", 17]
        self.assertTrue(MODULE.validate_registry(self.root, self.registry))

    def test_rejects_empty_and_non_list_method_arrays(self):
        for field in ("entries", "requires", "targets"):
            for invalid in ([], "blank", None, {}):
                value = copy.deepcopy(self.registry)
                value["methods"][0][field] = invalid
                with self.subTest(field=field, invalid=invalid):
                    self.assertTrue(MODULE.validate_registry(self.root, value))

    def test_rejects_unknown_or_duplicate_method_array_values(self):
        for field, first in (("entries", "blank"), ("requires", "user_context"),
                             ("targets", "account_goal")):
            for invalid in (["unknown"], [first, first], [first, None]):
                value = copy.deepcopy(self.registry)
                value["methods"][0][field] = invalid
                with self.subTest(field=field, invalid=invalid):
                    self.assertTrue(MODULE.validate_registry(self.root, value))

    def test_rejects_invalid_scalar_values(self):
        invalid_values = {
            "id": ("", "  ", "bad id", None),
            "version": ("", "1.0", "latest", 1),
            "purpose": ("", "  ", None),
            "output": ("execute", "", None),
            "maturity": ("unknown", "", None),
            "conflict_rule": ("override_core", "", None),
        }
        for field, values in invalid_values.items():
            for invalid in values:
                value = copy.deepcopy(self.registry)
                value["methods"][0][field] = invalid
                with self.subTest(field=field, invalid=invalid):
                    self.assertTrue(MODULE.validate_registry(self.root, value))

    def test_rejects_invalid_schema_or_core_version(self):
        for field, invalid in (("schema_version", "2.0"), ("core_version", "latest")):
            value = copy.deepcopy(self.registry)
            value[field] = invalid
            with self.subTest(field=field):
                self.assertTrue(MODULE.validate_registry(self.root, value))

    def test_rejects_missing_empty_non_markdown_or_directory_document(self):
        empty = self.root / "empty.md"
        empty.write_text(" \n", encoding="utf-8")
        text = self.root / "text.txt"
        text.write_text("content", encoding="utf-8")
        folder = self.root / "folder.md"
        folder.mkdir()
        for invalid in ("missing.md", "empty.md", "text.txt", "folder.md", "", None):
            value = copy.deepcopy(self.registry)
            value["methods"][0]["document"] = invalid
            with self.subTest(invalid=invalid):
                self.assertTrue(MODULE.validate_registry(self.root, value))

    def test_rejects_absolute_path_parent_traversal_and_symlink_escape(self):
        with tempfile.TemporaryDirectory() as outside_name:
            outside = Path(outside_name) / "outside.md"
            outside.write_text("outside", encoding="utf-8")
            link = self.root / "escape.md"
            link.symlink_to(outside)
            for invalid in (str(outside), "../outside.md", "references/../empty.md", "escape.md"):
                value = copy.deepcopy(self.registry)
                value["methods"][0]["document"] = invalid
                with self.subTest(invalid=invalid):
                    self.assertTrue(MODULE.validate_registry(self.root, value))

    def test_accepts_symlink_that_remains_inside_root(self):
        (self.root / "local.md").symlink_to(self.root / "references/methods/fit.md")
        self.registry["methods"][0]["document"] = "local.md"
        self.assertEqual(MODULE.validate_registry(self.root, self.registry), [])

    def test_selector_returns_eligible_and_deferred_in_registry_order(self):
        second = copy.deepcopy(self.registry["methods"][0])
        second.update(id="content-audit", entries=["existing"],
                      requires=["own_samples", "native_metrics"])
        self.registry["methods"].append(second)
        result = MODULE.eligible_methods(self.validated(), "existing", ["user_context", "own_samples"])
        self.assertEqual(result, {
            "eligible": ["personal-fit"],
            "deferred": [{"id": "content-audit", "missing_inputs": ["native_metrics"]}],
        })

    def test_selector_filters_other_entry_methods(self):
        self.registry["methods"][0]["entries"] = ["existing"]
        self.assertEqual(MODULE.eligible_methods(self.validated(), "blank", []),
                         {"eligible": [], "deferred": []})

    def test_selector_rejects_invalid_entry_or_available_inputs(self):
        registry = self.validated()
        for entry in ("clarify", "other", None, True):
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                MODULE.eligible_methods(registry, entry, [])
        for inputs in ("user_context", None, ["unknown"], [None]):
            with self.subTest(inputs=inputs), self.assertRaises(ValueError):
                MODULE.eligible_methods(registry, "blank", inputs)

    def test_selector_is_pure_and_independent_of_validation_history(self):
        before = copy.deepcopy(self.registry)
        expected = {"eligible": ["personal-fit"], "deferred": []}
        self.assertEqual(MODULE.eligible_methods(self.registry, "blank", ["user_context"]), expected)
        self.assertEqual(MODULE.eligible_methods(copy.deepcopy(self.registry), "blank", ["user_context"]), expected)
        self.assertEqual(self.registry, before)

    def test_selector_rejects_invalid_registry_structure(self):
        self.registry["methods"][0]["output"] = "execute"
        with self.assertRaises(ValueError):
            MODULE.eligible_methods(self.registry, "blank", ["user_context"])

    def test_selector_rejects_registry_changed_after_validation(self):
        registry = self.validated()
        registry["methods"][0]["targets"] = ["unknown"]
        with self.assertRaises(ValueError):
            MODULE.eligible_methods(registry, "blank", ["user_context"])

    def test_maturity_vocabulary_does_not_claim_effect_validation(self):
        for maturity in ("research", "candidate", "trial", "default", "retired"):
            value = copy.deepcopy(self.registry)
            value["methods"][0]["maturity"] = maturity
            with self.subTest(maturity=maturity):
                self.assertEqual(MODULE.validate_registry(self.root, value), [])
        self.registry["methods"][0]["maturity"] = "validated"
        self.assertTrue(MODULE.validate_registry(self.root, self.registry))

    def test_selector_ignores_retired_modules(self):
        self.registry["methods"][0]["maturity"] = "retired"
        self.assertEqual(MODULE.eligible_methods(self.registry, "blank", ["user_context"]),
                         {"eligible": [], "deferred": []})

    def test_selector_ignores_research_modules_even_when_inputs_are_available(self):
        self.registry["methods"][0]["maturity"] = "research"
        for inputs in ([], ["user_context"]):
            with self.subTest(inputs=inputs):
                self.assertEqual(MODULE.eligible_methods(self.registry, "blank", inputs),
                                 {"eligible": [], "deferred": []})

    def run_cli(self, *arguments):
        path = self.root / "references/methods/registry.json"
        path.write_text(json.dumps(self.registry), encoding="utf-8")
        return subprocess.run([sys.executable, "-B", str(SCRIPT), "--root", str(self.root),
                               *arguments], text=True, capture_output=True, check=False)

    def test_cli_validates_default_registry_and_marks_methods_not_executed(self):
        result = self.run_cli("--entry", "blank", "--has", "user_context")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["execution_status"], "not_executed")
        self.assertEqual(payload["eligible"], ["personal-fit"])
        self.assertEqual(payload["deferred"], [])

    def test_cli_validate_only_does_not_select_or_execute_methods(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["execution_status"], "not_executed")
        self.assertEqual(payload["validation"], "passed")
        self.assertNotIn("eligible", payload)

    def test_cli_rejects_invalid_registry_and_invalid_available_input(self):
        self.registry["methods"][0]["document"] = "missing.md"
        failed = self.run_cli("--entry", "blank", "--has", "user_context")
        self.assertNotEqual(failed.returncode, 0)
        payload = json.loads(failed.stdout)
        self.assertEqual(payload["validation"], "failed")
        self.assertNotIn("eligible", payload)
        self.registry["methods"][0]["document"] = "references/methods/fit.md"
        unknown = self.run_cli("--entry", "blank", "--has", "unknown")
        self.assertNotEqual(unknown.returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
