"""Check the packaged plugin and its pinned skills without executing upstream code."""
import re
import subprocess

from update import MANIFESTS, PLUGIN, ROOT, check_pins, read_json, require, version


def check_metadata(root):
    claude, codex, market = (read_json(root / path) for path in MANIFESTS)
    agents = read_json(root / ".agents/plugins/marketplace.json")
    require(market["name"] == agents["name"] == "shaheer-design", "Marketplace name mismatch")
    [listing], [local] = market["plugins"], agents["plugins"]
    source = f"./{PLUGIN.as_posix()}"
    require(listing["source"] == source and local["source"] == {"source": "local", "path": source},
            "Wrong marketplace path")
    require(all(m["name"] == PLUGIN.name for m in (listing, local, claude, codex)), "Wrong plugin name")
    require(claude["license"] == codex["license"] == "Apache-2.0", "Wrong plugin license")
    require(claude["author"] == codex["author"] == market["owner"], "Author mismatch")
    require(claude["description"] == codex["description"] == listing["description"], "Description mismatch")
    require(codex["skills"] == "./skills/", "Wrong Codex skills path")
    number = claude["version"]
    version(number)
    require(number == codex["version"] == listing["version"], "Plugin versions differ")
    hooks = read_json(root / PLUGIN / "hooks/hooks.json")["hooks"]
    require(set(hooks) == {"UserPromptSubmit", "PostToolUse", "Stop"}, "Unexpected lifecycle events")
    command = 'python3 -B "${CLAUDE_PLUGIN_ROOT}/scripts/hook.py"'
    for event, handlers in hooks.items():
        require(handlers == [{"hooks": [{"type": "command", "command": command, "timeout": 10}]}],
                f"Unexpected {event} command")
    return number


def check_engine(scripts):
    launcher = (scripts / "impeccable").read_bytes()
    require(launcher.startswith(b"#!/bin/sh\n") and all(token in launcher for token in (
            b"engine-checksums.txt", b"sha256sum", b"run_engine()", b'run_engine "$cached"',
            b'IMPECCABLE_SKILL_DIR', b'IMPECCABLE_BIN')),
            "Unexpected Impeccable launcher")
    engine = (scripts / "VERSION").read_text().strip()
    version(engine)
    assets = set()
    for line in (scripts / "engine-checksums.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        number, asset, checksum = line.split()
        require(number == engine and re.fullmatch("[0-9a-f]{64}", checksum) and asset not in assets,
                f"Bad engine checksum entry for {asset}")
        assets.add(asset)
    for platform in ("darwin-arm64", "darwin-x64", "linux-arm64", "linux-x64"):
        require(f"impeccable-{platform}" in assets, f"Missing checksum for {platform}")


def check_syntax(root=ROOT):
    """Parse the scripts as data in the read-only test job. Never invoke a bundled script."""
    skills = root / PLUGIN / "skills"
    for scripts in (skills / "caliper/scripts", skills / "impeccable/scripts"):
        for path in sorted(scripts.iterdir()):
            if path.name == "impeccable":
                command = ["sh", "-n"]
            elif path.suffix in (".js", ".cjs"):
                command = ["node", "--check"]
            else:
                continue
            result = subprocess.run(command, input=path.read_bytes(), capture_output=True, timeout=10)
            require(result.returncode == 0, f"Invalid syntax in {path.relative_to(skills)}")


def check(root=ROOT):
    check_pins(root)
    number = check_metadata(root)
    plugin = root / PLUGIN
    for path in ("LICENSE", "NOTICE"):
        require((root / path).read_bytes() == (plugin / path).read_bytes(), f"Plugin {path} differs")
    for component in ("feather", "lucide", "modern-screenshot", "platform-design-skills"):
        require((plugin / "third-party" / component / "LICENSE").read_bytes(), f"Missing {component} license")
    skills = plugin / "skills"
    design = (skills / "design/SKILL.md").read_text(encoding="utf-8")
    require(design.startswith("---\nname: design\n") and
            re.search(r"Load only `impeccable`.*desktop and phone.*`caliper`", design),
            "Expected Impeccable first and Caliper after desktop and phone review")
    for path in ("scripts/hook.py", "scripts/review.py", "skills/design/references/review.md",
                 "skills/caliper/NOTICE", "skills/impeccable/NOTICE.md",
                 "skills/caliper/references/browser.md", "skills/impeccable/reference/new-work.md",
                 "skills/impeccable/reference/craft-floor.md"):
        require((plugin / path).read_bytes(), f"Empty {path}")
    for guide, known in {
        "caliper": {"compare.cjs", "measure.cjs", "views.cjs"},
        "impeccable": {"VERSION", "command-metadata.json", "engine-checksums.txt", "impeccable",
                       "impeccable.cmd", "live-browser-dom.js", "live-browser-ignores.js",
                       "live-browser-session.js", "live-browser.js", "modern-screenshot.umd.js",
                       "data/font-index.json", "data/font-index-failures.json"},
    }.items():
        scripts = skills / guide / "scripts"
        files = {p.relative_to(scripts).as_posix() for p in scripts.rglob("*") if p.is_file() and p.stat().st_size}
        require(files == known, f"{guide}: unexpected or missing scripts")
    check_engine(skills / "impeccable/scripts")
    return number


if __name__ == "__main__":
    print("Checked Design Kit", check())
