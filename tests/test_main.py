"""Tests for News Image 20261203 v3.

render_poster.py is the build-time PIL renderer (its tests are the v2
gate tests, retargeted). main.py is the stdlib-only entrypoint: it only
copies the pre-rendered entry.png, so it is also tested under a
stdlib-only interpreter with no site-packages.
"""
import ast
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import render_poster as poster

ENTRY_SHA = "d3bbd5b64e63670a115fd4ccb70de7872e1f17dbe2d6046883a490659f36decc"


def render_to(out_dir):
    os.environ["MAKEFUN_OUTPUT_DIR"] = str(out_dir)
    poster.main()
    return Path(out_dir) / "entry.png"


def test_parse_counts():
    stories, left_out, claims = poster.parse_stories(HERE / "STORIES.md")
    assert len(stories) == 32
    assert len({s["region"] for s in stories}) == 7
    pictured = [s for s in stories if s["poster"]]
    assert len(pictured) == 13
    assert claims == (32, 7, 6)
    assert all(s["date"] == "3 December 2026" for s in stories)
    assert all(s["pin"] is not None for s in pictured)
    assert len(left_out) == 3
    assert "## One detail" not in (HERE / "STORIES.md").read_text()


def test_no_hex_colors():
    for name in ("main.py", "render_poster.py"):
        src = (HERE / name).read_text()
        assert re.search(r"#[0-9a-fA-F]{6}", src) is None, name


def test_numbers_in_stories():
    text = (HERE / "STORIES.md").read_text()
    for name in ("main.py", "render_poster.py"):
        tree = ast.parse((HERE / name).read_text())
        missing = []
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, (int, float))
                and not isinstance(node.value, bool)
            ):
                token = str(node.value)
                if token not in text:
                    missing.append(token)
        assert not missing, name + " numbers missing from STORIES.md: " + str(
            sorted(set(missing))
        )


def test_main_stdlib_imports_only():
    tree = ast.parse((HERE / "main.py").read_text())
    allowed = {"os", "shutil", "sys", "pathlib"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] in allowed, alias.name
        elif isinstance(node, ast.ImportFrom):
            assert (node.module or "").split(".")[0] in allowed, node.module


def _run_main_stdlib_only(out_dir, extra_env=None):
    env = {"PATH": "/usr/bin:/bin", "MAKEFUN_OUTPUT_DIR": str(out_dir)}
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        [sys.executable, "-S", str(HERE / "main.py")],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_main_stdlib_copy():
    d = Path(tempfile.mkdtemp())
    r = _run_main_stdlib_only(d)
    assert r.returncode == 0, r.stderr
    out = d / "entry.png"
    assert out.is_file()
    import hashlib

    assert hashlib.sha256(out.read_bytes()).hexdigest() == ENTRY_SHA
    assert out.read_bytes() == (HERE / "entry.png").read_bytes()


def test_main_stdlib_copy_deterministic():
    d0 = Path(tempfile.mkdtemp())
    d1 = Path(tempfile.mkdtemp())
    r0 = _run_main_stdlib_only(d0)
    r1 = _run_main_stdlib_only(d1)
    assert r0.returncode == 0, r0.stderr
    assert r1.returncode == 0, r1.stderr
    assert (d0 / "entry.png").read_bytes() == (d1 / "entry.png").read_bytes()


def test_render_deterministic():
    d0 = Path(tempfile.mkdtemp())
    d1 = Path(tempfile.mkdtemp())
    p0 = render_to(d0)
    p1 = render_to(d1)
    assert p0.read_bytes() == p1.read_bytes()


def test_size_format():
    d = Path(tempfile.mkdtemp())
    p = render_to(d)
    assert p.stat().st_size <= 1024 * 1024
    with Image.open(p) as im:
        assert im.size == (1024, 1024)


def laplacian_var(gray):
    kernel = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=float)
    padded = np.pad(gray, 1, mode="edge")
    out = np.zeros_like(gray, dtype=float)
    for di in range(3):
        for dj in range(3):
            out += kernel[di, dj] * padded[di:di + gray.shape[0], dj:dj + gray.shape[1]]
    return float(out.var())


def test_legibility_300px():
    d = Path(tempfile.mkdtemp())
    p = render_to(d)
    with Image.open(p) as im:
        small = im.convert("L").resize((300, 300))
    gray = np.asarray(small, dtype=float)
    assert laplacian_var(gray) > 1200


def run_all():
    tests = [
        test_parse_counts,
        test_no_hex_colors,
        test_numbers_in_stories,
        test_main_stdlib_imports_only,
        test_main_stdlib_copy,
        test_main_stdlib_copy_deterministic,
        test_render_deterministic,
        test_size_format,
        test_legibility_300px,
    ]
    for t in tests:
        t()
        print("PASS " + t.__name__)
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    run_all()
