import fs from "node:fs";
import crypto from "node:crypto";
const sha = (b) => crypto.createHash("sha256").update(b).digest("hex");
const OLD = "Morphology report", NEW = "Morphology AI reporter";
const APP = "assets/app-8ceb7580.js", IDX = "assets/index-40fbc476.js";
const appSrc = fs.readFileSync(APP, "utf8");
const appCount = appSrc.split(OLD).length - 1;
if (appCount !== 2) throw new Error("expected 2 occurrences in the app chunk, found " + appCount);
let app = appSrc.split(OLD).join(NEW);
const vOld = '"./report.html?v=z811"';
if (app.split(vOld).length - 1 !== 1) throw new Error("iframe build tag not found once");
app = app.split(vOld).join('"./report.html?v=z821"');
const appBuf = Buffer.from(app, "utf8");
const appHash = sha(appBuf).slice(0, 8);
const APP_NEW = "assets/app-" + appHash + ".js";
if (fs.existsSync(APP_NEW)) throw new Error("collision " + APP_NEW);
fs.writeFileSync(APP_NEW, appBuf);
const idxSrc = fs.readFileSync(IDX, "utf8");
const idxBuf = Buffer.from(idxSrc.split("app-8ceb7580").join("app-" + appHash), "utf8");
const idxHash = sha(idxBuf).slice(0, 8);
const IDX_NEW = "assets/index-" + idxHash + ".js";
fs.writeFileSync(IDX_NEW, idxBuf);
let html = fs.readFileSync("index.html", "utf8");
html = html.split("assets/index-40fbc476.js").join(IDX_NEW);
fs.writeFileSync("index.html", html);
let rep = fs.readFileSync("report.html", "utf8");
const repCount = rep.split(OLD).length - 1;
if (repCount !== 3) throw new Error("expected 3 occurrences in report.html, found " + repCount);
rep = rep.split(OLD).join(NEW);
fs.writeFileSync("report.html", rep);
for (const [f, fn] of [["version.json", (v) => { v.build = "z821"; v.entry = IDX_NEW; return v; }],
                       ["build.json", (v) => { v.build = "z821"; v.entry = IDX_NEW; v.at = new Date().toISOString().replace(/\.\d+Z$/, "Z"); return v; }]]) {
  const v = JSON.parse(fs.readFileSync(f, "utf8")); fs.writeFileSync(f, JSON.stringify(fn(v)) + "\n");
}
const k = JSON.parse(fs.readFileSync("served-bank.json", "utf8")); k.build = "z821";
fs.writeFileSync("served-bank.json", JSON.stringify(k, null, 1) + "\n");
// invariants
const appBack = Buffer.from(app.split(NEW).join(OLD).split('"./report.html?v=z821"').join(vOld), "utf8");
if (appBack.length !== Buffer.byteLength(appSrc, "utf8")) throw new Error("app round-trip length changed");
const repBack = Buffer.from(rep.split(NEW).join(OLD), "utf8");
if (repBack.length !== Buffer.byteLength(fs.readFileSync("report.html", "utf8").split(NEW).join(OLD), "utf8")) throw new Error("report round-trip changed");
console.log(JSON.stringify({
  app: { name: APP_NEW, bytes: appBuf.length, sha256: sha(appBuf), replaced: appCount, was: { name: APP, bytes: Buffer.byteLength(appSrc, "utf8") } },
  entry: { name: IDX_NEW, bytes: idxBuf.length, sha256: sha(idxBuf), was: IDX },
  report: { bytes: Buffer.byteLength(rep, "utf8"), sha256: sha(Buffer.from(rep, "utf8")), replaced: repCount },
  index_html: { bytes: Buffer.byteLength(html, "utf8") },
}, null, 1));
