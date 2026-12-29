const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

class Element {
  children = [];
  textContent = "";
  classes = new Set();
  classList = { add: (value) => this.classes.add(value) };
  constructor(tagName) { this.tagName = tagName; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  setAttribute(name, value) { this[name] = value; }
  set innerHTML(_) { throw new Error("JSON must not be interpreted as HTML."); }
}

const script = readFileSync(path.join(__dirname,
  "..", "src", "FbcHackApp.Web", "wwwroot", "js", "site.js"), "utf8");

function render(data, search = "") {
  const context = vm.createContext({
    document: {
      querySelectorAll: () => [],
      querySelector: () => null,
      createElement: (tag) => new Element(tag),
    },
  });
  vm.runInContext(script, context);
  const output = new Element("div");
  const status = new Element("p");
  const counts = context.renderScenarioData(data, output, status, search);
  return { output, status, counts };
}

test("JSON records retain supplied columns, nested values, numbers and literal markup", () => {
  const { output, status } = render({ records: [
    { name: "<img src=x onerror=alert(1)>", amount: 12.5, details: { ok: true } },
    { name: "Packing", note: "additional property" },
  ] });
  const table = output.children[0];
  const headings = table.children[1].children[0].children;
  assert.deepEqual(headings.map((cell) => cell.textContent), ["name", "amount", "details", "note", "Details"]);
  const row = table.children[2].children[0];
  assert.equal(row.children[0].textContent, "<img src=x onerror=alert(1)>");
  assert.equal(row.children[1].textContent, "12.5");
  assert.ok(row.children[1].classes.has("numeric"));
  assert.equal(row.children[2].textContent, '{"ok":true}');
  assert.equal(status.textContent, "2 records loaded.");
});

test("search includes nested values without changing source records and has an explicit no-match view", () => {
  const records = [{ details: { zone: "North" }, status: "Review" }, { details: { zone: "South" } }];
  const { output, status, counts } = render(records, " NORTH ");
  assert.equal(counts.total, 2);
  assert.equal(counts.matching, 1);
  assert.equal(records.length, 2);
  assert.equal(status.textContent, "1 of 2 matching records.");
  const cells = output.children[0].children[2].children[0].children;
  assert.equal(cells[1].children[0].tagName, "fluent-badge");
  assert.equal(cells[1].children[0].textContent, "Review");
  const detail = cells[2].children[0];
  assert.equal(detail.tagName, "details");
  assert.match(detail.children[1].textContent, /"zone": "North"/);
  assert.equal(render(records, "not-present").status.textContent, "No records match your search.");
});

test("empty lists and non-tabular JSON have explicit useful displays", () => {
  assert.equal(render([]).status.textContent, "No records available.");
  const { output, status } = render({ metadata: { reviewed: false } });
  assert.equal(output.children[0].tagName, "pre");
  assert.match(output.children[0].textContent, /"reviewed": false/);
  assert.equal(status.textContent, "JSON document loaded.");
});
