"""Works out the next version from the commits since the last release and writes it on request.

Start:  check-pipeline version [--write], in the project's root, when you decide on a release
Needs:  git, and the releases tagged v<major>.<minor>.<patch> (git fetch --tags brings them)
A fix raises the last number (1.0.0 → 1.0.1), a feature the middle one (→ 1.1.0) and a breaking
change, marked with ! after the kind or with BREAKING CHANGE in the message, the first one
(→ 2.0.0); other kinds raise nothing. It lists what changed for the changelog, asks, and writes
the number into each version file the project has: pyproject.toml, package.json, Info.plist.
It is never a step, so no commit and no CI run changes the version.
"""

import argparse
import json
import plistlib
import re
import tomllib
from pathlib import Path

import console_look as console

from check_pipeline.project import run

# MARK: Settings

RELEASE_TAG = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
# The kind of a commit at the start of its subject, its part in brackets, ! when it breaks.
SUBJECT = re.compile(r"^(?P<kind>[a-z]+)(?:\([^)]*\))?(?P<breaking>!)?: (?P<summary>.+)")
BREAKING_NOTE = "BREAKING CHANGE"
KINDS = {"feat": "Added", "fix": "Fixed"}  # a commit's kind and its heading in the changelog
PLACES = {"Changed": 0, "Added": 1, "Fixed": 2}  # which number each heading raises
RECORD_SEPARATOR = "\x1e"  # keeps commits apart in git's output, since messages hold new lines
# Each version file: how to read its version, and how the line that holds it starts. The line
# with exactly that version is changed and nothing else, so comments and layout stay.
VERSION_FILES = {
    "pyproject.toml": (lambda text: tomllib.loads(text).get("project", {}).get("version"),
                       r'^(\s*version\s*=\s*")'),
    "package.json": (lambda text: json.loads(text).get("version"), r'^(\s*"version"\s*:\s*")'),
}
INFO_PLIST = "Info.plist"  # a macOS app's: its version, and a build number counted up by one

type Version = tuple[int, int, int]


# MARK: Working it out


def last_release(root: Path) -> tuple[str, Version]:
    """The newest release tag and its version; an empty tag and 0.0.0 before the first."""
    tags = run(["git", "tag", "--list", "v*", "--sort=-version:refname"], root).output.split()
    for tag in tags:
        if match := RELEASE_TAG.match(tag):
            major, minor, patch = (int(number) for number in match.groups())
            return tag, (major, minor, patch)
    return "", (0, 0, 0)


def commits_since(tag: str, root: Path) -> list[str] | None:
    """The messages of the commits since the tag, without merges; None outside a repository."""
    span = f"{tag}..HEAD" if tag else "HEAD"
    result = run(["git", "log", "--no-merges", f"--format=%B{RECORD_SEPARATOR}", span], root)
    if not result.succeeded:
        return None
    return [message.strip() for message in result.output.split(RECORD_SEPARATOR)
            if message.strip()]


def changes(messages: list[str]) -> list[tuple[str, str]]:
    """What reaches people, under Keep a Changelog's headings: breaking changes first, then
    features, then fixes; other kinds, such as docs or refactor, are left out."""
    found = []
    for message in messages:
        subject = SUBJECT.match(message)
        if not subject:
            continue
        if subject["breaking"] or BREAKING_NOTE in message:
            found.append(("Changed", subject["summary"]))
        elif subject["kind"] in KINDS:
            found.append((KINDS[subject["kind"]], subject["summary"]))
    return sorted(found, key=lambda change: PLACES[change[0]])


def raised(version: Version, place: int) -> Version:
    major, minor, patch = (
        number + 1 if index == place else 0 if index > place else number
        for index, number in enumerate(version))
    return major, minor, patch


# MARK: Writing it


def write_version(root: Path, version: str) -> list[str]:
    """Writes the version into every version file the project has; returns their names."""
    written = []
    for name, (read, line_start) in VERSION_FILES.items():
        path = root / name
        text = path.read_text() if path.is_file() else ""
        try:
            old = read(text)
        except ValueError:  # an empty or broken file is left as it is, and not named as written
            continue
        if not isinstance(old, str):
            continue
        line = re.compile(line_start + re.escape(old) + '(")', re.MULTILINE)
        text, count = line.subn(rf"\g<1>{version}\g<2>", text, count=1)
        if count:
            path.write_text(text)
            written.append(name)
    plist = root / INFO_PLIST
    try:
        info = plistlib.loads(plist.read_bytes()) if plist.is_file() else None
    except ValueError:  # plistlib's InvalidFileException is one
        info = None
    if isinstance(info, dict):
        info["CFBundleShortVersionString"] = version
        build = str(info.get("CFBundleVersion", ""))
        if build.isdigit():
            info["CFBundleVersion"] = str(int(build) + 1)
        plist.write_bytes(plistlib.dumps(info))
        written.append(INFO_PLIST)
    return written


# MARK: Run


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="check-pipeline version",
                                     description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="write it without asking")
    write = parser.parse_args(arguments).write
    root = Path.cwd()
    tag, current = last_release(root)
    shown = ".".join(map(str, current))
    since = tag or "the first commit"
    console.heading(f"{root.name} · version", f"{shown}, since {since}")
    messages = commits_since(tag, root)
    if messages is None:
        console.stopped("git could not list the commits", "Run it in a git repository's root.")
        return 2
    found = changes(messages)
    if not found:
        console.frame("Version stays", [
            f"{shown}: none of the {len(messages)} commits since {since} is a feature, a fix "
            "or a breaking change"], console.SUCCESS)
        return 0
    console.group("For the changelog")
    console.table(found)
    biggest_heading = found[0][0]  # changes() sorts the one that raises the most first
    new = ".".join(map(str, raised(current, PLACES[biggest_heading])))
    question = f"Write {new} into the version files?"
    if not write and not (console.can_ask() and console.ask_yes_no(question)):
        console.frame("Next version", [new, "Nothing written; --write writes it."],
                      console.SUCCESS)
        return 0
    written = write_version(root, new)
    where = f"in {', '.join(written)}" if written else "(no version file here; the tag holds it)"
    console.frame("Version written", [f"{shown} → {new} {where}",
                                      f"Commit it, then tag the release v{new}."],
                  console.SUCCESS)
    return 0
