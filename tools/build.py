"""Build one Night Shift revision in an isolated copy of its original layout."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def build(root=ROOT, *, web=False, destination=None):
    release = json.loads((root / "release.json").read_text())
    destination = destination or root / "dist"
    if web and not (root / "web/host.py").is_file():
        raise SystemExit("This build has no standalone web player.")
    with TemporaryDirectory(prefix="night-shift-") as directory:
        stage = Path(directory)
        game = stage / "joy"
        block = game / "block"
        shutil.copytree(root / "src", block, ignore=shutil.ignore_patterns(".build", "__pycache__"))
        (block / ".build").mkdir()
        (game / "output/game").mkdir(parents=True)
        subprocess.run([sys.executable, "block/build.py"], cwd=game, check=True)
        disk, = (game / "output/game").glob("*.d64")
        products = {"d64": disk, "prg": block / ".build/extracted.prg"}
        if web:
            shutil.copytree(root / "web", stage, dirs_exist_ok=True)
            if release["id"] == "pulse25":
                # The trial harness names its winning configuration flow_wide_loom.
                shutil.copytree(block / ".build", stage / "flow_wide_loom/block/.build")
            subprocess.run([sys.executable, "host.py"], cwd=stage, check=True)
            products["html"], = stage.glob("Night-Shift-*.html")
        destination.mkdir(exist_ok=True, parents=True)
        for kind, path in products.items():
            shutil.copyfile(path, destination / f"night-shift.{kind}")
    return release, destination


def check(release, directory, web=False):
    for kind, expected in release["sha256"].items():
        file = directory / f"night-shift.{kind}"
        if kind == "html" and not web:
            continue
        if not file.exists():
            raise SystemExit(f"Missing {file}")
        actual = hashlib.sha256(file.read_bytes()).hexdigest()
        if actual != expected:
            raise SystemExit(f"{file.name} expected {expected}, got {actual}")
        print(f"{release['id']}  {file.name}  {actual}  OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--web", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    release, directory = build(web=args.web)
    if args.check:
        check(release, directory, args.web)
    print(f"Built {release['id']} in {directory}")
