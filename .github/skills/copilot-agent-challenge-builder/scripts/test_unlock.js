// Unlock test with Node WebCrypto (the same algorithms the browser uses).
// Usage (from the run folder, S=<skill>/scripts): node $S/test_unlock.js pack/learner spec/gate.json [spec/deliveries.json]
//  - with deliveries.json: every code and master of a RETIRED delivery opens nothing on these pages (new-delivery check)
// Checks the core/bonus gate:
//  - a wrong code opens nothing
//  - code after Challenge 1 -> {1} opens challenge-2 only; after Challenge 2 -> {1,2} opens challenge-3;
//    after Challenge 3 -> {1,2,3} opens BOTH bonus pages and finish.html (hack complete)
//  - bonus codes add level 4 / level 5 (bonus 2 also adds 4 only when it builds on bonus 1)
//  - nested seals: finish.html's "both bonuses done" view needs levels 4 AND 5 (combined key)
//  - every challenge page (plaintext or decrypted) holds the "In plain terms" explainer box
//  - the master opens everything
const fs = require("fs"), path = require("path");
const { subtle } = globalThis.crypto || require("crypto").webcrypto;
const [site, gateFile, delivFile] = process.argv.slice(2);
const G = JSON.parse(fs.readFileSync(gateFile, "utf8"));
const html = f => fs.readFileSync(path.join(site, f), "utf8");
const idx = html("index.html");
const W = JSON.parse(idx.match(/,W=(\[.*?\]),MSG=/s)[1]);
const SALT = JSON.parse(idx.match(/,SALT=("(?:[^"\\]|\\.)*")/)[1]);
const IT = parseInt(idx.match(/,IT=(\d+)/)[1], 10);
const te = new TextEncoder(), td = new TextDecoder(), b = s => Uint8Array.from(Buffer.from(s, "base64"));
async function unwrap(code) {
  const n = code.replace(/\s+/g, "").toUpperCase();
  const base = await subtle.importKey("raw", te.encode(n), "PBKDF2", false, ["deriveKey"]);
  const k = await subtle.deriveKey({ name: "PBKDF2", salt: te.encode(SALT), iterations: IT, hash: "SHA-256" }, base, { name: "AES-GCM", length: 256 }, false, ["decrypt"]);
  for (const w of W) { try { return new Uint8Array(await subtle.decrypt({ name: "AES-GCM", iv: b(w.iv), additionalData: te.encode("lvl") }, k, b(w.ct))); } catch (e) {} }
  return null;
}
function parse(pt) { const o = {}; for (let i = 0; i + 33 <= pt.length; i += 33) o[pt[i]] = pt.slice(i + 1, i + 33); return o; }
async function keyFor(keys, attr) {
  const ls = attr.split("+").map(Number).sort((a, b) => a - b);
  if (!ls.every(l => keys[l])) return null;
  let raw = keys[ls[0]];
  if (ls.length > 1) { const cat = new Uint8Array(32 * ls.length); ls.forEach((l, i) => cat.set(keys[l], i * 32)); raw = new Uint8Array(await subtle.digest("SHA-256", cat)); }
  return subtle.importKey("raw", raw, "AES-GCM", false, ["decrypt"]);
}
async function dec(keys, attr, iv, ct) {
  const k = await keyFor(keys, attr); if (!k) return null;
  try { return td.decode(await subtle.decrypt({ name: "AES-GCM", iv: b(iv) }, k, b(ct))); } catch (e) { return null; }
}
async function openPage(keys, file) {          // returns decrypted inner HTML, "open" for an ungated page, or null
  const m = html(file).match(/id="gated" class="seal" data-l="([\d+]+)" data-iv="([^"]+)" data-ct="([^"]+)"/);
  if (!m) return "open";
  return dec(keys, m[1], m[2], m[3]);
}
async function seals(keys, text, attr) {        // decrypt every seal with data-l == attr inside text
  const re = new RegExp(`data-l="${attr.replace("+", "\\+")}" data-iv="([^"]+)" data-ct="([^"]+)"`, "g"); let m, n = 0, okc = 0;
  while ((m = re.exec(text))) { n++; if (await dec(keys, attr, m[1], m[2]) !== null) okc++; }
  return [okc, n];
}
(async () => {
  let fail = 0; const ok = (c, msg) => { console.log((c ? "PASS " : "FAIL ") + msg); if (!c) fail++; };
  ok((await unwrap("WRONG-0000")) === null, "wrong code stays locked");
  const pages = { 1: ["challenge-2.html"], 2: ["challenge-3.html"], 3: ["bonus-1.html", "bonus-2.html", "finish.html"] };
  const want = [[1], [1, 2], [1, 2, 3], [1, 2, 3, 4]];
  const K = [];
  for (let k = 0; k < 5; k++) {
    const pt = await unwrap(G.codes[k]); const keys = pt ? parse(pt) : {}; K.push(keys);
    const got = Object.keys(keys).map(Number).sort();
    if (k < 4) ok(JSON.stringify(got) === JSON.stringify(want[k]), `code ${k + 1} unwraps levels {${got}} (want {${want[k]}})`);
    else ok(["1,2,3,5", "1,2,3,4,5"].includes(String(got)), `bonus 2 code unwraps levels {${got}} ({1,2,3,5}, or {1,2,3,4,5} when bonus 2 builds on bonus 1)`);
  }
  for (const [lvl, files] of Object.entries(pages)) for (const f of files) {
    const L = +lvl;
    ok((await openPage(K[L - 1], f)) !== null, `code ${L} opens ${f}`);
    if (L > 1) ok((await openPage(K[L - 2], f)) === null, `code ${L - 1} does NOT open ${f}`);
  }
  ok((await openPage({}, "challenge-2.html")) === null, "no code: challenge-2.html stays locked");
  // explainer box present on every challenge page
  for (const f of ["challenge-1.html", "challenge-2.html", "challenge-3.html", "bonus-1.html", "bonus-2.html"]) {
    const inner = f === "challenge-1.html" ? html(f) : await openPage(K[4], f);
    ok(inner && inner.includes('<aside class="explain"') && inner.includes("In plain terms"), `${f}: "In plain terms" box present (inside the encrypted payload when locked)`);
  }
  // nested seals on the hack-complete page: bonus states
  const fin = await openPage(K[2], "finish.html");
  const [a4, n4] = await seals(K[3], fin, "4"); ok(n4 > 0 && a4 === n4, "bonus 1 code opens the bonus-1-done view on finish.html");
  const [b4] = await seals(K[2], fin, "4"); ok(b4 === 0, "Challenge 3 code does NOT open the bonus-1-done view");
  const both = { ...K[3], ...K[4] };
  const [c45, n45] = await seals(both, fin, "4+5"); ok(n45 > 0 && c45 === n45, "bonus 1 + bonus 2 codes together open the both-bonuses view (combined key)");
  const dep = String(Object.keys(K[4]).map(Number).sort()) === "1,2,3,4,5";
  if (!dep) { const [d45] = await seals(K[4], fin, "4+5"); ok(d45 === 0, "bonus 2 code alone does NOT open the both-bonuses view"); }
  const pt = await unwrap(G.master); const all = pt ? parse(pt) : {};
  ok(Object.keys(all).length === 5, "master unwraps all 5 level keys");
  for (const f of ["challenge-2.html", "challenge-3.html", "bonus-1.html", "bonus-2.html", "finish.html"]) ok((await openPage(all, f)) !== null, `master opens ${f}`);
  const [m45, mn] = await seals(all, idx, "4+5"); ok(mn > 0 && m45 === mn, "master opens the combined-key views on index.html");
  if (delivFile) {
    const D = JSON.parse(fs.readFileSync(delivFile, "utf8")).deliveries || [];
    const cur = D.filter(d => d.status === "current");
    ok(cur.length === 1 && (!G.code_set_id || cur[0].code_set_id === G.code_set_id), `deliveries.json: one current delivery, matching gate.json's code set (${G.code_set_id || "n/a"})`);
    for (const d of D.filter(d => d.status !== "current")) {
      let opened = 0; const cs = (d.codes || []).concat(d.master ? [d.master] : []);
      for (const c of cs) if ((await unwrap(c)) !== null) opened++;
      ok(cs.length > 0 && opened === 0, `retired delivery ${d.id} (${d.date}, code set ${d.code_set_id}): none of its ${cs.length} codes opens these pages`);
    }
  }
  console.log(fail ? `${fail} FAILED` : "ALL PASS"); process.exit(fail ? 1 : 0);
})();
