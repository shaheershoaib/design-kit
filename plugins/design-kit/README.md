# Design Kit

Ask for a better interface in ordinary language. Design works out what the screen needs to do, uses Impeccable for visual direction, then opens the edited desktop and phone captures before asking Caliper to inspect the result. A targeted layout repair can go straight to Caliper. A request for critique alone leaves files untouched.

## Pick one installation

Use the plugin to install all three guides and the local review checks together. Use the standalone skill when an existing pipeline already provides the guides or records browser evidence. Keep only one set of active review hooks.

### Plugin for Codex and Claude Code

Unzip design-kit.zip into a permanent folder on macOS or Linux. Keep hidden folders and executable permissions. From the extracted design-kit directory, use the commands for your client.

**Codex**

```sh
codex plugin marketplace add "$PWD"
codex plugin add design-kit@shaheer-design
```

**Claude Code**

```sh
claude plugin marketplace add "$PWD"
claude plugin install design-kit@shaheer-design --scope user
```

Start a new session. Inspect and trust the local hooks in the client before relying on automatic review. In a disposable project with a visible web page, say "make this look better". To choose the workflow explicitly select the design skill in Codex or use `/design-kit:design` in Claude Code. Verify a changed screen produces a review request with a session-specific command. Do not also install these plugin hooks into a pipeline already recording the same work.

### Standalone skill

Unzip design-skill.zip. Put its design folder under `~/.agents/skills/` for Codex or `~/.claude/skills/` for Claude Code. Install Impeccable and Caliper separately to use the complete sequence. The skill can follow the browser procedure directly with available tools and will disclose missing guides. It adds no hooks. Caliper and Impeccable can each be used independently.

## Requirements and limits

Use a local coding client with a working browser tool, or a trusted project Playwright test that can save fresh PNGs. The hooks need Python 3.9+ on a POSIX system and a shared local temporary directory. The plugin does not deploy browser binaries or run your app itself. Impeccable's upstream launcher may need network access on first use to obtain its checksum-pinned engine. For blocked rendering record the precise limitation and report the review as unverified.

The hooks suggest routing, detect common web writes, and check for evidence at completion. Explicit guide choices and project constraints take precedence. They cannot enforce what a model actually reads, judge screenshots, or detect every indirect write. For an undetected edit use the session's review command with `changed --file PATH`. The review and confirmation require separate desktop and phone PNGs, a task and numeric observations. See [the review procedure](skills/design/references/review.md) in the plugin. The command prints guidance at review and confirmation. State in the private per-user temporary folder includes file paths, observations, hashes and a session scope. Keep evidence local, omit sensitive details and keep screenshots until the session closes.

## Adapting the workflow

Keep a team's instructions in its own project brief or adapter. Supply identity, approved constraints, demo path and expected result there. Do not add a second automatic design lead or another copy of either guide. Test each pinned update against an approved example before rolling out.

To remove the plugin, use the client's plugin manager to uninstall design-kit and remove the shaheer-design marketplace if unused. For a standalone install, remove only the design folder you added.

Design Kit and Caliper are by Shaheer Shoaib. Impeccable is by Paul Bakaus and contributors. See LICENSE and NOTICE for attribution. The marketplace records the exact versions and source commits in upstreams.json.
