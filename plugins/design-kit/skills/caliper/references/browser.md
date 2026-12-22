# Browser evidence

Use the project's existing browser tests when possible. These optional CommonJS helpers work from a trusted Node test with Playwright and its Chromium browser. Pass axe-core if installed. No other design package, account or global hooks are required. Keep the browser sandbox enabled. If tools are missing, use an authorized isolated tool directory or report the missing check. Do not add packages to the target project automatically.

## Capture

Use fictional data and a safe local page. Run the following within an async test. Set `skill` to the extracted Caliper directory and `dir` to a fresh path inside a private folder outside the checkout. Modify the selectors, action and expected value for the actual task. The visit callback should wait for stable data and the expected starting view. Use a non-mutating action for review only.

```js
const path = require('node:path')
const assert = require('node:assert/strict')
const views = require(path.join(skill, 'scripts/views.cjs'))
const browser = await require('playwright').chromium.launch({chromiumSandbox: true})
try {
  await views({
    browser, dir, task: 'pick-item-42-fixture-v1',
    action: '#choose-42', items: '[data-item]',
    // axe: require('axe-core'),
    async visit(page) {
      await page.goto('http://127.0.0.1:3000/demo')
      await page.locator('#choose-42').waitFor()
    },
    async exercise(page) {
      await page.locator('#choose-42').press('Enter')
      await page.getByText('Selected 42', {exact: true}).waitFor()
      const value = await page.locator('#status').innerText()
      assert.equal(value, 'Selected 42')
      return value
    }
  })
} finally {
  await browser.close()
}
```

The example assumes a trusted application. The helper creates a fresh browser context for each size. It does not intercept network requests. During capture the helper pauses CSS animations and disables transitions via a style tag. Wait for stable content before each capture. Check motion separately and use existing project tests where a page blocks injected styles. Use a test fixture or restrict routes explicitly before navigation. The exercise runs once at each size. Keep returned evidence small, non-sensitive and JSON serializable. The helper writes local screenshots and observations. Do not share them without checking for private content.

Inspect the opening, enlarged opening and post-action screenshots at 1280 by 720, 390 by 844 and 320 by 700. Also inspect overlays and changed states with enlarged text when relevant. On a disposable page, use `await page.evaluate(views.doubleText)` to double computed font sizes of visible text and controls before inspecting a specific state. This approximates text resizing. Check browser zoom separately.

## Replay

Change only the candidate. Repeat with the same task identifier, data, selectors, starting state, zoom and actions in another fresh directory. Compare the returned arrays or saved JSON.

```js
const compare = require(path.join(skill, 'scripts/compare.cjs'))
const read = folder => JSON.parse(require('node:fs').readFileSync(
  path.join(folder, 'observations.json'), 'utf8'))
const {changes, warnings} = compare(read(beforeDir), read(afterDir))
```

Compare rejects mismatched tasks, selectors, devices, viewports and scroll offsets. Use a distinct task identifier for each fixture and scenario. Verify the actual resulting value yourself. Review regressions in context. An extra row can cost readability, and intended scrolling can put an action outside the first view.

For a single state run `await page.evaluate(require(path.join(skill, 'scripts/measure.cjs')), {action, items})`. The result includes viewport, page overflow, optional action and item geometry, overlap and clipping counts, and bounded sample coordinates. No text is exported by this probe. Inspect the screenshots around flagged coordinates. The text scan covers rendered text fragments near the viewport, capped at 10,000 text nodes and 2,500 fragments. A truncated scan is incomplete. The comparison omits those clipping and overlap changes. It skips action comparisons when the selector is missing or ambiguous. Intentional ellipses, hidden layers and animations can raise false alarms. Check controls, icons, generated content, frames, shadow DOM, offscreen regions and actual touch targets directly. A clean scan cannot certify visual quality or accessibility.

Copyright 2026 Shaheer Shoaib. Licensed under Apache-2.0.
