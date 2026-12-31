const fs=require("fs"),vm=require("vm");const ctx={console,JSON,Math,Object,Array,String,Number,RegExp,localStorage:{getItem:()=>null,setItem(){}},document:{readyState:"complete",querySelector:()=>null,addEventListener(){}},addEventListener(){},setTimeout:()=>0,setInterval:()=>0};ctx.window=ctx;vm.createContext(ctx);
const idx=fs.readFileSync("index.html","utf8");JSON.parse("["+/var files = \[([^\]]*)\]/.exec(idx)[1]+"]").forEach(f=>vm.runInContext(fs.readFileSync(f.slice(2),"utf8"),ctx));
const SYS={
 "Cardiovascular":/\b(heart|cardi\w*|coronar\w*|myocard\w*|valv\w*|aort\w*|atheroscler\w*|endocardit\w*|pericard\w*|murmur|arrhythm\w*|vasculitis|aneurysm|hypertensi\w*)/g,
 "Respiratory":/\b(lung|pulmonar\w*|alveol\w*|bronch\w*|pleura\w*|pneumon\w*|asthma|copd|emphysema|sarcoid\w*|mesothelioma)/g,
 "Renal":/\b(kidney|renal|glomerul\w*|nephr\w*|tubul\w*|urinary|bladder|ureter\w*|urothel\w*)/g,
 "Gastrointestinal":/\b(liver|hepat\w*|cirrho\w*|bowel|colon\w*|colitis|crohn|esophag\w*|gastr\w*|stomach|pancrea\w*|intestin\w*|ileum|duoden\w*|biliar\w*|gallbladder|appendi\w*|celiac)/g,
 "Endocrine":/\b(thyroid\w*|adrenal\w*|pituitar\w*|parathyroid\w*|diabet\w*|insulin\w*|cortisol|pheochromocytoma|graves)/g,
 "Reproductive":/\b(breast|ovar\w*|uter\w*|cervi\w*|endometri\w*|testi\w*|prostat\w*|placent\w*|pregnan\w*|vulva\w*|penile|seminoma)/g,
 "Neurology and Special Senses":/\b(brain|cerebr\w*|neuron\w*|spinal|mening\w*|glioma|neural|dementia|alzheimer|parkinson|multiple sclerosis|herniation|retin\w*|eye)/g,
 "Musculoskeletal, Skin and Connective Tissue":/\b(bone|osteo\w*|joint|arthrit\w*|gout|skin|derm\w*|melanoma|muscle|tendon|cartilage|lupus|scleroderma)/g,
 "Hematology and Oncology":/\b(anemi\w*|anaemi\w*|leuk\w*|lymphom\w*|myeloma|platelet\w*|thalass\w*|sickle|hemolys\w*|coagul\w*|marrow|spleen|splen\w*)/g
};
const GEN=/\b(necros\w*|apoptos\w*|inflammat\w*|neoplas\w*|carcinogen\w*|metaplas\w*|dysplas\w*|hyperplas\w*|atroph\w*|amyloid\w*|wound|heal\w*|repair|calcific\w*|free radical|cell injury|ischemi\w*|infarct\w*|granulom\w*|chemokine|cytokine|tumor marker|oncogene\w*|tumor suppressor|metasta\w*|grading|staging|aging|senescen\w*|edema|shock|thrombos\w*|embol\w*|invasi\w*|in-situ|in situ|spread|paraneoplast\w*)/i;
const moves={};let n=0;const ex=[];
ctx.__UGDATA.filter(q=>q.chapter==="Pathology").forEach(q=>{
 const ta=((q.topic||"")+" "+(q.ask||"")).toLowerCase();if(GEN.test(ta))return;
 const t=(ta+" "+String(q.stem||"").slice(0,400)).toLowerCase();const sc=Object.entries(SYS).map(([k,r])=>[k,(t.match(r)||[]).length+2*((ta.match(r)||[]).length)]).sort((a,b)=>b[1]-a[1]);
 if(sc[0][1]>=5&&sc[0][1]>=3*sc[1][1]){moves[sc[0][0]]=(moves[sc[0][0]]||0)+1;n++;ex.push([q.id,sc[0][0],q.topic])}});
console.log("pathology rows to move",n,JSON.stringify(moves));
fs.writeFileSync("/tmp/pathmoves.json",JSON.stringify(ex));
let seed=3;const r=()=>(seed=(seed*1103515245+12345)%2147483648)/2147483648;for(let i=0;i<30;i++){const e=ex[Math.floor(r()*ex.length)];console.log(e.join(" | "))}
