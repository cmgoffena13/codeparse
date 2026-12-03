"""Tests for get_symbol_context and get_symbol_references MCP queries."""

from pathlib import Path

from src.codeparse_mcp import symbol_references as symbol_references_mod
from src.codeparse_mcp.symbol import get_symbol
from src.codeparse_mcp.symbol_invokes import get_symbol_invokes
from src.codeparse_mcp.symbol_references import _format_reference_rows, get_symbol_references
from src.codeparse_mcp.symbol_relations import get_symbol_relations
from src.db import CodeDB
from src.processor import CodeProcessor


def _index(tmp_path: Path) -> Path:
    (tmp_path / ".gitignore").write_text("# test fixture\n", encoding="utf-8")
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "target.py").write_text(
        "def helper() -> int:\n"
        "    return 1\n"
        "\n"
        "\n"
        "class Worker:\n"
        "    def run(self) -> int:\n"
        "        return helper()\n",
        encoding="utf-8",
    )
    (pkg / "user.py").write_text(
        "from pkg.target import helper\n\nhelper()\n\ndef run() -> int:\n    return helper()\n",
        encoding="utf-8",
    )
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_target.py").write_text(
        "from pkg.target import helper\n\n\ndef test_helper() -> None:\n    assert helper() == 1\n",
        encoding="utf-8",
    )
    db = CodeDB(tmp_path)
    CodeProcessor(db, tmp_path).process()
    db.close()
    return tmp_path


def test_symbol_missing_returns_no_symbol_found(tmp_path: Path) -> None:
    root = _index(tmp_path)
    db = CodeDB(root)
    try:
        assert get_symbol(db, "pkg.target.missing", include_tests=False) == "No symbol found."
        assert (
            get_symbol_relations(db, "pkg.target.missing", include_tests=False)
            == "No relations found."
        )
    finally:
        db.close()


def test_symbol_context_definition_only(tmp_path: Path) -> None:
    root = _index(tmp_path)
    db = CodeDB(root)
    try:
        out = get_symbol(db, "pkg.target.helper", include_tests=False)
        assert "## Code Definition" not in out
        assert "Legend:" not in out
        assert "Kind:" not in out
        assert "Lines:" not in out
        assert "## Dependents (3)" in out
        assert "Calls: 3" in out
        assert "Test Dependents" not in out
        with_tests = get_symbol(db, "pkg.target.helper", include_tests=True)
        assert "## Test Dependents (1)" in with_tests
        assert "Calls: 1" in with_tests
        assert with_tests.index("## Dependents") < with_tests.index("## Test Dependents")
        assert "Access:" not in out
        assert "Type Annotations:" not in out
        assert "Parent:" not in out
        assert "Language:" not in out
        assert "Symbol:" not in out
        assert out.index("File:") < out.index("def helper()")
        assert "pkg/user.py" not in out
        assert "tests/test_target.py" not in out
        assert "(C) (" not in out

        method = get_symbol(db, "pkg.target.Worker.run", include_tests=False)
        assert "Parent:" not in method
        assert "Language:" not in method
        assert "Kind:" not in method
        assert "Lines:" not in method
        assert "Symbol:" not in method
        assert method.index("File:") < method.index("def run(")
        assert "## Dependencies (1)" in method
        assert "Calls: 1" in method
        assert "## Dependents" not in method

        leaf = get_symbol(db, "pkg.target.Worker", include_tests=False)
        assert "## Dependents" not in leaf
        assert "## Dependencies" not in leaf
    finally:
        db.close()


def test_symbol_context_marks_inherited_file(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text("# test fixture\n", encoding="utf-8")
    (tmp_path / "base.py").write_text(
        "class GenericContext:\n    def plan(self):\n        return 1\n",
        encoding="utf-8",
    )
    (tmp_path / "child.py").write_text(
        "from base import GenericContext\n"
        "\n"
        "\n"
        "class Context(GenericContext):\n"
        "    def apply(self):\n"
        "        return self.plan()\n",
        encoding="utf-8",
    )
    db = CodeDB(tmp_path)
    CodeProcessor(db, tmp_path).process(full=True)
    try:
        inherited = get_symbol(db, "child.Context.plan", include_tests=False)
        defined = get_symbol(db, "base.GenericContext.plan", include_tests=False)
        assert "File: base.py\n" in inherited
        assert "File: base.py (inherited)" not in inherited
        assert "Symbol: base.GenericContext.plan (inherited)" in inherited
        assert "Symbol: child.Context.plan" not in inherited
        assert inherited.index("File: base.py") < inherited.index(
            "Symbol: base.GenericContext.plan (inherited)"
        )
        assert inherited.index("Symbol: base.GenericContext.plan (inherited)") < inherited.index(
            "def plan("
        )
        assert "File: base.py (inherited)" not in defined
        assert "Symbol:" not in defined
        assert "File: base.py\n" in defined
    finally:
        db.close()


def test_symbol_context_lists_inherited_members_before_references(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text("# test fixture\n", encoding="utf-8")
    (tmp_path / "base.py").write_text(
        "class GenericContext:\n"
        "    flag = True\n"
        "\n"
        "    def plan(self):\n"
        "        return 1\n"
        "\n"
        "    @property\n"
        "    def size(self):\n"
        "        return 0\n",
        encoding="utf-8",
    )
    (tmp_path / "child.py").write_text(
        "from base import GenericContext\n"
        "\n"
        "\n"
        "class Context(GenericContext):\n"
        "    def apply(self):\n"
        "        return self.plan()\n",
        encoding="utf-8",
    )
    db = CodeDB(tmp_path)
    CodeProcessor(db, tmp_path).process(full=True)
    try:
        out = get_symbol(db, "child.Context", include_tests=False)
        assert "## Inherits (3)" in out
        assert "Methods (1)" in out
        assert "## Methods" not in out
        assert "  • base.GenericContext.plan" in out
        assert "Vars (1)" in out
        assert "## Vars" not in out
        assert "  • base.GenericContext.flag" in out
        assert "Properties (1)" in out
        assert "## Properties" not in out
        assert "  • base.GenericContext.size" in out
        assert "  • child.Context.apply" not in out
        assert "  • child.Context.plan" not in out
        assert "Methods (0)" not in out
        assert out.index("## Inherits (3)") < out.index("Methods (1)")
        assert "## Dependents" not in out
        assert "## Inherits" not in get_symbol(db, "base.GenericContext", include_tests=False)
        assert "## Inherits" not in get_symbol(db, "child.Context.plan", include_tests=False)
    finally:
        db.close()


def test_symbol_references_lists_calls_with_counts(tmp_path: Path) -> None:
    root = _index(tmp_path)
    db = CodeDB(root)
    try:
        out = get_symbol_references(db, "pkg.target.helper", include_tests=False)
        assert "References of" not in out
        assert "Legend:" not in out
        assert "total" not in out
        assert "pkg/user.py" in out
        assert "tests/test_target.py" not in out
        assert "## Calls" not in out
        assert "  • L3  (no symbol) (C)" in out
        assert "  • pkg.user.run (C)" in out
        assert "L5" not in out
        assert "pkg/user.py:" not in out
        assert out.index("L3  (no symbol)") < out.index("pkg.user.run")
    finally:
        db.close()


def test_symbol_references_include_tests(tmp_path: Path) -> None:
    root = _index(tmp_path)
    db = CodeDB(root)
    try:
        out = get_symbol_references(db, "pkg.target.helper", include_tests=True)
        assert "pkg/user.py" in out
        assert "tests/test_target.py" in out
    finally:
        db.close()


def test_symbol_references_none(tmp_path: Path) -> None:
    root = _index(tmp_path)
    db = CodeDB(root)
    try:
        out = get_symbol_references(db, "pkg.target.missing", include_tests=False)
        assert out == "No relations found."
    finally:
        db.close()


def test_symbol_invokes_lists_callees(tmp_path: Path) -> None:
    root = _index(tmp_path)
    db = CodeDB(root)
    try:
        out = get_symbol_invokes(db, "pkg.target.Worker.run")
        assert "## Calls" not in out
        assert "pkg.target.helper (C)" in out
        assert "pkg/target.py" in out
        assert "No relations found." not in out

        none = get_symbol_invokes(db, "pkg.target.helper")
        assert none == "No relations found."
    finally:
        db.close()


def test_symbol_relations(tmp_path: Path) -> None:
    root = _index(tmp_path)
    db = CodeDB(root)
    try:
        dependents = get_symbol_relations(db, "pkg.target.helper", include_tests=False)
        defaulted = get_symbol_relations(
            db, "pkg.target.helper", relation="dependents", include_tests=False
        )
        assert dependents == defaulted
        assert "(C)" in dependents
        assert "pkg/user.py" in dependents
        assert "tests/test_target.py" not in dependents

        dependencies = get_symbol_relations(
            db,
            "pkg.target.Worker.run",
            relation="dependencies",
            include_tests=False,
        )
        assert "pkg.target.helper (C)" in dependencies
        assert "pkg/target.py" in dependencies
    finally:
        db.close()


def test_symbol_invokes_includes_test_targets(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text("# test fixture\n", encoding="utf-8")
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "prod.py").write_text(
        "from tests.helpers import spooky\n\n\ndef run() -> int:\n    return spooky()\n",
        encoding="utf-8",
    )
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "helpers.py").write_text(
        "def spooky() -> int:\n    return 1\n",
        encoding="utf-8",
    )
    db = CodeDB(tmp_path)
    CodeProcessor(db, tmp_path).process()
    try:
        shown = get_symbol_invokes(db, "pkg.prod.run")
        assert "tests.helpers.spooky" in shown
        assert "tests/helpers.py" in shown
        via_relations = get_symbol_relations(
            db,
            "pkg.prod.run",
            relation="dependencies",
            include_tests=False,
        )
        assert "tests.helpers.spooky" in via_relations
    finally:
        db.close()


def test_symbol_references_and_invokes_exclude_type_annotations(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text("# test fixture\n", encoding="utf-8")
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "target.py").write_text("class Thing:\n    pass\n", encoding="utf-8")
    (pkg / "user.py").write_text(
        "from pkg.target import Thing\n\n"
        "def make() -> Thing:\n"
        "    _ = Thing\n"
        "    return Thing()\n\n"
        "ALIAS = Thing\n",
        encoding="utf-8",
    )
    db = CodeDB(tmp_path)
    CodeProcessor(db, tmp_path).process()
    try:
        refs = get_symbol_references(db, "pkg.target.Thing", include_tests=False)
        assert "(C)" in refs
        assert "(A)" in refs
        assert "## Type Annotations" not in refs
        assert "pkg.user.make (C) (A)" in refs

        invokes = get_symbol_invokes(db, "pkg.user.make")
        assert "pkg.target.Thing (C)" in invokes
        assert "## Type Annotations" not in invokes
        assert "Type Annotations:" not in get_symbol(db, "pkg.user.make", include_tests=False)
    finally:
        db.close()


def test_symbol_relations_page_footer(monkeypatch) -> None:
    monkeypatch.setattr(symbol_references_mod, "_MAX_ENTRIES", 2)
    rows = [
        {
            "source_path": f"a{index}.py",
            "source_line": 1,
            "ref_kind": "call",
            "source_qualified_name": f"a{index}.run",
        }
        for index in range(5)
    ]
    page_one = _format_reference_rows(rows, page=1)
    page_two = _format_reference_rows(rows, page=2)
    assert "a0.run" in page_one
    assert "a2.run" not in page_one
    assert "a2.run" in page_two
    assert "… page 1 of 3 (2 of 5 dependents)" in page_one
    assert _format_reference_rows(rows, page=4) == "No more dependents; page 4 is past 3."
