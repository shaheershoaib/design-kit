// Copyright 2026 Shaheer Shoaib
// SPDX-License-Identifier: Apache-2.0
// Compare two arrays returned by views(). Do not infer task success from geometry.
const { isDeepStrictEqual } = require('node:util')

module.exports = function compare(before, after) {
  const changes = [], warnings = []
  function requireMatch(ok, label) {
    if (!ok) throw new Error('Missing or mismatched evidence: '+label)
  }
  function metric(device, phase, key, a, b, higherBetter=false) {
    requireMatch(Number.isFinite(a) && Number.isFinite(b), key)
    if (a===b) return
    changes.push({device,phase,key,before:a,after:b,
      direction:(higherBetter ? b>a : b<a) ? 'improved' : 'regressed'})
  }
  requireMatch(Array.isArray(before) && Array.isArray(after) &&
    before.length===3 && after.length===3,'device count')
  for (const device of ['desktop','phone','narrow']) {
    const a=before.find(x=>x?.device===device), b=after.find(x=>x?.device===device)
    requireMatch(a && b && typeof a.task==='string' && a.task.trim() &&
      a.task===before[0].task && a.task===b.task && a.action===b.action && a.items===b.items,
      device+' task or selectors')
    if (a.observed===undefined || b.observed===undefined ||
        !isDeepStrictEqual(a.observed,b.observed)) warnings.push(device+' task outcome missing or changed')
    for (const phase of ['initial','large','changed']) {
      const x=a[phase]?.geometry, y=b[phase]?.geometry
      const label=device+' '+phase
      requireMatch(x && y && Array.isArray(x.viewport) && x.viewport.length===2 &&
        x.viewport.every(v=>Number.isFinite(v) && v>0) &&
        isDeepStrictEqual(x.viewport,y.viewport) && Array.isArray(x.scroll) &&
        x.scroll.length===2 && x.scroll.every(Number.isFinite) && isDeepStrictEqual(x.scroll,y.scroll),label)
      if (x.truncated || y.truncated) warnings.push(label+' text scan incomplete')
      else for (const key of ['clips','overlaps']) metric(device,phase,key,x[key],y[key])
      metric(device,phase,'overflowX',x.overflowX,y.overflowX)
      if (a.action) {
        if (x.actionMatches!==1 || y.actionMatches!==1 || !x.action || !y.action)
          warnings.push(label+' action missing or ambiguous')
        else metric(device,phase,'actionInView',Number(x.action.inView),Number(y.action.inView),true)
      }
      if (a.items) {
        if (x.items?.rendered!==y.items?.rendered) warnings.push(label+' item count changed')
        else metric(device,phase,'fullyVisible',x.items?.fullyVisible,y.items?.fullyVisible,true)
      }
      const first=a[phase].violations, last=b[phase].violations
      if (first && last) {
        const total=list=>list.reduce((sum,[,,n])=>sum+n,0)
        metric(device,phase,'axeNodes',total(first),total(last))
        if (last.length) warnings.push(label+' accessibility findings remain')
      } else if (first || last) warnings.push(label+' missing paired accessibility scan')
    }
  }
  return {changes,warnings}
}
