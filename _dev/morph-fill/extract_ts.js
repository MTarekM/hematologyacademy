// Pull the inline ASH Image Bank index (const ts=[...]) out of the app chunk as JSON.
// usage: node extract_ts.js <app_chunk> <out.json>
const fs = require('fs'), vm = require('vm');
const s = fs.readFileSync(process.argv[2], 'utf8');
const i = s.indexOf(',ts=[{id:"'); const re = /l:\d+\}\]/g; re.lastIndex = i; const m = re.exec(s);
const arr = vm.runInNewContext('(' + s.slice(i + 4, m.index + m[0].length) + ')', {});
fs.writeFileSync(process.argv[3], JSON.stringify(arr)); console.log('ts rows', arr.length);
// optional: node extract_ts.js <app_chunk> <out.json> <reports_chunk> <reports_out.json>
if (process.argv[4]) {
  const r = fs.readFileSync(process.argv[4], 'utf8');
  const body = r.slice(r.indexOf('{'), r.lastIndexOf('};export') + 1);
  const obj = vm.runInNewContext('(' + body + ')', {});
  fs.writeFileSync(process.argv[5], JSON.stringify(obj)); console.log('served reports', Object.keys(obj).length);
}
