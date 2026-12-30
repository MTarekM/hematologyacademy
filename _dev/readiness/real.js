// Real-path test of Fast track on the open rows, using the live chunk's own key, copy and filter functions.
// usage: node real.js <repo>
const fs=require('fs'),path=require('path'),vm=require('vm');const R=process.argv[2];
const ls={};const ctx={console,Math,JSON,Date,Set,Map,Object,Array,String,Number,RegExp,Promise,setTimeout:(f)=>{return 0},clearTimeout:()=>0,setInterval:()=>0,
 localStorage:{getItem:k=>k in ls?ls[k]:null,setItem:(k,v)=>{ls[k]=String(v)}},location:{hash:''},document:{readyState:'complete',body:null,hidden:false,querySelector:()=>null,addEventListener(){}},addEventListener(){},requestIdleCallback:()=>0,fetch:()=>new Promise(()=>{})};
ctx.window=ctx;vm.createContext(ctx);const run=f=>vm.runInContext(fs.readFileSync(path.join(R,f),'utf8'),ctx,{filename:f});
const idx=fs.readFileSync(path.join(R,'index.html'),'utf8');JSON.parse('['+/var files = \[([^\]]*)\]/.exec(idx)[1]+']').forEach(f=>run(f.slice(2)));
const ent=JSON.parse(fs.readFileSync(path.join(R,'version.json'),'utf8')).entry;const chn=/app-[0-9a-f]{16}\.js/.exec(fs.readFileSync(path.join(R,ent),'utf8'))[0];
const ch=fs.readFileSync(path.join(R,'assets',chn),'utf8');
function fn(name){const i=ch.indexOf('function '+name+'(');let d=0,k=ch.indexOf('{',i);for(;k<ch.length;k++){if(ch[k]==='{')d++;else if(ch[k]==='}'){d--;if(!d)break}}return ch.slice(i,k+1);}
vm.runInContext('var wo={};'+fn('At')+';'+fn('Se')+';'+fn('na')+';var Qa=a=>a.origin==="supplied";var Di='+/Di=(\(a,i,q\)=>[^,]*?:a==="both"\|\|a==="supplied"===i)/.exec(ch)[1]+';window.__haKey=Se;',ctx);
// the hub deck, built as exam-sim builds it (no ak on the copies)
const rows=fs.readdirSync(path.join(R,'_dev/bank-add/rows')).flatMap(f=>JSON.parse(fs.readFileSync(path.join(R,'_dev/bank-add/rows',f),'utf8')));
const mr=rows.filter(r=>r.member==='mrcp');
function deckItem(x,sec){const o=Array.isArray(x.options)?x.options:[];return {q:{n:String(x.id||''),topic:x.topic||'',stem:x.stem||'',ask:x.ask||'',options:o,answer:Number(x.answer),origin:x.origin||'original'},sec};}
ctx.__deckCache=[...mr.filter(r=>+r.part===1).map(r=>deckItem(r,'mrcp1')),...mr.filter(r=>+r.part===2).map(r=>deckItem(r,'mrcp2')),...ctx.__S2DATA.map(r=>deckItem(r,'usmle2'))];
ctx.__getConf=k=>Promise.resolve(k==='mrcp-items'?mr:k==='ug-items'?ctx.__S2DATA.map(r=>Object.assign({},r,{step:'2CK'})):[]);
const rd=process.env.RD||/readiness-[0-9a-f]{16}\.js/.exec(idx)[0];
const terms=JSON.parse(fs.readFileSync(path.join(R,/readiness-terms-[0-9a-f]{16}\.json/.exec(fs.readFileSync(path.join(R,rd),'utf8'))[0]),'utf8'));
ctx.fetch=()=>Promise.resolve({ok:true,json:()=>Promise.resolve(terms)});run(rd);
ctx.__haOrigin={get:()=>'fast',set(){},ping(){}};
setTimeout(()=>{ctx.__haFastHas({stem:'x',ask:'y'});setTimeout(()=>{
 const raw={usmle1:ctx.__UGDATA,usmle2:ctx.__S2DATA,mrcp1:mr.filter(r=>+r.part===1),mrcp2:mr.filter(r=>+r.part===2)};
 const out={};
 for(const ex of ['usmle1','usmle2','mrcp1','mrcp2']){
  const shown=raw[ex].map(r=>ctx.na(r)).filter(y=>y&&ctx.Di('fast',ctx.Qa(y),y));
  const fast=ctx.__haFastTrack(ex).length;const ar={};shown.forEach(y=>{const t=ctx.__haExamTag(ex,y);ar[t.area]=(ar[t.area]||0)+1});
  out[ex]={rows:raw[ex].length,fastSet:fast,shownInModule:shown.length,areas:ar};
 }
 // progress: answer 150 shown Step 1 and 60 shown MRCP 1 questions, keyed as the app keys them
 const recs={};
 raw.usmle1.map(r=>ctx.na(r)).filter(y=>y&&ctx.Di('fast',ctx.Qa(y),y)).slice(0,150).forEach((y,i)=>recs[ctx.Se(y)]={c:1,ok:true,s:'ug',t:i});
 raw.mrcp1.map(r=>ctx.na(r)).filter(y=>y&&ctx.Di('fast',ctx.Qa(y),y)).slice(0,60).forEach((y,i)=>recs[ctx.Se(y)]={c:1,ok:true,s:'mrcp1',t:200+i});
 ls['tabank.profiles.v1']=JSON.stringify({cur:'me',profiles:{me:{recs,tests:[]}}});
 out.progress={usmle1_fastDone:ctx.__haReadiness.state('usmle1').fastDone,mrcp1_fastDone:ctx.__haReadiness.state('mrcp1').fastDone};
 console.log(JSON.stringify(out));
},50)},50);
