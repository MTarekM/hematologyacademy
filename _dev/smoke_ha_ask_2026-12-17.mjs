// Local render proof: does the guard isolate a throwing block from its siblings?
import fs from "node:fs";
const block = fs.readFileSync("_dev/ha_ask_block_2026-12-17.txt", "utf8");
class Component { constructor(p) { this.props = p; this.state = {}; } setState(s) { this.state = Object.assign({}, this.state, s); } }
const d = { useState: (v) => [v, () => {}], Component };
const e = { jsx: (type, props) => ({ type, props: props || {} }), jsxs: (type, props) => ({ type, props: props || {} }) };
const src = block + "\nglobalThis.__block = { HaGuard, HaAskBox };";
new Function("d", "e", src)(d, e);
const { HaGuard, HaAskBox } = globalThis.__block;
const React_Component = Component;
function render(node) {
  if (node == null || node === false) return "";
  if (typeof node === "string" || typeof node === "number") return String(node);
  if (Array.isArray(node)) return node.map(render).join("");
  const { type, props } = node;
  const kids = props && props.children;
  if (typeof type === "function") {
    const inst = Object.create(type.prototype);
    if (type.prototype instanceof React_Component || type === HaGuard) {
      // class component with an error boundary
      inst.props = props; inst.state = {};
      const attempt = () => type.prototype.render.call(inst);
      try { return render(attempt()); }
      catch (err) {
        if (typeof type.getDerivedStateFromError === "function") {
          inst.state = Object.assign({}, inst.state, type.getDerivedStateFromError(err));
          return render(type.prototype.render.call(inst));
        }
        throw err;
      }
    }
    return render(type(props || {}));
  }
  const attrs = (props && props.className ? "[" + props.className + "]" : "") + (props && props.placeholder ? props.placeholder : "") + (props && props.children && typeof props.children === "string" ? props.children : "");
  return attrs + render(kids);
}
const chipRow = { type: "div", props: { className: "cf-chips", children: ["All Conferences 9,082", "ASH 2026 4,034"] } };
const card = { type: "article", props: { className: "cf-card", children: "ASH:1 card body" } };
const pager = { type: "div", props: { className: "cf-pager", children: "Page 1 of 135" } };
// 1. healthy block
const good = render({ type: "div", props: { children: [{ type: HaGuard, props: { children: { type: HaAskBox, props: {} } } }, chipRow, card, pager] } });
console.log("healthy: has placeholder:", good.includes("Ask the corpus: e.g."), "| has chips:", good.includes("cf-chips"), "| has card:", good.includes("card body"), "| has pager:", good.includes("Page 1 of 135"));
console.log("healthy length:", good.length);
// 2. forced throw inside the block
const bad = Object.create(HaAskBox.prototype);
const origBox = HaAskBox;
globalThis.__block.HaAskBox = function Boom() { throw new Error("forced render failure"); };
const e2 = e;
const throwing = globalThis.__block.HaAskBox;
const out2 = render({ type: "div", props: { children: [{ type: HaGuard, props: { children: { type: throwing, props: {} } } }, chipRow, card, pager] } });
console.log("forced throw: block rendered:", out2.includes("Ask the corpus"), "| chips:", out2.includes("cf-chips"), "| card:", out2.includes("card body"), "| pager:", out2.includes("Page 1 of 135"));
// 3. unguarded control: same throw without the guard must propagate
let propagated = false;
try { render({ type: "div", props: { children: [{ type: throwing, props: {} }, chipRow] } }); } catch (err) { propagated = true; }
console.log("unguarded control throws:", propagated);
