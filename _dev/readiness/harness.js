// usage: node harness.js <repo>
const fs=require('fs'),path=require('path'),vm=require('vm');const R=process.argv[2];
const ls={};const ctx={console,Math,JSON,Date,Set,Map,Object,Array,String,Number,RegExp,Promise,
 setTimeout:()=>0,clearTimeout:()=>0,setInterval:()=>0,
 localStorage:{getItem:k=>k in ls?ls[k]:null,setItem:(k,v)=>{ls[k]=String(v)}},
 location:{hash:''},document:{readyState:'complete',body:null,hidden:false,querySelector:()=>null,addEventListener(){}},
 addEventListener(){},requestIdleCallback:()=>0,fetch:()=>new Promise(()=>{})};
ctx.window=ctx;vm.createContext(ctx);
const run=f=>vm.runInContext(fs.readFileSync(path.join(R,f),'utf8'),ctx,{filename:f});
const idx=fs.readFileSync(path.join(R,'index.html'),'utf8');
const files=JSON.parse('['+/var files = \[([^\]]*)\]/.exec(idx)[1]+']');
files.forEach(f=>run(f.slice(2)));
console.log('subject fixes applied:',ctx.__haSubjectFix);
['s1-car-1265','s1-mt-4013','s1-mt-4014','s1-endo-3001'].forEach(id=>{const r=ctx.__UGDATA.find(x=>x.id===id);console.log(id,r.chapter,r.ch)});
// MRCP open rows as a deck
const add=JSON.parse(fs.readFileSync(path.join(R,'_dev/bank-add/rows/2026-12-26-b01.json'),'utf8'));
const rows=fs.readdirSync(path.join(R,'_dev/bank-add/rows')).flatMap(f=>JSON.parse(fs.readFileSync(path.join(R,'_dev/bank-add/rows',f),'utf8')));
ctx.__deckCache=rows.filter(r=>r.member==='mrcp').map(q=>({sec:'mrcp'+q.part,q}));
const rd=/readiness-[0-9a-f]{16}\.js/.exec(idx)[0];run(rd);
const tf=/readiness-terms-[0-9a-f]{16}\.json/.exec(fs.readFileSync(path.join(R,rd),'utf8'))[0];
const terms=JSON.parse(fs.readFileSync(path.join(R,tf),'utf8'));
// inject terms like the fetch would
vm.runInContext('void 0',ctx);
const T={};for(const x in terms){const o={};terms[x].forEach(w=>o[w]=1);T[x]=o;}
// re-run with fetch resolving
ctx.__haReadyLoaded=0;ctx.fetch=()=>Promise.resolve({ok:true,json:()=>Promise.resolve(terms)});run(rd);
setImmediate(()=>{setImmediate(()=>{
 for(const ex of ['usmle1','usmle2','mrcp1','mrcp2']){const ft=ctx.__haFastTrack(ex);const st=ctx.__haReadiness.state(ex);
  const areas={};const pool=ex==='usmle1'?ctx.__UGDATA:ex==='usmle2'?ctx.__S2DATA:ctx.__deckCache.filter(d=>d.sec===ex).map(d=>d.q);
  const set=new Set(ft);pool.forEach(q=>{const t=ctx.__haExamTag(ex,q);if(set.has(q.ak||q.id))areas[t.area]=(areas[t.area]||0)+1});
  console.log(ex,'pool',pool.length,'fast',ft.length,JSON.stringify(areas));}
 // a fake profile: 300 answered Step 1, 2 mocks
 const ug=ctx.__UGDATA.slice(0,300);const recs={};ug.forEach((q,i)=>recs[q.ak]={c:1,ok:i%3!==0,s:'ug',t:1000+i});
 ls['tabank.profiles.v1']=JSON.stringify({cur:'me',profiles:{me:{recs,tests:[{scope:'usmle1',right:150,total:200,t:1},{scope:'usmle1',right:148,total:200,t:2}]}}});
 const s=ctx.__haReadiness.state('usmle1');console.log('state',s.st,'done',s.o.done,'pct',s.pct,'fastDone',s.fastDone,'mocks',s.lastTwo,'hFast',Math.round(s.hFast),'hRec',Math.round(s.hRec));
 const c=ctx.__haSubjectCheck();console.log('mrcp subject check',c.checked,c.suspects.length,JSON.stringify(c.suspects.slice(0,5)));
});});
setTimeout(()=>{if(!process.env.DUMP)return;const out={};
 for(const ex of ['usmle1','usmle2','mrcp1','mrcp2']){const pool=ex==='usmle1'?ctx.__UGDATA:ex==='usmle2'?ctx.__S2DATA:ctx.__deckCache.filter(d=>d.sec===ex).map(d=>d.q);
  out[ex]={};pool.forEach(q=>{const t=ctx.__haExamTag(ex,q);out[ex][q.ak||q.id]=[t.area,t.yieldTier]})}
 fs.writeFileSync(process.env.DUMP,JSON.stringify(out));
 const c={};for(const ex in out){c[ex]={};Object.values(out[ex]).forEach(([a,y])=>{c[ex][y]=(c[ex][y]||0)+1})}console.log('tiers',JSON.stringify(c));},50);
setTimeout(()=>{const rows=ctx.__UGDATA.filter(r=>r.bp);const ok=rows.filter(r=>ctx.__haExamTag('usmle1',r).area===r.bp).length;console.log('bp rows',rows.length,'tagged by bp',ok);},80);
setTimeout(()=>{const ch=fs.readFileSync(path.join(R,'assets/'+/app-[0-9a-f]{16}\.js/.exec(fs.readFileSync(path.join(R,JSON.parse(fs.readFileSync(path.join(R,'version.json'),'utf8')).entry),'utf8'))[0]),'utf8');
 const src=/Di=\(a,i,q\)=>[^,]*?:a==="both"\|\|a==="supplied"===i/.exec(ch)[0];const Di=vm.runInContext('('+src.slice(3)+')',ctx);
 ctx.__haOrigin={get:()=>'fast',set(){},ping(){}};
 const fast=new Set(ctx.__haFastTrack('usmle1'));const inF=ctx.__UGDATA.filter(q=>fast.has(q.ak||q.id)),outF=ctx.__UGDATA.filter(q=>!fast.has(q.ak||q.id));
 const cnt=(arr,mode)=>arr.filter(q=>Di(mode,q.origin==='supplied',q)).length;
 console.log('fast filter usmle1: in-set shown',cnt(inF,'fast'),'of',inF.length,'| out-of-set shown',cnt(outF,'fast'),'of',outF.length,'| both shows',cnt(ctx.__UGDATA,'both'),'| no-q call',Di('fast',false));
 ls['ha.ready.exam']='usmle1';const m1=ctx.__deckCache.filter(d=>d.sec==='mrcp1').map(d=>d.q),f1=new Set(ctx.__haFastTrack('mrcp1'));
 console.log('picked usmle1, mrcp1 rows shown',cnt(m1,'fast'),'= mrcp1 fast in pool',m1.filter(q=>f1.has(ctx.__haKey?ctx.__haKey(q):(q.ak||q.id))).length);},120);
