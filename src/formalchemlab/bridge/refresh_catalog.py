"""Rebuild the packaged module catalog from two local Git trees (defaults to HEAD)."""

import argparse
import hashlib
import json
import subprocess
import tomllib
from pathlib import Path, PurePosixPath

if __package__:
    from . import _catalog
else:
    # Direct script execution needs neither the installed package nor its dependencies.
    from importlib.util import module_from_spec, spec_from_file_location

    spec = spec_from_file_location("_catalog", Path(__file__).with_name("_catalog.py"))
    _catalog = module_from_spec(spec)
    spec.loader.exec_module(_catalog)

DATA = Path(__file__).with_name("data")
EXCLUDED = {"test", "tests", "example", "examples", "chemliblint", ".lake"}


def git(repo, *args):
    command = ["git", "--no-lazy-fetch", "--no-replace-objects", "-C", repo, *args]
    return subprocess.check_output(command, encoding="utf-8")


def sources(repo, commit, root):
    config = tomllib.loads(git(repo, "show", f"{commit}:lakefile.toml"))
    libraries = [lib for lib in config["lean_lib"] if lib["name"] == root]
    if len(libraries) != 1 or root not in config["defaultTargets"]:
        raise ValueError(f"expected one default Lean library: {root}")
    lib = libraries[0]
    # Both upstream main libraries use a single recursive namespace glob.
    # Refuse changes to the source layout instead of silently broadening the scan.
    if (lib.get("roots", [root]) != [root] or lib.get("globs") != [root + ".*"] or
            lib.get("srcDir", config.get("srcDir", ".")) != "."):
        raise ValueError(f"unsupported Lean library layout: {root}")
    tree = git(repo, "ls-tree", "-rz", "--full-tree", commit, "--", root + "/")
    for item in tree.split("\0"):
        if not item:
            continue
        metadata, path = item.split("\t", 1)
        if not metadata.startswith("100") or not path.endswith(".lean"):
            continue
        parts = PurePosixPath(path).with_suffix("").parts
        if any(part.casefold() in EXCLUDED for part in parts[1:-1]):
            continue
        if not all(part.isidentifier() for part in parts):
            raise ValueError(f"unsupported module path in {root}")
        yield path, ".".join(parts)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def refresh(args):
    baseline = _catalog.load((DATA / "v05_module_map.json").read_bytes())
    legacy = _catalog.index_modules(baseline["modules"])
    entries = {}
    commits = {}
    for repo, root in _catalog.ROOTS.items():
        directory = getattr(args, repo)
        ref = getattr(args, repo + "_ref")
        commit = git(directory, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()
        commits[repo + "_commit"] = commit
        for path, module in sources(directory, commit, root):
            alias = "ChemPaperLib" + module.removeprefix(root)
            key = alias.replace(".", "/") + ".lean"
            if key in entries:
                raise ValueError(f"duplicate catalog alias: {alias}")
            entries[key] = dict(repo=repo, old_module=alias, new_module=module, new_path=path)

    modules = _catalog.index_modules(entries)
    _, counts = _catalog.inventory(modules, _catalog.REFERENCES)
    missing = sorted(legacy.keys() - modules.keys())
    if missing:
        raise ValueError(f"missing legacy catalog aliases: {missing}")
    metadata = {**commits, **counts}
    data = canonical(dict(schema_version=3, compat_tag=baseline["compat_tag"],
                          compat_commit=baseline["compat_commit"], modules=entries, **metadata))
    anchor = dict(file="module_map.json", sha256=hashlib.sha256(data).hexdigest(), **metadata)
    anchor_data = canonical(anchor)
    for name, content in ((anchor["file"], data), ("catalog_anchor.json", anchor_data)):
        path = DATA / name
        if not path.exists() or path.read_bytes() != content:
            path.write_bytes(content)
    print(anchor_data.decode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for repo in _catalog.ROOTS:
        parser.add_argument("--" + repo, type=Path, required=True)
        parser.add_argument("--" + repo + "-ref", default="HEAD")
    refresh(parser.parse_args())


if __name__ == "__main__":
    main()
