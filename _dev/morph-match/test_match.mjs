import fs from 'fs';
const src=fs.readFileSync(process.argv[2],'utf8').replace(/^const MATCH_INDEX.*$/m,'').replace(/^const REPORTS_MODULE.*$/m,'');
const $=()=>{throw 0};
const api=new Function('$',src+';return {fingerprint,bestMatch,hexBytes};')($);
const idx=JSON.parse(fs.readFileSync(process.argv[3]));
const rows=idx.rows.map(([k,b,c])=>({k,b:api.hexBytes(b),c:api.hexBytes(c)}));
const reports=JSON.parse(fs.readFileSync('/tmp/mr/reports.json'));
const cases=JSON.parse(fs.readFileSync('/tmp/mh/cases.json'));
const tally={};let ms=0;
for(const [f,w,h,k,t] of cases){
  const d=fs.readFileSync('/tmp/mh/raw/'+f);const t0=performance.now();
  const hit=api.bestMatch(api.fingerprint(d,w,h),rows,reports);ms+=performance.now()-t0;
  const T=tally[t]||(tally[t]={n:0,matched:0,right:0,wrong:0});T.n++;
  if(hit){T.matched++; if(reports[hit.key]===reports[k]) T.right++; else T.wrong++;}
}
console.log(JSON.stringify(tally));console.log('mean ms per image',(ms/cases.length).toFixed(1));
