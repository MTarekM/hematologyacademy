import fs from "node:fs";
for (const [page, cssFile] of [["report.html", "_dev/theme_report_2026-12-17.css"], ["ask-abstracts.html", "_dev/theme_ask_2026-12-17.css"]]) {
  const src = fs.readFileSync(page, "utf8");
  const css = fs.readFileSync(cssFile, "utf8");
  const re = /(<style[^>]*>)([\s\S]*?)(<\/style>)/;
  const m = re.exec(src);
  if (!m) throw new Error("no style block in " + page);
  if (src.split(m[0]).length - 1 !== 1) throw new Error("style block not unique in " + page);
  const out = src.replace(re, (_, a, _b, c) => a + "\n" + css + c);
  // invariant: everything outside the style block is byte-identical
  const outsideOld = src.replace(re, "\u0000"), outsideNew = out.replace(re, "\u0000");
  if (outsideOld !== outsideNew) throw new Error("bytes outside the style block changed in " + page);
  fs.writeFileSync(page, out);
  const b = fs.readFileSync(page);
  console.log(JSON.stringify({ page, bytes: b.length, was: Buffer.byteLength(src, "utf8"), style_was: m[2].length, style_now: css.length }));
}
