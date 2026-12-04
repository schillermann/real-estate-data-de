"""Automated Elegant Objects (Yegor Bugayenko) architecture checks."""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src" / "real_estate_data_de"
TESTS = ROOT / "tests"

FORBIDDEN_NAME_PREFIXES = ("Null", "Base", "Default", "Abstract")
FORBIDDEN_METHOD_PREFIXES = ("get_", "set_", "is_", "has_")
FORBIDDEN_SUFFIXES = ("er", "or")
ALLOWED_INIT_VALUES = (ast.Name, ast.Constant, ast.Dict, ast.List, ast.Tuple)


def _source_files() -> list[Path]:
    return sorted(SRC.rglob("*.py"))


def _all_python_files() -> list[Path]:
    return sorted([*SRC.rglob("*.py"), *TESTS.rglob("*.py")])


def _iter_classes() -> list[tuple[Path, ast.ClassDef]]:
    classes: list[tuple[Path, ast.ClassDef]] = []
    for path in _source_files():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                classes.append((path, node))
    return classes


def test_no_source_file_exceeds_200_lines() -> None:
    violations = [
        f"{path.relative_to(ROOT)} ({len(path.read_text(encoding='utf-8').splitlines())} lines)"
        for path in _source_files()
        if len(path.read_text(encoding="utf-8").splitlines()) > 200
    ]
    assert not violations, f"Files exceeding 200 lines: {violations}"


def test_no_er_or_suffix_class_names() -> None:
    violations = [
        f"{path.relative_to(ROOT)}:{cls.name}"
        for path, cls in _iter_classes()
        if cls.name.lower().endswith(FORBIDDEN_SUFFIXES)
    ]
    assert not violations, f"Classes ending with -er/-or: {violations}"


def test_no_forbidden_class_prefixes() -> None:
    violations = [
        f"{path.relative_to(ROOT)}:{cls.name}"
        for path, cls in _iter_classes()
        if cls.name.startswith(FORBIDDEN_NAME_PREFIXES)
    ]
    assert not violations, f"Classes with forbidden prefixes: {violations}"


def test_no_getters_setters_or_private_methods() -> None:
    violations: list[str] = []
    for path, cls in _iter_classes():
        for node in cls.body:
            if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            name = node.name
            if name.startswith("__") and name.endswith("__"):
                continue
            if name.startswith("_"):
                violations.append(f"{path.relative_to(ROOT)}:{cls.name}.{name} (private method)")
            if name.startswith(FORBIDDEN_METHOD_PREFIXES):
                violations.append(f"{path.relative_to(ROOT)}:{cls.name}.{name} (getter/setter)")
    assert not violations, f"Forbidden methods found: {violations}"


def test_max_four_attributes_and_four_public_methods() -> None:
    violations: list[str] = []
    for path, cls in _iter_classes():
        public_methods = [
            node.name
            for node in cls.body
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
            and not (node.name.startswith("__") and node.name.endswith("__"))
        ]
        if len(public_methods) > 4:
            violations.append(
                f"{path.relative_to(ROOT)}:{cls.name} has {len(public_methods)} public methods"
            )
        attrs: set[str] = set()
        for node in cls.body:
            if isinstance(node, ast.FunctionDef) and node.name == "__init__":
                for stmt in node.body:
                    if isinstance(stmt, ast.Assign):
                        for target in stmt.targets:
                            if (
                                isinstance(target, ast.Attribute)
                                and isinstance(target.value, ast.Name)
                                and target.value.id == "self"
                            ):
                                attrs.add(target.attr)
                    elif (
                        isinstance(stmt, ast.AnnAssign)
                        and isinstance(stmt.target, ast.Attribute)
                        and isinstance(stmt.target.value, ast.Name)
                        and stmt.target.value.id == "self"
                    ):
                        attrs.add(stmt.target.attr)
        if len(attrs) > 4:
            violations.append(f"{path.relative_to(ROOT)}:{cls.name} has {len(attrs)} attributes")
    assert not violations, f"Class complexity violations: {violations}"


def test_code_free_constructors() -> None:
    violations: list[str] = []
    for path, cls in _iter_classes():
        for node in cls.body:
            if not (isinstance(node, ast.FunctionDef) and node.name == "__init__"):
                continue
            for idx, stmt in enumerate(node.body):
                if (
                    idx == 0
                    and isinstance(stmt, ast.Expr)
                    and isinstance(stmt.value, ast.Constant)
                    and isinstance(stmt.value.value, str)
                ):
                    continue
                if isinstance(stmt, ast.Assign):
                    valid_target = len(stmt.targets) == 1 and isinstance(
                        stmt.targets[0], ast.Attribute
                    )
                    valid_value = isinstance(stmt.value, ALLOWED_INIT_VALUES)
                    if valid_target and valid_value:
                        continue
                if isinstance(stmt, ast.AnnAssign):
                    valid_target = isinstance(stmt.target, ast.Attribute)
                    valid_value = stmt.value is not None and isinstance(
                        stmt.value, ALLOWED_INIT_VALUES
                    )
                    if valid_target and valid_value:
                        continue
                violations.append(
                    f"{path.relative_to(ROOT)}:{cls.name}.__init__ line {stmt.lineno}"
                )
    assert not violations, f"Non-code-free constructors found: {violations}"


def test_no_unittest_mock_anywhere() -> None:
    violations: list[str] = []
    for path in _all_python_files():
        if path == Path(__file__).resolve():
            continue
        text = path.read_text(encoding="utf-8")
        if "unittest.mock" in text or "from mock import" in text:
            violations.append(str(path.relative_to(ROOT)))
    assert not violations, f"Forbidden mock usage in: {violations}"
