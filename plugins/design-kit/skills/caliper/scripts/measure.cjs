// Copyright 2026 Shaheer Shoaib
// SPDX-License-Identifier: Apache-2.0
// Use with page.evaluate(measure, {action: '...', items: '...'}).
// Only geometry leaves the page. Choose selectors for the current task.
module.exports = function measure({action,items}={}) {
  const width=document.documentElement.clientWidth, height=innerHeight;
  function bounds(el) {
    if (!el) return null;
    const r=el.getBoundingClientRect();
    const inBounds=r.width>0 && r.height>0 && r.top>=0 && r.bottom<=height &&
      r.left>=0 && r.right<=width;
    const hit=(x,y)=>el.contains(document.elementFromPoint(x,y));
    const inset=Math.min(2,r.height/3),x=r.left+r.width/2;
    const inView=inBounds && getComputedStyle(el).visibility==='visible' &&
      el.checkVisibility({opacityProperty:true, checkOpacity:true}) && hit(x,r.top+inset) &&
      hit(x,r.bottom-inset) && hit(x,r.top+r.height/2);
    return {top:Math.round(r.top),bottom:Math.round(r.bottom),
      width:Math.round(r.width),height:Math.round(r.height),inView};
  }
  const result={viewport:[width,height],scroll:[scrollX,scrollY],
    overflowX:Math.max(0,document.documentElement.scrollWidth-width)};
  if(action){
    const matches=[...document.querySelectorAll(action)];
    result.action=bounds(matches.find(e=>e.getClientRects().length)||matches[0]);
    result.actionMatches=matches.length;
  }
  if(items){
    const rows=[...document.querySelectorAll(items)].map(bounds).filter(r=>r.height&&r.width);
    result.items={rendered:rows.length,fullyVisible:rows.filter(r=>r.inView).length,
      firstTop:rows[0]?.top??null,heights:[...new Set(rows.map(r=>r.height))].slice(0,10)};
  }

  // Text can collide inside a perfectly fitting row. Compare rendered lines,
  // not the wrapping boxes of headings, buttons or their parent containers.
  const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  const lines=[], samples=[], seen=new WeakMap(), range=document.createRange();
  let overlaps=0, clips=0, truncated=false;
  const sample=(type,r)=> {
    if (samples.length<12) samples.push({type,x:Math.round(r.left),y:Math.round(r.top)});
  };
  function limits(el) {
    if (!el) return {l:0,r:width,t:-Infinity,b:Infinity};
    if (seen.has(el)) return seen.get(el);
    const s=getComputedStyle(el), parent=limits(el.parentElement);
    let bounds=null;
    if (parent && s.display!=='none' && Number(s.opacity)>0 &&
        !el.matches('select,textarea,script,style,svg,title,noscript')) {
      bounds={...parent};
      const x=['hidden','clip'].includes(s.overflowX);
      const y=['hidden','clip'].includes(s.overflowY);
      if ((x||y) && s.display!=='inline') {
        const box=el.getBoundingClientRect();
        const l=box.left+el.clientLeft,t=box.top+el.clientTop;
        if (x) {bounds.l=Math.max(l,parent.l);bounds.r=Math.min(l+el.clientWidth,parent.r)}
        if (y) {bounds.t=Math.max(t,parent.t);bounds.b=Math.min(t+el.clientHeight,parent.b)}
        if (el.clientHeight<=1 && el.clientWidth<=1) bounds=null;
      }
    }
    seen.set(el,bounds);
    return bounds;
  }
  let visited=0, fragments=0;
  outer: while(walker.nextNode()){
    if (++visited>10000) {truncated=true;break}
    const node=walker.currentNode, el=node.parentElement;
    if (!node.data.trim() || !el || getComputedStyle(el).visibility!=='visible') continue;
    const b=limits(el);
    if (!b) continue;
    range.selectNodeContents(node);
    for (const r of range.getClientRects()){
      if (++fragments>2500) {truncated=true;break outer}
      if (r.width<1 || r.height<1 || r.bottom<=0 || r.top>=height) continue;
      if (r.left<b.l-2 || r.right>b.r+2 || r.top<b.t-2 || r.bottom>b.b+2) {
        clips++; sample('clip',r);
      }
      const line={left:Math.max(r.left,b.l),right:Math.min(r.right,b.r),
        top:Math.max(r.top,b.t),bottom:Math.min(r.bottom,b.b)};
      if (line.left<line.right && line.top<line.bottom) lines.push(line);
    }
  }
  lines.sort((a,b)=>a.top-b.top);
  for(let i=0;i<lines.length;i++) {
    const a=lines[i];
    for(let j=i+1;j<lines.length && lines[j].top<a.bottom;j++){
      const b=lines[j];
      const dx=Math.min(a.right,b.right)-Math.max(a.left,b.left);
      const dy=Math.min(a.bottom,b.bottom)-b.top;
      if (dx>2 && dy>Math.max(2,.2*Math.min(a.bottom-a.top,b.bottom-b.top))) {
        overlaps++; sample('overlap',{left:Math.max(a.left,b.left),top:b.top});
      }
    }
  }
  return {...result,overlaps,clips,samples,truncated};
};
