const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

class Element {
  children = [];
  textContent = "";
  classes = new Set();
  listeners = {};
  classList = { add: (value) => this.classes.add(value) };
  constructor(tagName) { this.tagName = tagName; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  setAttribute(name, value) { this[name] = value; }
  addEventListener(name, handler) { this.listeners[name] = handler; }
  set innerHTML(_) { throw new Error("Data must not be interpreted as HTML."); }
}

const script = readFileSync(path.join(__dirname,
  "..", "src", "FbcHackApp.Web", "wwwroot", "js", "site.js"), "utf8");

function load() {
  const context = vm.createContext({
    document: {
      querySelectorAll: () => [],
      querySelector: () => null,
      createElement: (tag) => new Element(tag),
    },
  });
  vm.runInContext(script, context);
  return context;
}

const text = (node) => [node.textContent, ...node.children.map(text)].join("|");

test("tables keep literal markup, mark numbers and status, and wire sorting and record lookup", () => {
  const { renderTable } = load();
  const sorted = [];
  const viewed = [];
  const table = renderTable({
    name: "Orders", columns: ["id", "status", "amount", "note"],
    data: { rows: [{ key: "A-1", values: { id: "A-1", status: "Open", amount: 12.5, note: "<img onerror=x>" } }] },
  }, "amount", true, (column) => sorted.push(column), (key) => viewed.push(key));
  const [, head, body] = table.children;
  const headings = head.children[0].children;
  assert.equal(headings[2]["aria-sort"], "descending");
  headings[0].children[0].listeners.click();
  const cells = body.children[0].children;
  assert.equal(cells[1].children[0].tagName, "fluent-badge");
  assert.ok(cells[2].classes.has("numeric"));
  assert.equal(cells[3].textContent, "<img onerror=x>");
  cells[4].children[0].listeners.click();
  assert.deepEqual(sorted, ["id"]);
  assert.deepEqual(viewed, ["A-1"]);
});

test("pager disables unavailable pages and requests the chosen one", () => {
  const { renderPager } = load();
  const pages = [];
  const [first, previous, label, next, last] = renderPager({ page: 1, pages: 3 }, (page) => pages.push(page));
  assert.ok(first.disabled && previous.disabled);
  assert.equal(label.textContent, "Page 1 of 3");
  next.listeners.click();
  last.listeners.click();
  assert.deepEqual(pages, [2, 3]);
});

test("single records render nested values as fields and lists without HTML", () => {
  const { renderRecord } = load();
  const list = renderRecord({ name: "<b>x</b>", tags: ["a", "b"], owner: { region: "North" }, empty: null });
  assert.equal(list.tagName, "dl");
  assert.match(text(list), /name\|.*<b>x<\/b>.*tags.*\|a.*\|b.*region.*North/);
});
