const fs=require('fs'),path=require('path'),vm=require('vm');const R=process.argv[2];
const ls={};const ctx={console,Math,JSON,Date,Set,Map,Object,Array,String,Number,RegExp,Promise,setTimeout:()=>0,clearTimeout:()=>0,setInterval:()=>0,
 localStorage:{getItem:k=>k in ls?ls[k]:null,setItem:(k,v)=>{ls[k]=String(v)}},location:{hash:''},
 document:{readyState:'complete',body:null,hidden:false,querySelector:()=>null,getElementById:()=>null,addEventListener(){}},addEventListener(){},requestIdleCallback:()=>0,fetch:()=>new Promise(()=>{})};
ctx.window=ctx;vm.createContext(ctx);
const G=JSON.parse(fs.readFileSync(path.join(R,'_dev/readiness/heme-groups.json'),'utf8'));
const topics=['Acute myeloid leukaemia induction','Chronic lymphocytic leukaemia ibrutinib','Myeloma bortezomib','Haemophilia A factor VIII inhibitor','Warfarin reversal','Iron deficiency anaemia','Sickle cell crisis','Transfusion reaction TRALI','ABO incompatibility','GVHD steroid-refractory ruxolitinib','CMV reactivation letermovir','Busulfan conditioning','HLA haplo donor PTCy','CAR-T CRS grading','Flow cytometry of B-ALL','Consent for clinical trial','VOD after transplant','ITP first line','TTP plasma exchange','Hodgkin lymphoma ABVD'];
const pool=[];const groups=[...new Set(Object.values(G).flatMap(x=>x.groups))];
for(let i=0;i<6000;i++){const t=topics[i%topics.length];pool.push({sec:/M\d|CAR|transplant/.test(groups[i%groups.length])?'tx':'ch',grp:groups[i%groups.length],q:{ak:'h'+i,topic:t+' '+(i%300),stem:t+' case '+i,ask:'What next?'}});}
ctx.__haPool=()=>pool;ctx.__haKey=q=>q.ak;
const rd=/readiness-[0-9a-f]{16}\.js/.exec(fs.readFileSync(path.join(R,'index.html'),'utf8'))[0];
vm.runInContext(fs.readFileSync(path.join(R,rd),'utf8'),ctx);
const recs={};pool.slice(0,900).forEach((it,i)=>recs[it.q.ak]={c:1,ok:i%5!==0,s:it.sec,t:i});
ls['tabank.profiles.v1']=JSON.stringify({cur:'me',profiles:{me:{recs,tests:[{scope:'abh',right:180,total:240,t:1}]}}});
for(const ex of ['abh','frcpath','eha','ebmt']){const ft=ctx.__haFastTrack(ex);const st=ctx.__haReadiness.state(ex);const ar={};
 pool.forEach(it=>{if(ft.includes(it.q.ak)){const a=ctx.__haExamTag(ex,it.q).area;ar[a]=(ar[a]||0)+1}});
 console.log(rd,ex,'fast',ft.length,'done',st.o.done,'fastDone',st.fastDone,'st',st.st,JSON.stringify(ar),'thin',JSON.stringify(st.f&&st.f.thin));}
