import fs from "node:fs";
import crypto from "node:crypto";
const sha = (b) => crypto.createHash("sha256").update(b).digest("hex");
const OLD_APP = "assets/app-3cdfdb27.js", OLD_IDX = "assets/index-247a92ee.js";
for (const f of [OLD_APP, OLD_IDX]) {
  const h = sha(fs.readFileSync(f));
  if (!f.includes(h.slice(0, 8))) throw new Error("naming convention broken for " + f + " sha " + h.slice(0, 12));
}

// The nav entry for the standalone Ask the abstracts page: a button that opens an iframe overlay.
// Removing the nav pill is what the owner asked for; the page itself stays served and untouched.
const src = fs.readFileSync(OLD_APP, "utf8");
const label = '"Ask the abstracts"';
const at = src.indexOf(label);
if (at < 0) throw new Error("nav label not found");
const start = src.lastIndexOf('(0,e.jsx)("button"', at);
const end = src.indexOf(',"abstracts")', at) + ',"abstracts")'.length;
if (start < 0 || end <= start) throw new Error("could not bound the nav item");
const removed = src.slice(start, end);
if (!removed.includes('ask-abstracts.html?v=z811')) throw new Error("the span is not the ask nav item");
const occurrences = src.split(removed).length - 1;
if (occurrences !== 1) throw new Error("the span occurs " + occurrences + " times, expected 1");
const appNew = Buffer.from(src.slice(0, start) + src.slice(end), "utf8");
// the nav list must still be a valid list: the item before ends with ,"report"), and the next token is a call
const around = src.slice(end, end + 40);
if (!around.startsWith(',t("Guidelines and Lectures"')) throw new Error("unexpected text after the removed item: " + around);

const appHash = sha(appNew).slice(0, 8);
const APP_NEW = "assets/app-" + appHash + ".js";
if (fs.existsSync(APP_NEW)) throw new Error("app name collision " + APP_NEW);
fs.writeFileSync(APP_NEW, appNew);

const idxSrc = fs.readFileSync(OLD_IDX, "utf8");
const mentions = idxSrc.split("app-3cdfdb27").length - 1;
if (mentions < 1) throw new Error("the entry does not name the old app chunk");
const idxNew = Buffer.from(idxSrc.split("app-3cdfdb27").join("app-" + appHash), "utf8");
const idxHash = sha(idxNew).slice(0, 8);
const IDX_NEW = "assets/index-" + idxHash + ".js";
fs.writeFileSync(IDX_NEW, idxNew);

let html = fs.readFileSync("index.html", "utf8");
const htmlOldBytes = Buffer.byteLength(html);
html = html.split("assets/index-247a92ee.js").join(IDX_NEW);
if (html.includes("app-3cdfdb27")) html = html.split("app-3cdfdb27").join("app-" + appHash);
fs.writeFileSync("index.html", html);

console.log(JSON.stringify({
  removed_bytes: Buffer.byteLength(removed),
  removed_text_head: removed.slice(0, 120),
  removed_text_tail: removed.slice(-60),
  app: { name: APP_NEW, bytes: appNew.length, sha256: sha(appNew), old: { name: OLD_APP, bytes: fs.statSync(OLD_APP).size } },
  entry: { name: IDX_NEW, bytes: idxNew.length, sha256: sha(idxNew), mentions_repointed: mentions, old: OLD_IDX },
  html: { bytes: Buffer.byteLength(html), old_bytes: htmlOldBytes },
  ask_page_still_present: fs.existsSync("ask-abstracts.html"),
}, null, 1));
