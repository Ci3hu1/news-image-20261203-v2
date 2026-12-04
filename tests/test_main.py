"""Tests for News Image 20261203 v2."""
import ast
import os
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import main as poster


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
    src = (HERE / "main.py").read_text()
    assert re.search(r"#[0-9a-fA-F]{6}", src) is None


def test_numbers_in_stories():
    tree = ast.parse((HERE / "main.py").read_text())
    text = (HERE / "STORIES.md").read_text()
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
    assert not missing, "numbers missing from STORIES.md: " + str(sorted(set(missing)))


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
