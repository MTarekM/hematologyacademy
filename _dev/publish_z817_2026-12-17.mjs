import fs from "node:fs";
import crypto from "node:crypto";
const sha = (b) => crypto.createHash("sha256").update(b).digest("hex");
const OLD_APP = "assets/app-e5dedd43.js", OLD_IDX = "assets/index-991ac042.js";
// convention check: names carry the first 8 hex of the content sha256
for (const f of [OLD_APP, OLD_IDX]) {
  const h = sha(fs.readFileSync(f));
  if (!f.includes(h.slice(0, 8))) throw new Error("naming convention broken for " + f + " sha " + h.slice(0, 12));
}
// 1. new app chunk
const appNew = fs.readFileSync("/tmp/app-ha-ask.js");
const appHash = sha(appNew).slice(0, 8);
const APP_NEW = "assets/app-" + appHash + ".js";
if (fs.existsSync(APP_NEW)) throw new Error("app name collision " + APP_NEW);
fs.writeFileSync(APP_NEW, appNew);
// 2. entry chunk: repoint every mention of the old app chunk name
const idxSrc = fs.readFileSync(OLD_IDX, "utf8");
const mentions = idxSrc.split("app-e5dedd43").length - 1;
const idxNew = Buffer.from(idxSrc.split("app-e5dedd43").join("app-" + appHash), "utf8");
const idxHash = sha(idxNew).slice(0, 8);
const IDX_NEW = "assets/index-" + idxHash + ".js";
fs.writeFileSync(IDX_NEW, idxNew);
// 3. index.html
let html = fs.readFileSync("index.html", "utf8");
const htmlOld = Buffer.from(html, "utf8");
html = html.split("assets/index-991ac042.js").join("assets/index-" + idxHash + ".js");
if (html.includes("app-e5dedd43")) html = html.split("app-e5dedd43").join("app-" + appHash);
fs.writeFileSync("index.html", html);
// 4. version/build/bank
const at = new Date().toISOString().replace(/\.\d+Z$/, "Z");
fs.writeFileSync("version.json", JSON.stringify({ build: "z817", entry: IDX_NEW }) + "\n");
fs.writeFileSync("build.json", JSON.stringify({ build: "z817", entry: IDX_NEW, at }) + "\n");
const bank = JSON.parse(fs.readFileSync("served-bank.json", "utf8"));
bank.build = "z817";
fs.writeFileSync("served-bank.json", JSON.stringify(bank, null, 1) + "\n");
const meas = (f) => { const b = fs.readFileSync(f); return { file: f, bytes: b.length, sha8: sha(b).slice(0, 8) }; };
console.log(JSON.stringify({
  app: { name: APP_NEW, bytes: appNew.length, sha256: sha(appNew), old: { bytes: fs.statSync(OLD_APP).size, sha256: sha(fs.readFileSync(OLD_APP)) } },
  entry: { name: IDX_NEW, bytes: idxNew.length, sha256: sha(idxNew), mentions_repointed: mentions, old: { name: OLD_IDX, bytes: fs.statSync(OLD_IDX).size } },
  html: { bytes: Buffer.byteLength(html), sha256: sha(Buffer.from(html, "utf8")), old_bytes: htmlOld.length },
  at,
}, null, 1));
