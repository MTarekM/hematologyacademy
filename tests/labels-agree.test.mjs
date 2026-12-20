// Every label the site carries must agree, and the entry it names must exist.
//
// This is the check that would have caught both failures of 2026-12-20:
//   - version.json said z968 while index.html, sw.js and build.json said z965, which
//     made the page's own staleness check show "A newer version is available" to every
//     visitor for a build that did not exist;
//   - the prune deleted assets/index-5c1f56b6908b9e54.js, the entry version.json and
//     index.html both name, and the site could not boot.
//
// Run it before every push that touches the page:  node tests/labels-agree.test.mjs
// It reads the working tree, so it sees what you are about to publish, not what is served.
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
let failures = 0;
function ok(cond, label) {
  console.log((cond ? 'PASS  ' : 'FAIL  ') + label);
  if (!cond) failures++;
}
function read(p) { try { return readFileSync(join(ROOT, p), 'utf8'); } catch { return null; } }

const html = read('index.html');
const sw = read('sw.js');
const verRaw = read('version.json');
const bldRaw = read('build.json');
ok(!!html, 'index.html is present');
ok(!!sw, 'sw.js is present');
ok(!!verRaw, 'version.json is present');
ok(!!bldRaw, 'build.json is present');
if (failures) { console.log('RESULT FAILED'); process.exit(1); }

const ver = JSON.parse(verRaw);
const bld = JSON.parse(bldRaw);
const metaBuild = (/<meta\s+name="ha-build"\s+content="([^"]+)"/.exec(html) || [])[1] || '';
const metaEntry = (/<meta\s+name="ha-entry"\s+content="([^"]+)"/.exec(html) || [])[1] || '';
const swBuild = (/const BUILD = '([^']+)';/.exec(sw) || [])[1] || '';

ok(!!metaBuild, 'index.html carries an ha-build meta');
ok(!!metaEntry, 'index.html carries an ha-entry meta');
ok(!!swBuild, "sw.js carries a BUILD constant");
ok(!!ver.build, 'version.json carries a build');
ok(!!bld.build, 'build.json carries a build');
ok(!!bld.at, 'build.json carries an at timestamp');

ok(ver.build === metaBuild, `version.json build ${ver.build} == index.html ha-build ${metaBuild}`);
ok(ver.build === swBuild, `version.json build ${ver.build} == sw.js BUILD ${swBuild}`);
ok(ver.build === bld.build, `version.json build ${ver.build} == build.json build ${bld.build}`);

// version.json strips the './' the browser needs; compare the rest literally
const norm = (s) => String(s || '').replace(/^\.\//, '');
ok(norm(ver.entry) === norm(metaEntry), `version.json entry ${ver.entry} == index.html ha-entry ${metaEntry}`);
ok(norm(bld.entry) === norm(ver.entry), `build.json entry ${bld.entry} == version.json entry ${ver.entry}`);

// the entry must exist in the tree being published, and so must what it imports
const entryPath = norm(ver.entry);
ok(existsSync(join(ROOT, entryPath)), `the served entry exists on disk: ${entryPath}`);
if (existsSync(join(ROOT, entryPath))) {
  const entry = readFileSync(join(ROOT, entryPath), 'utf8');
  const dir = dirname(entryPath);
  const imports = new Set([...entry.matchAll(/"\.\/([A-Za-z0-9_.-]+\.(?:js|css))"/g)].map((m) => m[1]));
  for (const f of imports) {
    const p = dir === '.' ? f : join(dir, f);
    ok(existsSync(join(ROOT, p)), `entry import exists on disk: ${p}`);
  }
}

console.log('RESULT ' + (failures ? 'FAILED' : 'OK'));
process.exit(failures ? 1 : 0);
