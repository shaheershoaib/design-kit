# Design Kit

Ask Codex or Claude Code to **make this look better**. Design Kit uses your project's visual language, preserves working interactions and checks the result in a browser. It works without a separate development pipeline.

| Request | Workflow |
| --- | --- |
| "Make this look better" | [Impeccable](https://github.com/pbakaus/impeccable) leads the first pass. The agent reviews the rendered desktop and phone views, then uses [Caliper](https://github.com/shaheershoaib/caliper) to check fit, spacing, hierarchy and usability. Only demonstrated problems justify corrections. The agent replays the task after review. |
| "Fix the spacing on mobile" | Caliper can handle the targeted repair directly. The same browser checks apply. |
| "Critique this screen without editing" | The agent reports prioritized findings and leaves the files untouched. |

## Install

Use a current client with plugin support on macOS or Linux, Git, Python 3.9+ and a browser tool or trusted Playwright test that saves PNGs. Impeccable may download its checksum-pinned engine on first use. Bring your own running app and browser. If you already have these guides or an equivalent review hook installed, avoid activating a second copy.

**Codex**

```sh
codex plugin marketplace add https://github.com/shaheershoaib/design-kit.git
codex plugin add design-kit@shaheer-design
```

**Claude Code**

```sh
claude plugin marketplace add https://github.com/shaheershoaib/design-kit.git
claude plugin install design-kit@shaheer-design --scope user
```

Start a new session. Inspect and trust the plugin hooks in your client before relying on automatic review. Check `/hooks` in Codex. With a page open in a disposable project, try the first request above. After a web edit, look for a session-specific review command. To invoke the workflow explicitly, select the Design skill in Codex or use `/design-kit:design` in Claude Code.

For a fixed version, download `design-kit.zip` and `SHA256SUMS` from the same [release](https://github.com/shaheershoaib/design-kit/releases). Compare `shasum -a 256 design-kit.zip` with the listed digest. Extract with `unzip` into a permanent directory. From inside the extracted `design-kit` folder, substitute `"$PWD"` for the Git URL above.

**Workflow only** · Extract `design-skill.zip` and place its `design` folder under `~/.agents/skills/` for Codex or `~/.claude/skills/` for Claude Code. This option adds no hooks. Install the two guides separately for the complete sequence. Both guides remain independently usable.

The bundled Impeccable launcher can offer a separate hook installation using the kit's version number. Ignore that offer, including when invoking Impeccable directly. Design Kit already provides its own review hooks.

## What the review checks

Read [the review procedure](plugins/design-kit/skills/design/references/review.md). The hooks suggest a route, detect common web writes and check local evidence before completion. A review needs fresh desktop and phone PNGs, a task and numeric observations. Confirmation requires a separate replay, even when the first result needed no correction. If rendering is blocked, the agent should report that limitation.

Hooks cannot judge the design, prove what the model read or detect every indirect write. For a missed edit, use the session's review command with `changed --file PATH`. Local temporary state includes file paths, observations, hashes and session scope. Keep screenshots through the end of the session and omit sensitive details. Keep team-specific themes, brand requirements and demo data in your project.

## Updates

[GitHub Actions](https://github.com/shaheershoaib/design-kit/actions/workflows/update.yml) checks daily at 08:37 UTC and supports manual runs. It selects stable Impeccable `skill-vX.Y.Z` and Caliper `vX.Y.Z` tags, pins exact commits and hashes in [upstreams.json](upstreams.json), and tests the combined plugin. An update advances the plugin patch version once. Publication requires a second checkout to reproduce the tested Git tree and ZIP checksums. Moved pins, changed file lists, changed upstream licenses or notices, unexpected executable bits and failed tests stop the update for review. These compatibility checks do not rate visual quality or audit every change to upstream instructions and code.

Publishing updates the marketplace. To refresh an installed Git-based copy, run the pair for your client, restart and review any changed hooks.

```sh
# Codex
codex plugin marketplace upgrade shaheer-design
codex plugin add design-kit@shaheer-design

# Claude Code
claude plugin marketplace update shaheer-design
claude plugin update design-kit@shaheer-design
```

For removal, uninstall `design-kit` in the client and remove the `shaheer-design` marketplace if unused. For a standalone install, remove only the `design` folder you added.

## Maintainers

Run these checks in a clean Git checkout with Python 3.9+, Node.js and a POSIX shell. The release builder reads tracked files and their executable bits. The install check needs both CLIs and creates temporary profiles.

```sh
python3 -B scripts/update.py --verify-pins
python3 -B scripts/check.py
python3 -B -m unittest discover -s tests -v
python3 -B scripts/release.py
python3 -B tests/verify_install.py
```

To pause publication, set the Actions repository variable `DESIGN_KIT_PAUSED` to `true` and cancel any in-flight update. Check the failed step and compare the upstream diff with the last working tag. Restore a known good snapshot through a reviewed commit with a higher plugin version, keeping updates paused while the upstream problem remains. Users can install a prior ZIP immediately. Resume with a manual run on `main` and check the release assets. Never move a published tag.

## License

Design Kit and Caliper are by Shaheer Shoaib. Design Kit is distributed under [Apache 2.0](LICENSE). Impeccable is by Paul Bakaus and contributors. The bundle retains upstream licenses and [notices](NOTICE), including [third-party license texts](plugins/design-kit/third-party).
