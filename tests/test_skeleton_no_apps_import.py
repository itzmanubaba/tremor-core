"""fix (5): the skeleton coder must not reach into legacy apps/ (apps.terminal). The edit helpers now live in
skeleton/core/edits.py; apps/terminal re-exports them. This test fails if any skeleton/apps module imports from
the top-level apps/ package again."""
import ast
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CODER = ROOT / "skeleton" / "apps" / "coder"


def _apps_imports(path: pathlib.Path) -> list[str]:
    tree = ast.parse(path.read_text(), filename=str(path))
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.split(".")[0] == "apps":
            hits.append(f"{path.name}: from {node.module} import ...")
        if isinstance(node, ast.Import):
            for n in node.names:
                if n.name.split(".")[0] == "apps":
                    hits.append(f"{path.name}: import {n.name}")
    return hits


@pytest.mark.parametrize("py", sorted(CODER.glob("*.py")), ids=lambda p: p.name)
def test_coder_module_does_not_import_from_apps(py):
    assert _apps_imports(py) == []


def test_edit_helpers_come_from_skeleton_core():
    import skeleton.apps.coder.coder as coder
    from skeleton.core import edits as sk_edits
    assert coder.parse_edits is sk_edits.parse_edits
    assert coder.plan is sk_edits.plan
    assert coder.unified is sk_edits.unified


def test_terminal_reexport_is_the_same_object():
    from apps.terminal import edits as term_edits
    from skeleton.core import edits as sk_edits
    assert term_edits.parse_edits is sk_edits.parse_edits
    assert term_edits.Edit is sk_edits.Edit
    assert term_edits.apply_edit is sk_edits.apply_edit
