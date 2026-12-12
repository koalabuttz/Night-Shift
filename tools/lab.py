"""Materialize a release's comparison lab from the project's Git history."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import mkdtemp

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def revision(name):
    commit = git("log", "-1", "--format=%H",
                 "--grep=^Night-Shift-Build: " + name + "$", "HEAD")
    if not commit.strip():
        raise SystemExit(f"Missing {name}. Use a full clone with the build's history.")
    return commit.strip().decode()


def prepare(folder, version, current):
    block = folder / "block"
    if version == current:
        shutil.copytree(ROOT / "src", block, ignore=shutil.ignore_patterns("__pycache__", ".build"))
    else:
        rev = revision(version)
        folder.mkdir(parents=True)
        archive = folder / "src.tar"
        archive.write_bytes(git("archive", rev, "src"))
        with tarfile.open(archive) as tar:
            tar.extractall(folder, filter="data")
        archive.unlink()
        (folder / "src").rename(block)
    (block / ".build").mkdir(exist_ok=True)
    (folder / "output/game").mkdir(exist_ok=True, parents=True)
    with (folder / "build.log").open("w") as log:
        subprocess.run([sys.executable, "block/build.py"], cwd=folder, stdout=log, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="new directory for this lab")
    args = parser.parse_args()
    current = json.loads((ROOT / "release.json").read_text())["id"]
    (ROOT / "dist").mkdir(exist_ok=True)
    if args.out:
        out = args.out.resolve()
        out.mkdir(parents=True)
    else:
        out = Path(mkdtemp(prefix=current + "-", dir=ROOT / "dist"))
    print(f"Preparing {out}", flush=True)
    for name in ["lab", "web"]:
        if (ROOT / name).is_dir():
            shutil.copytree(ROOT / name, out, dirs_exist_ok=True)
    for folder in ["proof", "data", "results", "frames"]:
        (out / folder).mkdir(exist_ok=True)
    for alias, version in json.loads((out / "layout.json").read_text()).items():
        prepare(out / alias, version, current)
    if current == "pulse25":
        # The original trial generator inserts a pass into the unspecialized player.
        player = out / "player/block/build.py"
        insertion = "    import shared\n    src=shared.apply(src,T,'flow_wide_loom')\n"
        source = player.read_text()
        assert source.count(insertion) == 1
        player.write_text(source.replace(insertion, ""))
        for name, path in [("d64", "output/game/night-shift-v5.d64"),
                           ("prg", "block/.build/extracted.prg")]:
            shutil.copyfile(out / "player" / path, out / f"Night-Shift-Pulse25.{name}")
        with (out / "player/build.log").open("w") as log:
            subprocess.run([sys.executable, "block/build.py"], cwd=out / "player", stdout=log, check=True)
    print(f"Lab ready in {out}")


if __name__ == "__main__":
    main()
