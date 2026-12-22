---
name: caliper
description: Refine or critique a rendered interface. Use for "make it look better", spacing, type, hierarchy, responsive layout, accessibility, or a second pass after any design tool. Inspect, correct and replay real interactions. Respect review-only requests. Skip non-UI work.
license: Apache-2.0
metadata:
  author: Shaheer Shoaib
  version: "2.0.0"
---

# Caliper

Help someone make the right decision on a real screen. Preserve what gives this interface its identity. Make changes only when you can explain the benefit. Work independently of the tool, framework or person that created the design.

## Resolve the request

- **Review only.** Inspect without editing the project. Report prioritized findings, including a concrete remedy and a way to verify each. A critique never grants permission to implement.
- **Improve.** For "make it look better" use the current selection, preview, supplied image, recent task and changed view to find the target. A new explicit target wins. Ask one focused question only if inspection leaves competing targets or a material product choice. Diagnose, implement, test and correct in this request.
- **Second pass.** Treat the supplied design as the candidate. Capture it before changing it. Respect the original brief and avoid running another design workflow recursively. If it already works, show the evidence and leave it alone.
- **Starting from scratch when explicitly requested.** Infer the user, core task and constraints from the brief. Consider two genuinely different compositions. Build the stronger one, then use its first render as the candidate. Never require a separate design skill.

## Inspect first

Read [design judgment](references/design.md) and the project's actual components, tokens, content and neighboring views. Choose a representative task and state what a person must notice, compare and do. Identify one strength to preserve. Name the intended density, visual hierarchy and the most important failure to prevent. Keep this short. Do not require a design interview or create project configuration.

Use [the review procedure](references/review.md) for inspection, independent critique and replay. On the web inspect actual desktop, phone and narrow layouts. Measure the important element and its neighbors. Inspect text at double size, including inside rows, controls and overlays. A page can have zero horizontal overflow while hiding a price. Use the project's browser tools or [the optional helpers](references/browser.md). Use actual device or simulator evidence for native work. With only screenshots or source, explain what you can see and identify untested behavior.

## Correct with a reason

Rank by real harm. Fix blocked actions, wrong or unreadable values and lost state before cosmetic issues. Then improve the weakest visual relationship. For each change connect the evidence to its impact and the proposed repair. Distinguish a defect from a preference. Use a numeric before and target for measurable problems and a visible comparison for visual judgments.

Preserve working paths, content, brand and user edits. Keep changes local unless a shared component is the cause, then check its other uses. Work on related issues together. Do not hide data, reduce readable type or shrink controls to hit a count. A change of product scope, business logic or brand direction needs explicit authorization.

## Confirm the result

Inspect fresh renders and repeat the exact task after correcting. Compare under the same conditions. If a proposed change regresses an important behavior, revise or discard only that change. Stop when the stated goal holds. Avoid speculative rounds of polish. Record actual observed results, unresolved issues, test limitations and evidence locations. Never imply independent review, browser testing or improvement that did not happen.

Copyright 2026 Shaheer Shoaib. Licensed under Apache-2.0.
