#!/usr/bin/env python3
"""Record browser observations for one local session. This CLI never runs the project."""
import argparse
import contextlib
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import struct
import tempfile
import time
import zlib


def state_file(session, cwd):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}", session):
        raise ValueError("Missing or invalid session identifier")
    root = Path("/tmp") / ("design-kit-" + str(os.getuid()))
    root.mkdir(mode=0o700, exist_ok=True)
    meta = root.lstat()
    if not stat.S_ISDIR(meta.st_mode) or meta.st_uid != os.getuid() or meta.st_mode & 0o077:
        raise ValueError("Unsafe review directory")
    key = hashlib.sha256((session + "\0" + str(cwd.resolve())).encode()).hexdigest()
    return root / (key + ".json")


def read(path):
    return json.loads(path.read_text()) if path.exists() else {}


@contextlib.contextmanager
def update(path):
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = read(path)
        yield state
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
            json.dump(state, f)
        os.replace(f.name, path)


def changed(state, files):
    previous = state.get("review")
    if state.get("phase") in ("confirmed", "blocked") or (previous and previous["clean"]):
        state.pop("review", None)
        state.pop("confirm", None)
        state.pop("reason", None)
        state.pop("sources", None)
    state.update(phase="correcting" if state.get("review") else "due", since=time.time_ns(),
                 files=sorted(set(state.get("files", [])) | set(files)), subject="ui")


def revision(files):
    result = {}
    for name in files:
        p = Path(name)
        if not p.exists():
            result[name] = None
            continue
        meta = p.stat()
        if p.is_symlink() or not stat.S_ISREG(meta.st_mode):
            raise ValueError("Use the regular source file for browser checks")
        if meta.st_size <= 8 * 1024 * 1024:
            result[name] = hashlib.sha256(p.read_bytes()).hexdigest()
        else:
            result[name] = [meta.st_size, meta.st_mtime_ns]
    return result


def screenshot(name, device, since):
    path = Path(name).resolve(strict=True)
    meta = path.stat()
    if not stat.S_ISREG(meta.st_mode) or meta.st_size > 32 * 1024 * 1024 or meta.st_mtime_ns < since:
        raise ValueError("Use fresh PNG screenshots after the latest edit or review")
    data = path.read_bytes()
    if (not data.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR") or len(data) < 512
            or b"IDAT" not in data or not data.endswith(b"IEND\xaeB\x60\x82")
            or zlib.crc32(data[12:29]) != struct.unpack(">I", data[29:33])[0]):
        raise ValueError("Use a rendered PNG screenshot")
    width, height = struct.unpack(">II", data[16:24])
    if height < 300 or not (900 <= width <= 4096 if device == "desktop" else 300 <= width <= 480):
        raise ValueError("Use CSS scale with desktop width 900–4096 and phone width 300–480")
    return dict(path=str(path), width=width, height=height, sha256=hashlib.sha256(data).hexdigest())


def intact(pair):
    return all(screenshot(pair[k]["path"], k, 0) == pair[k] for k in ("desktop", "phone"))


def phase(state):
    status = state.get("phase", "idle")
    if status in ("confirmed", "blocked"):
        try:
            if state["sources"] != revision(state["files"]):
                return "stale"
            if status == "confirmed" and not (intact(state["review"]) and intact(state["confirm"])):
                return "stale"
        except (ValueError, OSError):
            return "stale"
    return status


def text(value):
    value = value.strip()
    if len(value) < 4 or not any(c.isalpha() for c in value):
        raise argparse.ArgumentTypeError("Give a concrete observation or explanation")
    return value


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", required=True)
    verbs = parser.add_subparsers(dest="verb", required=True)
    verbs.add_parser("status")
    verbs.add_parser("changed").add_argument("--file", required=True)
    verbs.add_parser("blocked").add_argument("--reason", type=text, required=True)
    for verb in ("review", "confirm"):
        p = verbs.add_parser(verb)
        for field in ("desktop", "phone", "result", "measure"):
            p.add_argument("--" + field, required=True, type=text if field == "result" else str)
        if verb == "review":
            p.add_argument("--task", type=text, required=True)
            group = p.add_mutually_exclusive_group(required=True)
            group.add_argument("--clean", action="store_true")
            group.add_argument("--finding", type=text)
            p.add_argument("--metric")
            p.add_argument("--baseline", type=float)
            p.add_argument("--target", type=float)
        else:
            p.add_argument("--correction", type=text, required=True)
            p.add_argument("--achieved", type=float)
    return parser.parse_args()


def record(a, state):
    if a.verb == "changed":
        changed(state, [str(Path(a.file).resolve())])
        return "Browser review due. Capture fresh desktop and phone PNGs."
    if state.get("phase") not in ("due", "reviewed", "correcting"):
        raise ValueError("No pending change here. Check status or record an unseen edit with changed --file")
    sources = revision(state["files"])
    if a.verb == "blocked":
        state.update(phase="blocked", reason=a.reason, sources=sources)
        return "Browser review UNVERIFIED. Report the blocker and outstanding checks."
    if not re.search(r"\d", a.measure):
        raise ValueError("Include numeric observations in --measure")
    pair = dict(result=a.result, measure=a.measure)
    for device in ("desktop", "phone"):
        pair[device] = screenshot(getattr(a, device), device, state["since"])
    if a.verb == "review":
        if state.get("review"):
            raise ValueError("Initial review already recorded. Correct and replay or report a blocker.")
        if a.metric is not None or a.baseline is not None or a.target is not None:
            if (a.clean or not (a.metric or "").strip() or a.baseline == a.target or
                    not all(n is not None and math.isfinite(n) for n in (a.baseline, a.target))):
                raise ValueError("A measured finding requires a metric, baseline and distinct target")
            pair.update(metric=a.metric, baseline=a.baseline, target=a.target)
        pair.update(task=a.task, clean=a.clean, finding=a.finding, sources=sources)
        state.update(phase="reviewed", review=pair, since=time.time_ns())
        return "Review recorded. Correct findings, then replay at both widths with fresh screenshots."
    review = state.get("review")
    if not review or (not review["clean"] and state.get("phase") != "correcting"):
        raise ValueError("Record an initial review and any required edit before confirming")
    if (review["sources"] == sources) != review["clean"]:
        raise ValueError("A clean replay needs unchanged sources. A correction needs a changed revision.")
    if not intact(review):
        raise ValueError("The original screenshots changed")
    for key in ("desktop", "phone"):
        if pair[key]["path"] == review[key]["path"] or pair[key]["width"] != review[key]["width"]:
            raise ValueError("Use new screenshot paths and replay at the original widths")
    if not review["clean"] and all(pair[k]["sha256"] == review[k]["sha256"] for k in ("desktop", "phone")):
        raise ValueError("Show the corrected state in at least one new screenshot")
    if "metric" in review:
        target = review["target"]
        if (a.achieved is None or not math.isfinite(a.achieved)
                or (a.achieved < target if target > review["baseline"] else a.achieved > target)):
            raise ValueError("Remeasure the same metric and meet the target with --achieved")
        pair["achieved"] = a.achieved
    pair["correction"] = a.correction
    state.update(phase="confirmed", confirm=pair, sources=sources)
    return ("Replay recorded. For a demo or prototype, end with one action to try "
            "and the visible result you observed.")


def main():
    a = arguments()
    path = state_file(a.session, Path.cwd())
    if a.verb == "status":
        state = read(path)
        state["phase"] = phase(state)
        print(json.dumps(state, indent=2))
    else:
        with update(path) as state:
            message = record(a, state)
        print(message)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        raise SystemExit(str(error))
