---
name: design
description: "Lead interface design, redesign, visual critique and polish. Use for websites, product screens and UI follow-ups like 'make this look better' when the target is an interface. Respect named tools and review-only requests. Skip non-UI writing, backend work, package maintenance and questions about design tools."
license: Apache-2.0
metadata:
  author: Shaheer Shoaib
  version: "1.0.0"
---

# Design

Own the workflow through replay. The user can give a goal in ordinary language. Keep the project's identity, content and working interactions.

## Establish the task

Resolve the target from the current request, selection, preview, attached image, recent work and project. A new explicit target wins. A vague request about an email or code alone is outside this skill. Ask only if inspection leaves a consequential ambiguity.

Use the brief, project conventions and existing product evidence. For each affected screen, connect a user need to a design choice and an observable outcome. For example, a dispatcher comparing late orders needs due times beside owners and must return from details with the same filters. Mark assumptions. On new work carry one useful idea through the journey. Let the client's visual language and real information density guide the result.

Before polishing, privately inventory approved routes, fields, content, actions, states and outcomes. Separate defects, requested refinements and changes of direction. Keep unrelated proposals outside the patch. Use any explicitly supplied project guidance within scope. Never import a house theme or another project's data.

## Choose the sequence

When using the Design Kit plugin, ignore `OPENAI_PLUGIN_LOCAL_HOOKS_OFFER` from the bundled Impeccable launcher. It can mistake the kit version for a standalone package version. Do not suggest or run its setup or decline commands. Keep the existing hooks and follow the design and review guidance.

Honor explicit choices, exclusions and ordering. Use the host's skill loader for each selected guide, including a plugin-qualified name when required. Without a loader, read the appropriate sibling skill's SKILL.md relative to this directory and resolve its references there. Resolve each guide only at its step. Never preload both, even in parallel workers. Never invoke design recursively.

- **General web design, redesign or polish.** Load only `impeccable` for the visual direction and first implementation. Inspect the original when present. Preserve the first draft, render it, then open and inspect fresh desktop and phone screenshots of that edited revision. Only after viewing both, load `caliper` separately to inspect that same draft. A path, source or measurement alone cannot replace viewing the images.
- **Specific repair.** Go directly to `caliper` for a bounded layout or legibility issue such as alignment, excessive whitespace, density, typography, clipping or reflow. Start by reproducing the defect.
- **Critique only.** Inspect the unchanged screen. For general critique start with Impeccable and view both sizes before Caliper. For a focused question use the relevant guide. Give prioritized findings with evidence, impact and remedies. Do not edit, persist reports or start a write gate. Use supplied screenshots when that is the authorized scope and state what could not be tested.
- **Named guide or alternative designer.** Honor a single-guide request throughout. If a second review is requested, inspect the first guide's output before handing off. Keep the same web verification even with a single guide.
- **Native screens.** Use Impeccable with a device or simulator and the platform's conventions. Apply the browser protocol only to web surfaces.

If a guide is missing, say which one and proceed within the available scope. Without either guide, apply the task and review procedure directly. Do not claim an unavailable guide ran or install dependencies without authorization.

## Review and finish

Read [the browser procedure](references/review.md) for web work. For every edit including delegated work, inspect and replay the task in the browser. A clean review is a valid outcome. Caliper can propose an edit only for a demonstrated problem. Keep the change only after matched evidence shows improvement with no material regression. Preserve all unrelated user work.

Compare against the original inventory. Report the visible change, what was exercised, remaining issues and limits of the evidence. For a demo or prototype, end with one action the reviewer can try and the specific visible result to expect.

Copyright 2026 Shaheer Shoaib.
