// Copyright 2026 Shaheer Shoaib
// SPDX-License-Identifier: Apache-2.0
// Run from a trusted Playwright test. Each pass gets a new private directory.
const fs = require('node:fs/promises')
const path = require('node:path')
const measure = require('./measure.cjs')

module.exports = async function views({browser, dir, visit, exercise, action, items, axe, task}) {
  await fs.mkdir(dir, {mode: 0o700})
  const results = []
  for (const [device, width, height] of [['desktop',1280,720], ['phone',390,844], ['narrow',320,700]]) {
    const page = await browser.newPage({viewport:{width,height}, deviceScaleFactor:1, hasTouch:width<500, reducedMotion:'reduce',
      serviceWorkers:'block', acceptDownloads:false})
    try {
      await visit(page, device)
      // Keep geometry and screenshots in the same state, including text resize.
      const freeze = () => page.addStyleTag({content:
        '*,*::before,*::after{transition:none!important;animation-play-state:paused!important}'})
      const style = await freeze()
      const capture = async suffix => {
        await page.evaluate(() => document.fonts.ready.then(() => true))
        const geometry = await page.evaluate(measure, {action,items})
        const file = path.join(dir, device + suffix + '.png')
        await page.screenshot({path:file, scale:'css'})
        const checks = {file, geometry}
        if (axe) {
          await page.addScriptTag({content:axe.source})
          checks.violations = await page.evaluate(async () =>
            (await window.axe.run()).violations.map(v => [v.id,v.impact,v.nodes.length]))
        }
        return checks
      }
      const initial = await capture('')
      // Use the same data and opening state. Restore the exact inline sizes
      // before exercising the real task, which must only run once per device.
      const restore = await page.evaluateHandle(doubleText)
      const large = await capture('-large')
      await page.evaluate(fn => fn(), restore)
      await restore.dispose()
      await style.evaluate(el=>{ void document.body.offsetHeight; el.remove() })
      const observed = await exercise(page, device)
      await freeze()
      const changed = await capture('-result')
      results.push({device,task,action,items,initial,large,observed,changed})
    } finally {
      await page.close()
    }
  }
  await fs.writeFile(path.join(dir,'observations.json'),JSON.stringify(results,null,2),{mode:0o600})
  return results
}

// A CSS text-resize stress test, distinct from browser zoom.
function doubleText() {
  const sizes=[]
  for (const el of document.body.querySelectorAll('*')) {
    if (el.closest('svg,script,style') || !el.getClientRects().length) continue
    if (!el.matches('input,textarea,select,button') &&
        !Array.from(el.childNodes).some(n=>n.nodeType===3 && n.data.trim())) continue
    const s=el.style
    sizes.push([el,parseFloat(getComputedStyle(el).fontSize),
      s.getPropertyValue('font-size'),s.getPropertyPriority('font-size')])
  }
  for (const [el,size] of sizes) el.style.setProperty('font-size',size*2+'px','important')
  return () => {
    for (const [el,,value,priority] of sizes) el.style.setProperty('font-size',value,priority)
  }
}
module.exports.doubleText = doubleText
