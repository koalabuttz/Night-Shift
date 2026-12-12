"""Find and reproduce released Night Shift builds without changing the checkout."""
import argparse
import io
import json
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from pathlib import Path

from build import ROOT, build, check


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def milestones():
    result = {}
    history = git("log", "--reverse", "--first-parent",
                  "--format=%H%x09%(trailers:key=Night-Shift-Build,valueonly,separator=,)")
    for line in history.decode().splitlines():
        commit, key = line.split("\t", 1)
        if not key:
            continue
        if key in result:
            raise SystemExit(f"Duplicate build identifier {key} in history")
        release = json.loads(git("show", f"{commit}:release.json"))
        if release["id"] != key:
            raise SystemExit(f"Build ID mismatch at {commit}")
        result[key] = (commit, release)
    if not result:
        raise SystemExit("No releases in this checkout. Use a full clone of main.")
    return result


def reproduce(key, commit, release):
    with TemporaryDirectory(prefix="night-shift-history-") as directory:
        stage = Path(directory)
        web = "html" in release["sha256"]
        paths = ["src", "release.json"]
        if web:
            paths.append("web")
        data = git("archive", commit, *paths)
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            archive.extractall(stage, filter="data")
        built, destination = build(stage, web=web, destination=ROOT / "dist/history" / key)
        check(built, destination, web)
        print(f"Verified {key} in {destination}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["list", "build", "verify"])
    parser.add_argument("id", nargs="?", help="release ID, for example joyride")
    args = parser.parse_args()
    releases = milestones()
    if args.action == "build":
        if args.id not in releases:
            parser.error("Choose a build ID from " + ", ".join(releases))
        reproduce(args.id, *releases[args.id])
    elif args.id:
        parser.error("Only build takes an ID")
    elif args.action == "list":
        for key, (commit, release) in releases.items():
            print(f"{commit[:10]}  {key:18} {release['name']}")
    else:
        if git("rev-parse", "--is-shallow-repository").strip() == b"true":
            parser.error("Fetch the full history before verifying every release")
        for key, (commit, release) in releases.items():
            reproduce(key, commit, release)
        print(f"Verified {len(releases)} releases.")
