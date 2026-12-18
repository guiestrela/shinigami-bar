#!/usr/bin/env python3
"""Print a revision-bound manifest for the currently installed Omarchy packages."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


root = Path(sys.argv[1])
source_root = Path(sys.argv[2])
revision = sys.argv[3]
if root != Path("/usr/share/omarchy") or not root.is_dir():
    raise SystemExit("installed package root must be /usr/share/omarchy")
if not source_root.is_absolute() or source_root.resolve(strict=True) != source_root:
    raise SystemExit("official source checkout must be absolute, canonical and unlinked")
if not re.fullmatch(r"[0-9a-f]{40}", revision):
    raise SystemExit("expected a full official source commit SHA")
if any(key.startswith("GIT_") for key in os.environ):
    raise SystemExit("ambient Git overrides are not accepted")

git_env = dict(os.environ, LC_ALL="C", GIT_OPTIONAL_LOCKS="0")


def git(*args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-C", str(source_root), *args],
        env=git_env,
    )


if Path(os.fsdecode(git("rev-parse", "--show-toplevel")).strip()) != source_root:
    raise SystemExit("official source checkout root mismatch")
if git("rev-parse", "HEAD").decode().strip() != revision:
    raise SystemExit("official source checkout revision mismatch")
if git("status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none"):
    raise SystemExit("official source checkout is not clean")
if git("remote", "get-url", "origin").decode().strip() != \
        "https://github.com/omacom/omarchy.git":
    raise SystemExit("source checkout is not from the official Omarchy repository")


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def package(name):
    identity = command("/usr/bin/pacman", "-Q", name)
    parsed_name, version = identity.split(" ", 1)
    if parsed_name != name:
        raise SystemExit(f"unexpected package identity: {identity}")
    return {"name": name, "version": version}


packages = [package("omarchy"), package("omarchy-settings")]
quickshell = package("quickshell")
if any(item["version"] != "4.6.1-1" for item in packages):
    raise SystemExit("installed packages are not the pinned Omarchy 4.6.1-1 pair")
if quickshell["version"] != "0.3.2.r7.g2b4501a-15":
    raise SystemExit("installed Quickshell version is not the pinned 4.6.1 host version")
owners = {}
for subtree in ("bin", "config", "shell"):
    output = command("/usr/bin/pacman", "-Qqo", str(root / subtree))
    names = sorted(set(output.splitlines()))
    if not names or not set(names) <= {"omarchy", "omarchy-settings"}:
        raise SystemExit(f"unexpected package ownership for {subtree}: {names}")
    owners[subtree] = names if len(names) > 1 else names[0]
if owners != {
    "bin": ["omarchy", "omarchy-settings"],
    "config": "omarchy-settings",
    "shell": "omarchy",
}:
    raise SystemExit(f"installed package ownership does not match the 4.6.1 pin: {owners}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


subtrees = []
for name in ("shell", "bin", "config"):
    directory = root / name
    if directory.is_symlink() or not directory.is_dir():
        raise SystemExit(f"missing or linked subtree: {name}")
    paths = sorted(subprocess.check_output([
        "find", str(directory), "-mindepth", "1", "-printf", r"%P\0"
    ]).split(b"\0")[:-1])
    if not paths:
        raise SystemExit(f"empty subtree: {name}")
    policy = "absolute-symlinks" if name == "bin" else "regular-files"
    structure = bytearray()
    content_paths = []
    for relative in paths:
        path = directory / os.fsdecode(relative)
        mode = path.lstat().st_mode
        executable = b"1" if os.access(path, os.X_OK) else b"0"
        if stat.S_ISDIR(mode):
            kind = b"directory"
        elif stat.S_ISREG(mode) and policy == "regular-files":
            kind = b"file"
            content_paths.append(os.fsdecode(relative))
        elif stat.S_ISLNK(mode) and policy == "absolute-symlinks":
            target = os.readlink(path)
            if not os.path.isabs(target) or not path.is_file():
                raise SystemExit(f"invalid package symlink: {path} -> {target}")
            kind = b"symlink"
            structure.extend(relative + b"\0" + kind + b"\0" + target.encode() + b"\0" + executable + b"\0")
            content_paths.append(os.fsdecode(relative))
            continue
        else:
            raise SystemExit(f"unsupported package entry: {path}")
        structure.extend(relative + b"\0" + kind + b"\0" + executable + b"\0")
    if not content_paths:
        raise SystemExit(f"subtree has no content entries: {name}")
    content = subprocess.check_output(
        ["sha256sum", "--", *content_paths], cwd=directory
    )
    subtrees.append(dict(
        path=name,
        entryPolicy=policy,
        entryCount=len(paths),
        inventorySha256=digest(b"\0".join(paths) + b"\0"),
        structureSha256=digest(structure),
        contentSha256=digest(content),
    ))

manifest = dict(
    schemaVersion=2,
    id="installed-package-v4.6.1",
    profile="installed-package",
    repository="https://github.com/omacom/omarchy",
    sourceRevision=revision,
    provenance=dict(kind="package", packages=packages, subtreeOwners=owners),
    quickshellPackage=quickshell,
    notes=("Package-owned installed tree captured from the Omarchy 4.6.1-1 "
           "host; shell/ and config/ match official v4.6.1 at " + revision + "."),
    subtrees=subtrees,
)
if git("rev-parse", "HEAD").decode().strip() != revision or git(
        "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none"):
    raise SystemExit("official source checkout changed during generation")
print(json.dumps(manifest, indent=2))
