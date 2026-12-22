"""Build reproducible ZIPs. Only the scheduled workflow can publish them."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZipInfo

from check import check
from update import MANIFESTS, PLUGIN, ROOT, SOURCES, git, read_json, require

REPO = "shaheershoaib/design-kit"
DIST = ROOT / "dist"
ARCHIVES = ["design-kit.zip", "design-skill.zip"]
ASSETS = [*ARCHIVES, "SHA256SUMS"]


def archive(name, folder, files):
    with ZipFile(DIST / name, "w") as output:
        for key, (mode, data) in sorted(files.items()):
            info = ZipInfo(f"{folder}/{key}")
            info.create_system = 3
            info.external_attr = mode << 16
            output.writestr(info, data)
    with ZipFile(DIST / name) as result:
        require(result.testzip() is None and len(result.infolist()) == len(files), "Invalid archive")


def build():
    """Package the Git index, including permission bits, without workstation files."""
    number = check()
    paths = [".agents/plugins/marketplace.json", ".claude-plugin/marketplace.json",
             "LICENSE", "NOTICE", "README.md", "upstreams.json", str(PLUGIN)]
    files = {}
    for row in git("ls-files", "--stage", "-z", "--", *paths).split(b"\0"):
        if not row:
            continue
        meta, key = row.decode().split("\t", 1)
        mode, oid, stage = meta.split()
        require(mode in {"100755", "100644"} and stage == "0", "Invalid file mode or unmerged file")
        data = (ROOT / key).read_bytes()
        require(not (ROOT / key).is_symlink(), "Unexpected symlink")
        files[key] = (int(mode, 8), data)
    require(all(name in files for name in paths[:-1]) and f"{PLUGIN}/hooks/hooks.json" in files,
            "Missing files in Git index")
    git("diff", "--exit-code", "--", *paths)
    checks = {key: sha256(data).hexdigest() for key, (_, data) in files.items()}
    files["checksums.json"] = (0o100644, (json.dumps(checks, indent=2, sort_keys=True) + "\n").encode())
    prefix = f"{PLUGIN}/skills/design/"
    skill = {k[len(prefix):]: value for k, value in files.items() if k.startswith(prefix)}
    require("SKILL.md" in skill and "references/review.md" in skill, "Missing Design guide")
    skill["LICENSE"] = files["LICENSE"]
    skill["NOTICE"] = (0o100644, files["NOTICE"][1].split(b"\n\n")[0] + b"\n")
    DIST.mkdir(exist_ok=True)
    archive(ARCHIVES[0], "design-kit", files)
    archive(ARCHIVES[1], "design", skill)
    hashes = "".join(f"{sha256((DIST / name).read_bytes()).hexdigest()}  {name}\n" for name in ARCHIVES)
    (DIST / "SHA256SUMS").write_bytes(hashes.encode())
    print("Design Kit", number, flush=True)
    print(hashes, end="", flush=True)
    return "v" + number, sha256(hashes.encode()).hexdigest()


def candidate():
    paths = ["upstreams.json", *map(str, MANIFESTS), *(str(PLUGIN / "skills" / name) for name in SOURCES)]
    git("add", "-u", "--", *paths)
    return git("write-tree").decode().strip()


def gh(*args):
    return subprocess.run(["gh", *args], check=True, stdout=subprocess.PIPE, text=True, timeout=90).stdout


def current_main(expected):
    actual = gh("api", f"repos/{REPO}/commits/main", "--jq", ".sha").strip()
    require(actual == expected, "Main advanced. Rerun on the new head.")


def publish(tag, tree, checksum):
    require(os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == "refs/heads/main"
            and os.getenv("GITHUB_EVENT_NAME") in ("schedule", "workflow_dispatch"), "Wrong release context")
    require(tree == os.environ["TESTED_TREE"] and checksum == os.environ["TESTED_HASH"],
            "Candidate changed after validation")
    base = os.environ["GITHUB_SHA"]
    require(git("rev-parse", "HEAD").decode().strip() == base, "Unexpected checkout")
    current_main(base)
    changed = tree != git("rev-parse", "HEAD^{tree}").decode().strip()
    existing = git("ls-remote", "origin", f"refs/tags/{tag}").decode().split()
    if existing:
        require(not changed, "Refusing to reuse a version")
        result = json.loads(gh("release", "view", tag, "--repo", REPO, "--json", "assets,isDraft,isPrerelease"))
        require(not result["isDraft"] and not result["isPrerelease"]
                and {item["name"] for item in result["assets"]} == set(ASSETS), "Incomplete release")
        print(f"No updates. {tag} already published.")
        return
    head = base
    if changed:
        git("-c", "user.name=github-actions[bot]", "-c",
            "user.email=41898282+github-actions[bot]@users.noreply.github.com",
            "commit", "-m", f"chore(deps): refresh Design Kit guides for {tag}")
        head = git("rev-parse", "HEAD").decode().strip()
        require(git("rev-parse", "HEAD^{tree}").decode().strip() == tree, "Commit changed")
        git("-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential",
            "push", "origin", "HEAD:refs/heads/main", seconds=90)
    current_main(head)
    notes = "\n".join(f"* [{name} {p['tag']}](https://github.com/{p['repo']}/tree/{p['commit']})"
                      for name, p in read_json(ROOT / "upstreams.json").items())
    notes += "\n\nUse design-kit.zip for both clients or design-skill.zip for the workflow alone."
    print(gh("release", "create", tag, *[str(DIST / name) for name in ASSETS], "--repo", REPO,
             "--target", head, "--title", f"Design Kit {tag}", "--notes", notes).strip())


if __name__ == "__main__":
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--candidate", action="store_true")
    mode.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if args.candidate or args.publish:
        tree = candidate()
    tag, checksum = build()
    if args.candidate:
        with Path(os.environ["GITHUB_OUTPUT"]).open("a") as out:
            print(f"tree={tree}\nchecksum={checksum}", file=out)
    if args.publish:
        publish(tag, tree, checksum)
