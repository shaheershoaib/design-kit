"""Refresh only the two bundled skills from stable, immutable upstream revisions."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = Path("plugins/design-kit")
MANIFESTS = [PLUGIN/".claude-plugin/plugin.json", PLUGIN/".codex-plugin/plugin.json",
             Path(".claude-plugin/marketplace.json")]
SOURCES = {
    "impeccable": ("pbakaus/impeccable", "skill-v", ".claude/skills/impeccable"),
    "caliper": ("shaheershoaib/caliper", "v", "skills/caliper"),
}
LAUNCHER = "scripts/impeccable"
SEMVER = r"(?:0|[1-9]\d{0,5})\.(?:0|[1-9]\d{0,5})\.(?:0|[1-9]\d{0,5})"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def version(text):
    require(re.fullmatch(SEMVER, text, re.ASCII), "Expected a stable version")
    return tuple(map(int, text.split(".")))


def read_json(path):
    return json.loads(path.read_bytes())


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def git(*args, cwd=None, data=None, seconds=30):
    return subprocess.run(["git", *args], cwd=cwd, input=data, stdout=subprocess.PIPE,
                          check=True, timeout=seconds, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}).stdout


def url(name):
    return f"https://github.com/{SOURCES[name][0]}.git"


def latest(name, pin, refs):
    prefix = SOURCES[name][1]
    found = {}
    for line in refs.splitlines():
        sha, ref = line.split()
        tag = ref.removeprefix("refs/tags/")
        raw = tag.removesuffix("^{}")
        if not raw.startswith(prefix) or not re.fullmatch(SEMVER, raw[len(prefix):], re.ASCII):
            continue
        require(re.fullmatch("[0-9a-f]{40}", sha), "Invalid upstream commit")
        if tag != raw or raw not in found:
            found[raw] = sha
    require(found.get(pin["tag"]) == pin["commit"], f"{name}: installed tag missing or moved")
    selected = max(found, key=lambda tag: version(tag[len(prefix):]))
    return selected, found[selected]


def inventory(path):
    require(not path.is_symlink(), "Unexpected symbolic link")
    files = {}
    for p in sorted(path.rglob("*")):
        require(not p.is_symlink(), "Unexpected symbolic link")
        if p.is_file():
            files[p.relative_to(path).as_posix()] = (bool(p.stat().st_mode & 0o111), p.read_bytes())
    return files


def digest(files):
    tree = hashlib.sha256()
    for key, (executable, data) in sorted(files.items()):
        tree.update(f"{key}\0{int(executable)}\0".encode())
        tree.update(hashlib.sha256(data).digest())
    return tree.hexdigest()


def snapshot(name, commit):
    """Read Git objects without checking out or executing third-party code."""
    require(re.fullmatch("[0-9a-f]{40}", commit), "Invalid upstream commit")
    prefix = SOURCES[name][2]
    extras = ["LICENSE", "NOTICE.md"] if name == "impeccable" else []
    with tempfile.TemporaryDirectory() as tmp:
        def run(*args, **kwargs):
            return git(*args, cwd=tmp, **kwargs)
        run("init", "-q")
        run("remote", "add", "origin", url(name))
        run("fetch", "-q", "--depth=1", "--filter=blob:none", "--no-tags", "origin", commit, seconds=120)
        require(run("rev-parse", "FETCH_HEAD^{commit}").decode().strip() == commit, "Unexpected commit")
        tree = run("ls-tree", "-rz", commit, "--", prefix, *extras)
        objects = {}
        for row in tree.rstrip(b"\0").split(b"\0"):
            meta, path = row.decode("utf-8").split("\t", 1)
            mode, kind, oid = meta.split()
            require(kind == "blob" and mode in ("100644", "100755"), "Reject links and submodules")
            rel = path if path in extras else path.removeprefix(prefix + "/")
            require(rel not in objects and all(re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", x)
                                               for x in rel.split("/")), "Unsafe or duplicate path")
            objects[rel] = (mode == "100755", oid)
        require(1 <= len(objects) <= 300, "Unexpected skill size")
        request = "".join(oid + "\n" for _, oid in objects.values()).encode()
        run("fetch", "-q", "--stdin", "--no-tags", "--no-write-fetch-head", "origin",
            data=request, seconds=120)
        sizes = run("cat-file", "--batch-check=%(objectsize)", data=request)
        require(sum(map(int, sizes.split())) <= 12_000_000, "Bundle exceeds size budget")
        return {rel: (mode, run("cat-file", "blob", oid)) for rel, (mode, oid) in objects.items()}


def validate(name, pin, files):
    repo, prefix, _ = SOURCES[name]
    require(pin["repo"] == repo and pin["tag"].startswith(prefix), f"{name}: wrong source")
    require(re.fullmatch("[0-9a-f]{40}", pin["commit"]), "Invalid commit")
    number = pin["tag"][len(prefix):]
    version(number)
    require(digest(files) == pin["sha256"], f"{name}: snapshot drift")
    parts = files["SKILL.md"][1].decode("utf-8").split("---", 2)
    require(len(parts) == 3 and not parts[0].strip(), f"{name}: malformed skill")
    _, header, body = parts
    require(re.search(f"^name: {name}$", header, re.M), f"{name}: wrong skill name")
    require(re.search(r"^description: +\S", header, re.M), f"{name}: missing description")
    references = (["reference/new-work.md", "reference/craft-floor.md"] if name == "impeccable"
                  else ["references/design.md", "references/review.md", "references/browser.md"])
    require("## " in body and all(ref in body and ref in files and files[ref][1].strip()
                                 for ref in references), f"{name}: missing instructions or references")
    require(re.search(r'^ *version: "?' + re.escape(number) + r'"?$', header, re.M),
            f"{name}: tag and skill version differ")
    expected = {LAUNCHER} if name == "impeccable" else set()
    require({f for f in files if files[f][0]} == expected, f"{name}: unexpected executable")
    require(b"Apache License" in files["LICENSE"][1], f"{name}: unexpected license")


def check_pins(root):
    pins = read_json(root/"upstreams.json")
    require(set(pins) == set(SOURCES), "Wrong set of dependencies")
    for name, pin in pins.items():
        validate(name, pin, inventory(root/PLUGIN/"skills"/name))
    return pins


def refresh(root=ROOT, *, verify=False):
    pins = check_pins(root)
    changes = {}
    for name, pin in pins.items():
        refs = git("ls-remote", "--tags", url(name), "refs/tags/" + SOURCES[name][1] + "*").decode()
        tag, sha = latest(name, pin, refs)
        if verify:
            require(digest(snapshot(name, pin["commit"])) == pin["sha256"], f"{name}: upstream mismatch")
        print(f"{name}: {pin['tag']} -> {tag} ({sha})", flush=True)
        if verify or pin["tag"] == tag:
            continue
        path = root/PLUGIN/"skills"/name
        current, candidate = inventory(path), snapshot(name, sha)
        require(candidate.keys() == current.keys(), f"{name}: file inventory changed, review required")
        for key in ("LICENSE", "NOTICE.md" if name == "impeccable" else "NOTICE"):
            require(candidate[key][1].strip() == current[key][1].strip(), f"{name}: notice or license changed")
        pin.update(tag=tag, commit=sha, sha256=digest(candidate))
        validate(name, pin, candidate)
        changes[path] = candidate
    if not changes:
        return False

    manifests = [read_json(root/path) for path in MANIFESTS]
    entries = [*manifests[:2], manifests[2]["plugins"][0]]
    require(len({m["version"] for m in entries}) == 1, "Inconsistent plugin versions")
    major, minor, patch = version(entries[0]["version"])
    for entry in entries:
        entry["version"] = f"{major}.{minor}.{patch + 1}"
    # All candidates must pass before the first write. CI works in a disposable checkout.
    for path, files in changes.items():
        for name, (_, data) in files.items():
            (path/name).write_bytes(data)
    for file, doc in zip(MANIFESTS, manifests):
        write_json(root/file, doc)
    write_json(root/"upstreams.json", pins)
    print("Candidate plugin", entries[0]["version"])
    return True


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-pins", action="store_true", help="Only compare pinned trees with GitHub")
    refresh(verify=parser.parse_args().verify_pins)
