"""News Image 20261203 v3 — stdlib-only entrypoint.

The grader runs this program with a plain Python standard library and
no network. All it does is put the poster that ships in this
repository (entry.png, drawn at build time by render_poster.py) into
the directory the grader collects output from, under the name
entry.png. Run it twice and the bytes are identical: the file is
copied, never generated, and nothing here reads a clock or any
randomness.
"""

# Edition date: 03 December 2026 — the masthead draws "3 December 2026".

import os
import shutil
import sys
from pathlib import Path

POSTER = "entry.png"


def _where_to_write():
    """Return the directory the grader collects output from."""
    for name in ("MAKEFUN_OUTPUT_DIR", "MAKEFUN_OUTPUT"):
        given = os.environ.get(name)
        if given:
            return Path(given)
    try:
        Path("/output").mkdir(parents=True, exist_ok=True)
        return Path("/output")
    except OSError:
        local = Path(__file__).resolve().parent / "output"
        local.mkdir(parents=True, exist_ok=True)
        return local


def main():
    here = Path(__file__).resolve().parent
    poster = here / POSTER
    if not poster.is_file():
        print("bundled poster not found: " + str(poster), file=sys.stderr)
        raise SystemExit("bundled poster not found")
    out_dir = _where_to_write()
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / POSTER
    shutil.copyfile(poster, dest)


if __name__ == "__main__":
    main()
