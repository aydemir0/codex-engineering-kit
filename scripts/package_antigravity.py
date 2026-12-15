"""Build a standalone Antigravity plugin from the shared CEK verifier."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def build_plugin(output: Path) -> None:
    """Stage the package, then publish it into a new local directory."""
    output = output.expanduser().absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"choose a new output directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".cek-build-", dir=output.parent) as temporary:
        package = Path(temporary) / "cek-workflows"
        ignore_generated = shutil.ignore_patterns("__pycache__", "*.pyc")
        shutil.copytree(ROOT / "integrations" / "antigravity", package, ignore=ignore_generated)
        shutil.copyfile(ROOT / "LICENSE", package / "LICENSE")
        scripts = package / "skills" / "cek-verify" / "scripts"
        shutil.copytree(ROOT / "verification", scripts / "verification", ignore=ignore_generated)
        runtime = scripts / "runtime"
        runtime.mkdir()
        for filename in ("bounded_output.py", "state.py"):
            shutil.copyfile(ROOT / "runtime" / filename, runtime / filename)
        package.rename(output)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="New local plugin directory.")
    args = parser.parse_args()
    try:
        build_plugin(args.output)
    except OSError as exc:
        parser.exit(1, f"Unable to package Antigravity plugin: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
