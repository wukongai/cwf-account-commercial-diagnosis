#!/usr/bin/env python3
"""Read-only method metadata validation and eligibility; never execute a method."""

import argparse
import json
from pathlib import Path, PurePosixPath
import re
import sys


CORE_FIELDS = (
    "account_goal", "user_value", "personal_basis", "sector_type",
    "content_expression", "business_handoff",
)
INPUT_TYPES = (
    "user_context", "audience_signals", "peer_samples", "own_samples",
    "native_metrics", "profile_surface", "delivery_context",
)
ENTRIES = frozenset({"blank", "existing"})
MATURITIES = frozenset({"research", "candidate", "trial", "default", "retired"})
METHOD_FIELDS = frozenset({
    "id", "version", "purpose", "entries", "requires", "targets",
    "document", "output", "maturity", "conflict_rule",
})
SEMVER = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
CORE_VERSION = re.compile(r"^[0-9]+\.[0-9]+(?:\.[0-9]+)?$")
IDENTIFIER = re.compile(r"^[a-z][a-z0-9_-]*$")
def classify_entry(has_published):
    """Unknown history needs clarification; integers are not boolean evidence."""
    if has_published is None:
        return "clarify"
    if type(has_published) is not bool:
        raise ValueError("has_published must be bool or None")
    return "existing" if has_published else "blank"


def _nonempty_string(value):
    return isinstance(value, str) and bool(value.strip())


def _string_list(value, name, allowed, errors, exact=False):
    if not isinstance(value, list) or not value:
        errors.append(f"{name} must be a non-empty list")
        return
    if any(not _nonempty_string(item) for item in value):
        errors.append(f"{name} must contain non-empty strings")
        return
    if len(value) != len(set(value)):
        errors.append(f"{name} contains duplicate values")
    unknown = [item for item in value if item not in allowed]
    if unknown:
        errors.append(f"{name} contains unknown values: {unknown}")
    if exact and set(value) != set(allowed):
        errors.append(f"{name} must declare the complete supported identifier set")


def _document_errors(root, document, name):
    if not _nonempty_string(document):
        return [f"{name} must be a non-empty relative markdown path"]
    relative = PurePosixPath(document)
    if relative.is_absolute() or ".." in relative.parts or "\\" in document:
        return [f"{name} must remain relative to root without parent traversal"]
    if relative.suffix.lower() != ".md":
        return [f"{name} must refer to a markdown document"]
    try:
        resolved = (root / document).resolve(strict=True)
        resolved.relative_to(root)
        if not resolved.is_file():
            return [f"{name} is not a regular file"]
        if not resolved.read_text(encoding="utf-8").strip():
            return [f"{name} is empty"]
    except (OSError, RuntimeError, ValueError, UnicodeError) as error:
        return [f"{name} is missing, unreadable, or outside root: {error}"]
    return []


def _structure_errors(registry):
    """Pure metadata validation shared by the full validator and selector."""
    errors = []
    if not isinstance(registry, dict):
        return ["registry must be an object"]
    required = {"schema_version", "core_version", "core_fields", "input_types", "methods"}
    for field in sorted(required - registry.keys()):
        errors.append(f"registry is missing {field}")
    for field in sorted(registry.keys() - required, key=str):
        errors.append(f"registry contains unsupported field: {field}")
    if registry.get("schema_version") != "1.0":
        errors.append("schema_version must be 1.0")
    version = registry.get("core_version")
    if not isinstance(version, str) or CORE_VERSION.fullmatch(version) is None:
        errors.append("core_version must use a numeric major.minor[.patch] version")
    _string_list(registry.get("core_fields"), "core_fields", CORE_FIELDS, errors, exact=True)
    _string_list(registry.get("input_types"), "input_types", INPUT_TYPES, errors, exact=True)
    methods = registry.get("methods")
    if not isinstance(methods, list) or not methods:
        errors.append("methods must be a non-empty list")
        return errors
    seen = set()
    for index, method in enumerate(methods):
        label = f"methods[{index}]"
        if not isinstance(method, dict):
            errors.append(f"{label} must be an object")
            continue
        for field in sorted(METHOD_FIELDS - method.keys()):
            errors.append(f"{label} is missing {field}")
        for field in sorted(method.keys() - METHOD_FIELDS, key=str):
            errors.append(f"{label} contains unsupported field: {field}")
        method_id = method.get("id")
        if not isinstance(method_id, str) or IDENTIFIER.fullmatch(method_id) is None:
            errors.append(f"{label}.id must use a lowercase identifier")
        elif method_id in seen:
            errors.append(f"{label}.id is duplicated: {method_id}")
        else:
            seen.add(method_id)
        version = method.get("version")
        if not isinstance(version, str) or SEMVER.fullmatch(version) is None:
            errors.append(f"{label}.version must use numeric major.minor.patch")
        if not _nonempty_string(method.get("purpose")):
            errors.append(f"{label}.purpose must be a non-empty string")
        _string_list(method.get("entries"), f"{label}.entries", ENTRIES, errors)
        _string_list(method.get("requires"), f"{label}.requires", INPUT_TYPES, errors)
        _string_list(method.get("targets"), f"{label}.targets", CORE_FIELDS, errors)
        if method.get("output") != "finding":
            errors.append(f"{label}.output must be finding")
        maturity = method.get("maturity")
        if not isinstance(maturity, str) or maturity not in MATURITIES:
            errors.append(f"{label}.maturity must be research, candidate, trial, default, or retired")
        if method.get("conflict_rule") != "core_decides":
            errors.append(f"{label}.conflict_rule must be core_decides")
        document = method.get("document")
        if not _nonempty_string(document):
            errors.append(f"{label}.document must be a non-empty relative markdown path")
        else:
            relative = PurePosixPath(document)
            if (relative.is_absolute() or ".." in relative.parts or "\\" in document
                    or relative.suffix.lower() != ".md"):
                errors.append(f"{label}.document must be a root-relative markdown path without traversal")
    return errors


def validate_registry(root: Path, registry: dict) -> list[str]:
    """Validate metadata plus local documents without writing or mutating inputs."""
    errors = _structure_errors(registry)
    try:
        root = Path(root).resolve(strict=True)
        if not root.is_dir():
            return errors + ["root must be an existing directory"]
    except (TypeError, OSError, RuntimeError, ValueError) as error:
        return errors + [f"root must be an existing directory: {error}"]
    if isinstance(registry, dict) and isinstance(registry.get("methods"), list):
        for index, method in enumerate(registry["methods"]):
            if isinstance(method, dict):
                errors.extend(_document_errors(root, method.get("document"),
                                               f"methods[{index}].document"))
    return errors


def eligible_methods(registry, entry, available_inputs):
    """Pure metadata selection; no finding, diagnosis, or filesystem access.

    API callers must first run validate_registry(root, registry) for complete
    document checks. This function revalidates structure only. Eligibility means
    input availability, not method approval, effect validation, or execution.
    """
    if not isinstance(entry, str) or entry not in ENTRIES:
        raise ValueError("entry must be blank or existing")
    if not isinstance(available_inputs, (list, tuple, set, frozenset)):
        raise ValueError("available_inputs must be a collection of known input identifiers")
    if any(not isinstance(item, str) or item not in INPUT_TYPES for item in available_inputs):
        raise ValueError("available_inputs contains an unknown input identifier")
    errors = _structure_errors(registry)
    if errors:
        raise ValueError("registry structure is invalid: " + "; ".join(errors))
    available = set(available_inputs)
    result = {"eligible": [], "deferred": []}
    for method in registry["methods"]:
        if entry not in method["entries"] or method["maturity"] in {"research", "retired"}:
            continue
        missing = [item for item in method["requires"] if item not in available]
        if missing:
            result["deferred"].append({"id": method["id"], "missing_inputs": missing})
        else:
            result["eligible"].append(method["id"])
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                        help="Skill root; default is this script's parent Skill directory")
    parser.add_argument("--entry", choices=sorted(ENTRIES),
                        help="Optionally show input eligibility for this account entry")
    parser.add_argument("--has", action="append", default=[], metavar="INPUT",
                        help="Available input identifier; repeat for multiple inputs")
    arguments = parser.parse_args(argv)
    payload = {"execution_status": "not_executed"}
    try:
        registry_path = arguments.root / "references/methods/registry.json"
        # The registry itself must also be a local root-contained file.
        registry_path.resolve(strict=True).relative_to(arguments.root.resolve(strict=True))
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        errors = validate_registry(arguments.root, registry)
        if errors:
            payload.update(validation="failed", errors=errors)
        elif arguments.entry is None and arguments.has:
            payload.update(validation="failed", errors=["--has requires --entry"])
        else:
            payload["validation"] = "passed"
            if arguments.entry is not None:
                payload.update(entry=arguments.entry,
                               **eligible_methods(registry, arguments.entry, arguments.has))
    except (OSError, RuntimeError, ValueError, UnicodeError) as error:
        payload.update(validation="failed", errors=[str(error)])
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload.get("validation") == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
