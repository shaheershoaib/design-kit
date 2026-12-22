#!/usr/bin/env python3
"""Local lifecycle hints and review check for Design Kit. Never execute event text."""
import json
import os
from pathlib import Path
import re
import shlex
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review


WEB = re.compile(r"\b(?:web(?:site|page)?|app|ui|ux|frontend|front-end|page|screen|"
                 r"layout|css|dashboard|interface|landing|mobile|site|component|button|form|"
                 r"navigation|checkout|prototype|mockup|table|sidebar|modal|toolbar|typography|"
                 r"drawer|footer|header|dialog|stylesheet|styles\.css)\b")
OTHER = re.compile(r"\b(?:email|memo|message|essay|resume|copywriting|spreadsheet|slide deck|presentation|"
                   r"api|database|backend|back-end|migration|unit tests?|endpoint|sql)\b")
POLISH = re.compile(r"\b(?:make (?:this|it|that) (?:look|feel) (?:better|nicer|cleaner|"
                    r"more \w+)|improve the design|make (?:it|this) prettier|"
                    r"(?:clean (?:this|it|that) up|polish (?:this|it|that)))\b")
ACTION = re.compile(r"\b(?:make|build|create|implement|improve|update|change|polish|"
                    r"redesign|design|style|review|critique|audit|check|fix|repair|align|"
                    r"refine|tighten|adjust|reduce|remove|add|refresh|clean|restyle|rework)\b")
SPACE = re.compile(r"\b(?:(?:horizontal|vertical) space|(?:excess(?:ive)?|extra|unused|wasted|blank|empty) "
                   r"space (?:above|below|under|beneath|between|around|beside))\b")
LAYOUT = re.compile(r"\b(?:spacing|white ?space|gaps?|padding|typography|alignment|cut[ -]off|"
                    r"align|clipping|clipped|overflow|overlaps?|legibility|font sizes?|"
                    r"contrast|density|reflow|tap targets?|line heights?|accessibility)\b")
OTHER_DESIGN = re.compile(r"(?<![\w-])(?!design-kit:)[\w-]+:design\b")
SKIP_DESIGN = re.compile(r"\b(?:without|avoid|skip|no|do not|don['’]t|never) "
                         r"(?:(?:use|using|load|loading|invoke|invoking) )?(?:the )?"
                         r"[$/]?(?:design-kit:)?design(?:[ -]kit| skill)?\b")
MARKUP = re.compile(r"<(?:[A-Z]\w*|div|button|main|form|input|html|h[1-6]|span|p|label|section|"
                    r"header|footer|article|nav|aside|table|tr|th|td|ul|ol|li|a|img|svg)(?=[\s/>])"
                    r"|innerHTML\s*=|createElement\(")


def route(prompt, path):
    text = " ".join(prompt.lower().split())
    if OTHER_DESIGN.search(text) or SKIP_DESIGN.search(text) or re.search(r"\bback[ -]?end[ -]only\b", text):
        return
    subject = "ui" if WEB.search(text) else "other" if OTHER.search(text) else None
    if subject:
        with review.update(path) as state:
            state["subject"] = subject
    else:
        subject = review.read(path).get("subject")
    if re.search(r"\b(?:benchmark|install|pipeline|explain|what is|how does|which skill|compare skills)\b", text[:70]):
        return
    named = re.search(r"\b(?:impeccable|caliper|frame[ -]check)\b", text)
    if subject == "other" and not named:
        return
    if not (named or POLISH.search(text) or
            (ACTION.search(text) and (subject == "ui" or LAYOUT.search(text)))):
        return
    read_only = (re.search(r"\b(?:without (?:editing|edits|changes)|read.only|no edits?|do not edit|don't edit)\b", text)
                 or (re.search(r"\b(?:critique|review|audit)\b", text)
                     and not re.search(r"\b(?:fix|edit|implement|repair|apply)\b", text)))
    setup = "Use the existing review hooks and ignore OPENAI_PLUGIN_LOCAL_HOOKS_OFFER. "
    if named:
        return (setup + "Respect the explicit guide choice, exclusions, sequence and scope. "
                + ("Read-only critique. No edits." if read_only else "Only make authorized changes."))
    intro = (setup + "If this is interface work, use Design Kit's design skill (design-kit:design). "
             "Resolve the active screen from context, skip non-UI work and honor explicit instructions. ")
    if read_only:
        return intro + "Read-only critique. Inspect the unchanged render and report findings without edits."
    intro += "Only change an interface when the user authorizes edits. "
    if re.search(r"\b(?:ios|android|react native|swiftui|native app)\b", text):
        return intro + "Use Impeccable with device evidence for native work."
    if (LAYOUT.search(text) or (subject == "ui" and SPACE.search(text))) and (re.search(r"\b(?:only|just|solely)\b", text) or
                               not re.search(r"\b(?:build|create|redesign|design (?:a|an|the|this|our|my)|look better|feel better|new)\b", text)):
        return intro + "Use Caliper directly for a targeted layout repair. Measure, correct and replay."
    return (intro + "Use Impeccable alone for the first draft. Do not load Caliper until you have "
            "viewed the edited desktop and phone captures. Then inspect with Caliper and retain "
            "only demonstrated improvements. Replay even when clean.")


def redirected_files(cmd):
    # Only obvious shell writes. Preserve quotes so examples and strings stay inert.
    if "<<" in cmd:
        cmd = cmd.partition("\n")[0]
    lexer = shlex.shlex(cmd, posix=False, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return
    for i, token in enumerate(tokens):
        tee = token == "tee" and (i == 0 or tokens[i-1] in ("|", ";", "&&", "||"))
        if not tee and token not in (">", ">>", "&>", "&>>"):
            continue
        j = i + 1
        if tee and tokens[j:j+1] == ["-a"]:
            j += 1
        if j < len(tokens):
            yield tokens[j].strip("\"'")


def writes(event):
    name = str(event.get("tool_name", "")).split(".")[-1]
    data = event.get("tool_input") or event.get("arguments") or {}
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except ValueError:
            data = {"input": data}
    if not isinstance(data, dict):
        return
    response = event.get("tool_response") or {}
    if isinstance(response, dict) and (response.get("success") is False or response.get("is_error")):
        return
    if name in ("Write", "Edit", "MultiEdit"):
        yield data.get("file_path"), str(data.get("content") or data.get("new_string") or data.get("edits", ""))
    elif name == "apply_patch":
        patch = data.get("patch") or data.get("input") or data.get("command") or ""
        for m in re.finditer(r"^\*\*\* (?:(?:Update|Add|Delete) File|Move to): (.+)$", patch, re.M):
            yield m[1].strip(), patch
    elif name in ("Bash", "shell", "exec_command", "shell_command"):
        cmd = data.get("command") or data.get("cmd") or data.get("input") or ""
        if isinstance(cmd, list):
            cmd = shlex.join(cmd)
        for target in redirected_files(cmd):
            yield str(Path(data.get("workdir") or ".") / target), cmd


def targets(event, cwd):
    for name, content in writes(event):
        if not name:
            continue
        file = Path(name)
        if file.is_relative_to(cwd):
            file = file.relative_to(cwd)
        if set(file.parts) & {".git", "node_modules", "dist", "build", "tests", "__tests__",
                              "fixtures", "coverage", "ios", "android", "vendor", ".next"}:
            continue
        if re.search(r"\.(?:test|spec|min|generated|d)\.", file.name) or "react-native" in content:
            continue
        if file.suffix.lower() in {".htm", ".html", ".css", ".scss", ".sass", ".less", ".tsx", ".jsx",
                                    ".vue", ".svelte", ".astro", ".hbs", ".ejs", ".twig"} or (
                file.suffix.lower() in {".js", ".ts", ".mjs", ".mdx", ".php", ".erb", ".py"}
                and MARKUP.search(content)):
            path = cwd / file
            if not path.is_symlink() and (path.is_file() or not path.exists()):
                yield str(path.resolve())


def main(event):
    kind = event.get("hook_event_name") or event.get("event")
    cwd = Path(event.get("cwd") or os.getcwd()).resolve()
    sid = event.get("session_id") or event.get("thread_id")
    path = review.state_file(sid or "", cwd)
    command = shlex.join(["python3", "-B", str(Path(review.__file__).resolve()), "--session", sid])
    hint = (f"In the session working directory run {command} status. Use that prefix with review "
            "and confirm for fresh desktop and phone captures, or blocked --reason for a genuine "
            "barrier and disclose unverified work.")
    if kind == "UserPromptSubmit":
        message = route(event.get("prompt", ""), path)
    elif kind == "PostToolUse":
        paths = list(targets(event, cwd))
        if not paths:
            return
        with review.update(path) as state:
            review.changed(state, paths)
        message = "Browser review due. " + hint
    elif kind == "Stop":
        pending = review.phase(review.read(path))
        if pending not in ("idle", "confirmed", "blocked"):
            print(json.dumps({"decision": "block", "reason": f"Browser review is {pending}. " + hint}))
        return
    else:
        return
    if message:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": kind, "additionalContext": message}}))


if __name__ == "__main__":
    try:
        main(json.load(sys.stdin))
    except (ValueError, TypeError, OSError, KeyError, AttributeError, RuntimeError):
        print("Design Kit could not check local evidence. Report the review as unverified.", file=sys.stderr)
        raise SystemExit(1)
