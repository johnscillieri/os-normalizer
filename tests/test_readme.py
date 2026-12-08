"""Run the README's Python examples and check their commented output (issue #116).

Each ```python block runs top to bottom in its own namespace. A statement with a trailing comment
is checked against it:

- ``print(a, b)  # x y``: the printed line must equal ``x y``.
- ``expr  # 'value'``: ``repr(expr)`` must equal ``'value'``.

A ```toml block whose first line is ``# <name>.toml`` is written to that file in the working
directory first, so examples can load it.
"""

import ast
import contextlib
import io
import re
import tokenize
from pathlib import Path

import pytest

from os_normalizer import clear_overrides, datastore
from os_normalizer.overrides import ENV_VAR

README = Path(__file__).resolve().parent.parent / "README.md"
FENCE = re.compile(r"^```(\w+)\n(.*?)^```", re.MULTILINE | re.DOTALL)
TOML_NAME = re.compile(r"#\s*(\S+\.toml)\s*$")


def _blocks(lang: str) -> list[tuple[int, str]]:
    """Return (README line number, code) for every fenced block in `lang`."""
    text = README.read_text(encoding="utf-8")
    return [(text.count("\n", 0, m.start()) + 1, m.group(2)) for m in FENCE.finditer(text) if m.group(1) == lang]


def _trailing_comments(code: str) -> dict[int, str]:
    """Map a line number to the text of the comment that ends that line after code."""
    comments = {}
    for tok in tokenize.generate_tokens(io.StringIO(code).readline):
        if tok.type == tokenize.COMMENT and tok.line[: tok.start[1]].strip():
            comments[tok.start[0]] = tok.string.removeprefix("#").strip()
    return comments


def _actual(stmt: ast.Expr, namespace: dict) -> str:
    """Evaluate a checked expression statement and return the text its comment should show."""
    node = stmt.value
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            eval(compile(ast.Expression(node), README.name, "eval"), namespace)  # noqa: S307 - runs README's own code
        return out.getvalue().rstrip("\n")
    return repr(eval(compile(ast.Expression(node), README.name, "eval"), namespace))  # noqa: S307 - same


@pytest.fixture(autouse=True)
def _clean(monkeypatch, tmp_path):
    monkeypatch.delenv(ENV_VAR, raising=False)
    monkeypatch.chdir(tmp_path)
    for _line, code in _blocks("toml"):
        if name := TOML_NAME.match(code.splitlines()[0]):
            (tmp_path / name.group(1)).write_text(code, encoding="utf-8")
    clear_overrides()
    yield
    clear_overrides()
    datastore.reset()


PYTHON_BLOCKS = _blocks("python")


def test_readme_has_python_examples():
    assert len(PYTHON_BLOCKS) >= 4


@pytest.mark.parametrize(("start", "code"), PYTHON_BLOCKS, ids=[f"README.md:{line}" for line, _ in PYTHON_BLOCKS])
def test_readme_example(start, code):
    comments = _trailing_comments(code)
    namespace: dict = {}
    checked = 0
    for stmt in ast.parse(code).body:
        line = stmt.end_lineno
        expected = comments.get(line)
        if expected is None:
            exec(compile(ast.Module([stmt], []), README.name, "exec"), namespace)  # noqa: S102 - README's own code
            continue
        assert isinstance(stmt, ast.Expr), f"README.md:{start + line}: a trailing comment must follow an expression"
        assert _actual(stmt, namespace) == expected, f"README.md:{start + line}"
        checked += 1
    assert checked, f"README.md:{start}: block has no checked output"
