"""Install the release in disposable Codex and Claude Code homes and compare their caches."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile

REMOTE = "https://github.com/shaheershoaib/design-kit.git"
PLUGIN = "design-kit@shaheer-design"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unpack(dist, root):
    sums = "".join(f"{digest(dist / name)}  {name}\n"
                   for name in ("design-kit.zip", "design-skill.zip"))
    if (dist / "SHA256SUMS").read_text() != sums:
        raise ValueError("Release checksum mismatch")
    for name in ("design-kit", "design-skill"):
        with ZipFile(dist / (name + ".zip")) as archive:
            for item in archive.infolist():
                mode = item.external_attr >> 16
                target = root / item.filename
                if (mode not in (0o100644, 0o100755) or target.exists()
                        or not target.resolve().is_relative_to(root)):
                    raise ValueError(f"Invalid archive entry {item.filename}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(item))
                target.chmod(mode & 0o777)
    market = root / "design-kit"
    contents = {str(p.relative_to(market)): digest(p)
                for p in market.rglob("*") if p.is_file() and p != market / "checksums.json"}
    if contents != json.loads((market / "checksums.json").read_text()):
        raise ValueError("Marketplace contents do not match checksums.json")
    guide = market / "plugins/design-kit/skills/design"
    for path in guide.rglob("*"):
        if path.is_file() and digest(path) != digest(root / "design" / path.relative_to(guide)):
            raise ValueError(f"Standalone skill mismatch in {path.name}")
    return market


def install(client, home, market, remote):
    exe = os.environ.get(client.upper() + "_BIN", client)
    home.mkdir()
    (home / ".codex").mkdir()
    env = dict(PATH=os.environ["PATH"], HOME=str(home), TMPDIR=str(home),
               CODEX_HOME=str(home / ".codex"), CLAUDE_CONFIG_DIR=str(home / ".claude"),
               XDG_CONFIG_HOME=str(home / ".config"), XDG_CACHE_HOME=str(home / ".cache"),
               CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", GIT_TERMINAL_PROMPT="0",
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="credential.helper", GIT_CONFIG_VALUE_0="")

    def run(*args):
        subprocess.run([exe, "plugin", *args], check=True, cwd=home, env=env,
                       stdin=subprocess.DEVNULL, timeout=45)

    source = market / "plugins/design-kit"
    if client == "claude":
        run("validate", str(source))
    run("marketplace", "add", REMOTE if remote else str(market))
    if client == "claude":
        run("install", PLUGIN, "--scope", "user")
    else:
        run("add", PLUGIN)
    cache = home / ("." + client) / "plugins/cache"
    installed = [p.parents[2] for p in cache.glob("**/skills/design/SKILL.md")]
    if len(installed) != 1:
        raise ValueError(f"{client} expected one installed Design Kit, got {len(installed)}")
    base = installed[0]
    expected = [p.relative_to(source) for p in source.rglob("*") if p.is_file()]
    for key in expected:
        actual = base / key
        if not actual.resolve().is_relative_to(cache) or digest(actual) != digest(source / key):
            raise ValueError(f"{client} cache mismatch in {key}")
    if not os.access(base / "skills/impeccable/scripts/impeccable", os.X_OK):
        raise ValueError(f"{client} Impeccable launcher lost execute permission")
    print(f"{client} installed {PLUGIN} with {len(expected)} matching files and executable launcher")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=Path(__file__).resolve().parents[1] / "dist")
    parser.add_argument("--remote", action="store_true", help="Install the GitHub marketplace")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="design kit ") as temp:
        root = Path(temp).resolve()
        market = unpack(args.dist, root)
        for client in ("codex", "claude"):
            install(client, root / client, market, args.remote)
