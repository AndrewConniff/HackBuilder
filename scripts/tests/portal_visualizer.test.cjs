// Verify the active portal's appearance, wording and scenario handoffs.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "..", "..", "portal", "visualizer.js"), "utf8");
const markdownSource = fs.readFileSync(path.join(__dirname, "..", "..", "portal", "markdown.js"), "utf8");
const html = fs.readFileSync(path.join(__dirname, "..", "..", "portal", "visualizer.html"), "utf8");
const css = fs.readFileSync(path.join(__dirname, "..", "..", "portal", "visualizer.css"), "utf8");
const catalogPatterns = JSON.parse(
  fs.readFileSync(path.join(__dirname, "..", "..", "portal", "catalog.json"), "utf8"),
).agenticPatterns;
const industries = [...new Set(fs.readFileSync(
  path.join(__dirname, "..", "..", "microsoft_industry_verticals.csv"), "utf8",
).trim().split(/\r?\n/).slice(1).map((line) => line.split(",")[0]))];

class Element {
  constructor(tag = "div") {
    this.tag = tag;
    this.value = "";
    this.checked = false;
    this.hidden = true;
    this.dataset = {};
    this.listeners = {};
    this.children = [];
    this.textContent = "";
  }
  addEventListener(name, handler) { this.listeners[name] = handler; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  add(child) { this.append(child); }
  setAttribute(name, value) { this[name] = value; }
  focus() { this.focused = true; }
  scrollIntoView() { this.scrolled = true; }
  showModal() { this.open = true; }
  close() { this.open = false; }
}

async function portal({ saved = null, dark = false, storageError = null, items = [], files = [],
  patterns = catalogPatterns, backendVersion = 30, review = { available: false },
  suitability = { available: false }, fileText = "",
  systemReady = true, systemFailure = false, identityFailure = false, handoffFailure = false,
  scopingFailure = false, scopingWait = null, hash = "", conversation = { messages: [], canSend: true },
  messageStatus = "dispatched", messageWait = null, messageHttpStatus = null, recommendations = { matches: [], errors: [] },
  recommendationWait = null, recommendationFailure = false, sourcePreview = null, sourceFailure = false,
  saveFailure = null } = {}) {
  const elements = new Map();
  const get = (id) => {
    if (!elements.has(id)) {
      const element = new Element();
      if (id === "create" || id === "refine") element.disabled = true;
      if (id === "import-zip" || id === "import-folder") element.files = [];
      elements.set(id, element);
    }
    return elements.get(id);
  };
  const inputs = (name) => {
    const found = [];
    const visit = (element) => {
      if (element.tag === "input" && element.name === name) found.push(element);
      for (const child of element.children || []) visit(child);
    };
    for (const element of elements.values()) visit(element);
    return found;
  };
  const queryInputs = (selector) => {
    const match = selector.match(/^input\[name="([^"]+)"\](:checked)?$/);
    return match ? inputs(match[1]).filter((input) => !match[2] || input.checked) : [];
  };
  const storage = new Map(saved === null ? [] : [["fbcbuilder-theme", saved]]);
  const listeners = {};
  const system = { matches: dark, addEventListener(name, handler) { this[name] = handler; } };
  const requests = [];
  const warnings = [];
  const location = { hash };
  let systemReport = null;
  let systemIdentity = null;
  const context = vm.createContext({
    document: {
      documentElement: new Element(), getElementById: get, createElement: (tag) => new Element(tag),
      createElementNS: (_, tag) => new Element(tag),
      querySelectorAll: queryInputs, querySelector: (selector) => queryInputs(selector)[0] || null,
      createTextNode: (value) => value,
    },
    matchMedia: () => system,
    addEventListener: (name, handler) => { listeners[name] = handler; },
    localStorage: {
      getItem(key) { if (storageError) throw storageError; return storage.get(key) ?? null; },
      setItem(key, value) { if (storageError) throw storageError; storage.set(key, value); },
      removeItem(key) { if (storageError) throw storageError; storage.delete(key); },
    },
    console: { warn: (...args) => warnings.push(args) },
    Option: function (name, value) { this.textContent = name; this.value = value; },
    FileReader: class {
      readAsDataURL(file) { this.result = `data:application/octet-stream;base64,${file.content}`; this.onload(); }
    },
    URL,
    crypto: require("node:crypto").webcrypto,
    location,
    setInterval: () => {},
    setTimeout: () => 1,
    clearTimeout: () => {},
    fetch: async (url, options = {}) => {
      requests.push({ url, options });
      const data = options.body ? JSON.parse(options.body) : {};
      if (url === "/api/scenarios/delete") {
        const index = items.findIndex((item) => item.projectSlug === data.projectSlug);
        if (index >= 0) items.splice(index, 1);
        return { ok: true, json: async () => ({ status: "deleted" }) };
      }
      if (url === "/api/import") {
        return { ok: true, json: async () => ({
          projectSlug: "import-test", intakeMode: data.reuseSource ? "scope" : "build",
        }) };
      }
      if (url === "/api/adapt" || (url === "/api/scenarios" && options.method === "POST")) {
        if (saveFailure) return { ok: false, status: 400, json: async () => ({ error: saveFailure }) };
        return { ok: true, json: async () => data };
      }
      if (url === "/api/reuse-recommendations") {
        if (recommendationWait) await recommendationWait;
        if (recommendationFailure) return { ok: false, json: async () => ({ error: "Profile unreadable." }) };
        return { ok: true, json: async () => recommendations };
      }
      if (url.startsWith("/api/reuse-source?")) {
        if (sourceFailure) return { ok: false, status: 400, json: async () => ({ error: "Source unavailable." }) };
        return { ok: true, json: async () => sourcePreview };
      }
      if (url === "/api/reuse-selection") {
        return { ok: true, json: async () => ({ response: { continuation: { status: "dispatched" } } }) };
      }
      if (url.startsWith("/api/conversation?")) {
        return { ok: true, json: async () => conversation };
      }
      if (url === "/api/conversation/send") {
        if (messageWait) await messageWait;
        if (messageHttpStatus) {
          return { ok: false, status: messageHttpStatus, json: async () => ({ error: "Request failed." }) };
        }
        return { ok: true, json: async () => ({ status: messageStatus,
          ...(messageStatus !== "dispatched" ? { error: "Delivery uncertain; check VS Code." } : {}) }) };
      }
      if (url === "/api/handoff" && handoffFailure) {
        return { ok: false, json: async () => ({ error: "Agent chat launcher unavailable." }) };
      }
      if (url === "/api/scoping-response") {
        if (scopingWait) await scopingWait;
        if (scopingFailure === "offline") throw new TypeError("Failed to fetch");
        if (scopingFailure) return { ok: false, json: async () => ({ error: "The brief changed. Refresh first." }) };
        const response = { decision: data.decision, changes: data.changes, fingerprint: data.fingerprint,
          continuation: { status: "dispatched" } };
        const item = items.find((entry) => entry.projectSlug === data.projectSlug);
        item.scoping = { ...item.scoping, response, responseCurrent: true };
        return { ok: true, json: async () => ({ response }) };
      }
      const services = ["foundry", "container-apps", "functions"];
      const profile = { services, buildMode: "local", localFunctions: true,
        loadTests: true, stages: { application: ["dotnet"] } };
      if (url === "/api/prerequisites/check") {
        if (systemFailure) return { ok: false, json: async () => ({ error: "Checker timed out." }) };
        systemReport = { ...profile, ready: systemReady, checkedAtUtc: "2026-10-24T22:00:00Z",
          checks: [{ id: "dotnet", name: ".NET SDK", ok: systemReady, detail: "SDK result", fix: systemReady ? "" : "Install SDK." }] };
      }
      if (url === "/api/system/identity") {
        if (identityFailure) return { ok: false, json: async () => ({ error: "CLI accounts differ." }) };
        systemIdentity = { status: "ready", checkedAtUtc: "now",
          identity: { scope: { account: "operator@example.test", tenantId: "tenant", subscriptionId: "sub" } } };
      }
      const body = url === "/api/catalog"
        ? { portalMode: "visualizer", industries, services: [
          { id: "foundry", name: "Foundry" }, { id: "container-apps", name: "Container Apps" },
        ], businessUnits: [], pillars: [], domains: [],
          agenticPatterns: patterns, backendEngineVersion: backendVersion,
          resourceRestrictionProfiles: [{ id: "fbc", name: "FBC Resource Restrictions" }],
          defaultResourceRestrictionProfile: "fbc" }
        : url === "/api/reuse-sources" ? { scenarios: [], errors: [] }
        : url === "/api/prerequisites/plan" ? { plan: profile,
          checks: [{ id: "dotnet", name: ".NET SDK", state: "not-checked", stages: ["application"] }],
          report: systemReport && JSON.stringify(services) === JSON.stringify(systemReport.services) ? systemReport : null,
          identity: systemIdentity }
        : url === "/api/prerequisites/check" ? systemReport
        : url === "/api/system/identity" ? systemIdentity
        : url === "/api/handoff" ? { message: "Brief sent." }
        : url === "/api/chat-open" ? { message: "Existing scenario chat reopened automatically." }
        : url === "/api/open-package-folder" ? { message: "Opened package folder." }
        : url.startsWith("/api/review?") ? review
        : url.startsWith("/api/suitability-review?") ? suitability
        : url === "/api/scenarios" ? items : files;
      return { ok: true, json: async () => body, text: async () => fileText };
    },
  });
  vm.runInContext(markdownSource, context);
  vm.runInContext(source, context);
  await new Promise(setImmediate);
  const change = (value) => { get("theme").value = value; get("theme").listeners.change(); };
  const theme = () => context.document.documentElement.dataset.theme;
  const choose = () => vm.runInContext('select("test-scenario")', context);
  const refresh = () => vm.runInContext("refresh()", context);
  const sendMessage = () => vm.runInContext("sendConversationMessage()", context);
  const preview = (file) => vm.runInContext(`preview("test-scenario", ${JSON.stringify(file)})`, context);
  const render = (text) => {
    context.markdownText = text;
    vm.runInContext('renderMarkdown(document.getElementById("test-markdown"), markdownText)', context);
    return get("test-markdown");
  };
  const navigate = (view) => get(`nav-${view}`).listeners.click({ preventDefault() {} });
  const checkChoice = (name, value) => {
    const group = inputs(name);
    assert.ok(group.some((input) => input.value === value), `Missing ${name} choice: ${value}`);
    for (const input of group) input.checked = input.value === value;
    const input = group.find((entry) => entry.checked);
    if (input.listeners.change) input.listeners.change();
  };
  return { get, storage, listeners, system, requests, warnings, change, theme, choose, refresh, preview, render,
    navigate, location, checkChoice, inputs, sendMessage,
    approveSuitability: () => vm.runInContext("approveSuitability()", context),
    recoverScenario: () => vm.runInContext("recoverScenario()", context),
    legacyRecoveryText: () => vm.runInContext("recoveryText", context),
    deleteScenario: () => vm.runInContext("deleteScenario()", context),
    importInputs: () => vm.runInContext("importInputs()", context),
    suggest: () => vm.runInContext("suggestMatches()", context),
    compare: () => vm.runInContext("compareBriefMatches()", context),
    selectedSource: () => vm.runInContext("reuseSource", context) };
}

test("ZIP import sends the selected file and explicitly hands off the imported project", async () => {
  const ui = await portal();
  ui.get("import-zip").files = [{ name: "import-test.zip", size: 3, content: "YWJj" }];
  await ui.importInputs();
  const imported = ui.requests.find((entry) => entry.url === "/api/import");
  assert.deepEqual(JSON.parse(imported.options.body), { kind: "zip", name: "import-test.zip", content: "YWJj" });
  const handoff = ui.requests.find((entry) => entry.url === "/api/handoff");
  assert.deepEqual(JSON.parse(handoff.options.body), { projectSlug: "import-test", phase: "scenario" });
});

test("Folder import retains relative paths and requires a reviewed reuse source", async () => {
  const ui = await portal();
  ui.get("import-folder").files = [{
    name: "01-requirements.md", webkitRelativePath: "import-test/demo-deploy-intake/01-requirements.md",
    size: 3, content: "YWJj",
  }];
  ui.get("import-source").value = "source";
  await assert.rejects(ui.importInputs(), /Review the selected source/);
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/import").length, 0);
  ui.get("import-source").value = "";
  await ui.importInputs();
  assert.deepEqual(JSON.parse(ui.requests.find((entry) => entry.url === "/api/import").options.body), {
    kind: "folder", name: "import-test", files: [{
      path: "import-test/demo-deploy-intake/01-requirements.md", content: "YWJj",
    }],
  });
});

test("Older portal backends cannot accept a new import", async () => {
  const ui = await portal({ backendVersion: 25 });
  assert.equal(ui.get("import-submit").disabled, true);
  await assert.rejects(ui.importInputs(), /Restart the portal runtime/);
});

const reuseMatch = { scenarioId: "finance-triage", title: "Finance triage", summary: "Grounded ticket routing.",
  industry: "Financial Services", available: true, manifestDigest: "a".repeat(64), metadataStatus: "needs-review",
  profileState: "current", fit: "Possible partial reuse", reasons: ["Routing / triage"],
  concerns: ["Different industry: adapt business rules."], evidence: {} };
const reusePreview = { scenarioId: reuseMatch.scenarioId, title: reuseMatch.title, manifestDigest: reuseMatch.manifestDigest,
  artifactsDigest: "b".repeat(64), brief: "## Finance source\n\nReview the routing design.",
  intake: { prompt: "Route finance support tickets.", industry: "Financial Services", businessUnits: ["finance"],
    agenticPattern: "ai-decides", services: ["foundry"], pillars: ["security"], domains: [] } };

async function reviewImportSource(ui) {
  ui.get("import-source").value = reusePreview.scenarioId;
  ui.get("import-source").listeners.change();
  await ui.get("import-preview").listeners.click();
}

test("A reviewed existing scenario can start an isolated scoping brief without a ZIP or folder", async () => {
  const ui = await portal({ sourcePreview: reusePreview });
  await reviewImportSource(ui);
  assert.equal(ui.get("import-target").hidden, false);
  assert.equal(ui.get("import-target-prompt").value, reusePreview.brief);
  assert.equal(ui.get("import-submit").textContent, "Adapt and open scenario chat");
  ui.get("import-target-slug").value = "new-retail-target";
  ui.get("import-target-prompt").value = "Adapt ticket routing to our retail support team.";
  await ui.importInputs();
  const saved = JSON.parse(ui.requests.find((entry) => entry.url === "/api/adapt").options.body);
  assert.deepEqual(saved, {
    ...reusePreview.intake, projectSlug: "new-retail-target", prompt: ui.get("import-target-prompt").value,
    intakeMode: "scope", reuseSource: {
      scenarioId: reusePreview.scenarioId, manifestDigest: reusePreview.manifestDigest,
      artifactsDigest: reusePreview.artifactsDigest,
    },
  });
  assert.equal(ui.requests.some((entry) => entry.url === "/api/import"), false);
  assert.deepEqual(JSON.parse(ui.requests.find((entry) => entry.url === "/api/handoff").options.body),
    { projectSlug: "new-retail-target", phase: "scoping" });
});

test("Source-only adaptation requires review, a distinct valid name and a nonempty bounded brief", async () => {
  const ui = await portal({ sourcePreview: reusePreview });
  await assert.rejects(ui.importInputs(), /Choose a ZIP or folder, or select and review/);
  ui.get("import-source").value = reusePreview.scenarioId;
  await assert.rejects(ui.importInputs(), /Review the selected source/);
  await reviewImportSource(ui);
  for (const slug of ["", "../outside", "Uppercase", "target--name", "target-", "a".repeat(41)]) {
    ui.get("import-target-slug").value = slug;
    await ui.importInputs();
    assert.equal(ui.get("import-target-slug")["aria-invalid"], "true");
    assert.equal(ui.get("import-target-slug-error").hidden, false);
    assert.match(ui.get("import-target-slug-error").textContent, /scenario name|lowercase letters/);
  }
  ui.get("import-target-slug").value = reusePreview.scenarioId;
  await ui.importInputs();
  assert.match(ui.get("import-target-slug-error").textContent, /different from the source/);
  ui.get("import-target-slug").value = "new-target";
  for (const prompt of [" ", "a".repeat(6001)]) {
    ui.get("import-target-prompt").value = prompt;
    await assert.rejects(ui.importInputs(), /1-6000 characters/);
  }
  ui.get("import-source").value = "different-source";
  ui.get("import-source").listeners.change();
  await assert.rejects(ui.importInputs(), /Review the selected source/);
  assert.equal(ui.requests.some((entry) => ["/api/adapt", "/api/scenarios", "/api/import", "/api/handoff"].includes(entry.url)
    && entry.options.method === "POST"), false);
});

test("A missing adaptation name shows an accessible inline error, not the page banner, and clears on correction", async () => {
  const ui = await portal({ sourcePreview: reusePreview });
  await reviewImportSource(ui);
  ui.get("import-form").listeners.submit({ preventDefault() {} });
  await new Promise(setImmediate);
  assert.equal(ui.get("error").hidden, true);
  assert.equal(ui.get("import-target-slug-error").hidden, false);
  assert.equal(ui.get("import-target-slug-error").textContent, "Enter a new scenario name.");
  assert.equal(ui.get("import-target-slug")["aria-invalid"], "true");
  assert.equal(ui.get("import-target-slug").focused, true);
  assert.equal(ui.get("import-target-slug").scrolled, true);
  assert.match(html, /id="import-target-slug"[^>]*aria-describedby="import-target-slug-help import-target-slug-error"/);
  assert.match(css, /input\[aria-invalid="true"\]\s*\{[^}]*border: 2px solid var\(--error\)/);
  assert.match(css, /\.field-error\s*\{[^}]*color: var\(--error\)/);
  assert.equal(ui.requests.some((entry) => ["/api/adapt", "/api/handoff"].includes(entry.url)), false);
  ui.get("import-target-slug").value = "Invalid Name";
  ui.get("import-target-slug").listeners.input();
  assert.equal(ui.get("import-target-slug-error").hidden, false);
  ui.get("import-target-slug").value = "corrected-target";
  ui.get("import-target-slug").listeners.input();
  assert.equal(ui.get("import-target-slug")["aria-invalid"], "false");
  assert.equal(ui.get("import-target-slug-error").hidden, true);
  ui.get("import-form").listeners.submit({ preventDefault() {} });
  await new Promise(setImmediate);
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/adapt").length, 1);
});

test("A changed source or existing target rejected on save never starts a chat and preserves the draft", async () => {
  for (const saveFailure of ["Source brief or artifacts changed. Reload the source.", "This scenario already exists."]) {
    const ui = await portal({ sourcePreview: reusePreview, saveFailure });
    await reviewImportSource(ui);
    ui.get("import-target-slug").value = "new-target";
    await assert.rejects(ui.importInputs(), { message: saveFailure });
    assert.equal(ui.get("import-target-slug").value, "new-target");
    assert.equal(ui.get("import-target-prompt").value, reusePreview.brief);
    assert.equal(ui.requests.some((entry) => entry.url === "/api/handoff"), false);
  }
});

test("Source review uses the original prompt when the refined brief is too long to edit", async () => {
  const ui = await portal({ sourcePreview: { ...reusePreview, brief: "a".repeat(6001) } });
  await reviewImportSource(ui);
  assert.equal(ui.get("import-target-prompt").value, reusePreview.intake.prompt);
});

test("A server without no-upload adaptation support asks for restart without saving or starting a chat", async () => {
  const ui = await portal({ sourcePreview: reusePreview, backendVersion: 29 });
  await reviewImportSource(ui);
  ui.get("import-target-slug").value = "new-target";
  await assert.rejects(ui.importInputs(), /Restart the portal runtime and refresh/);
  assert.equal(ui.requests.some((entry) => ["/api/adapt", "/api/scenarios", "/api/import", "/api/handoff"]
    .includes(entry.url) && entry.options.method === "POST"), false);
});

test("An upload with a reviewed source keeps using the imported target and scoping handoff", async () => {
  const ui = await portal({ sourcePreview: reusePreview });
  await reviewImportSource(ui);
  ui.get("import-zip").files = [{ name: "import-test.zip", size: 3, content: "YWJj" }];
  ui.get("import-zip").listeners.change();
  assert.equal(ui.get("import-target").hidden, true);
  assert.equal(ui.get("import-submit").textContent, "Import and open scenario chat");
  await ui.importInputs();
  const imported = JSON.parse(ui.requests.find((entry) => entry.url === "/api/import").options.body);
  assert.equal(imported.name, "import-test.zip");
  assert.equal(imported.reuseSource.scenarioId, reusePreview.scenarioId);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/scenarios" && entry.options.method === "POST"), false);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/adapt"), false);
  assert.deepEqual(JSON.parse(ui.requests.find((entry) => entry.url === "/api/handoff").options.body),
    { projectSlug: "import-test", phase: "scoping" });
});

function draft(ui) {
  ui.get("slug").value = "my-retail-target";
  ui.get("prompt").value = "Route retail support tickets with grounded document retrieval and human approval.";
  ui.checkChoice("industry", "Retail & Consumer Goods");
}

test("Local suggestions are opt-in source choices, not automatic AI calls or handoffs", async () => {
  const ui = await portal({ recommendations: { matches: [reuseMatch], errors: [] } });
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/reuse-recommendations").length, 0);
  draft(ui);
  await ui.suggest();
  assert.equal(ui.get("reuse-suggestions").hidden, false);
  assert.equal(ui.get("reuse-suggestion-cards").children.length, 1);
  assert.equal(ui.selectedSource(), null);
  assert.equal(ui.requests.filter((entry) => ["/api/scenarios", "/api/handoff", "/api/conversation/send"]
    .includes(entry.url) && entry.options.method === "POST").length, 0);
});

test("Review and accept a recommendation preserves every target field and forces scoping before copying", async () => {
  const ui = await portal({ recommendations: { matches: [reuseMatch], errors: [] }, sourcePreview: reusePreview });
  draft(ui);
  const prompt = ui.get("prompt").value;
  const pattern = ui.inputs("agenticPattern").find((input) => input.checked).value;
  await ui.suggest();
  ui.get("prompt").listeners.blur();
  ui.get("intake").listeners.change();
  const card = ui.get("reuse-suggestion-cards").children[0];
  await card.children[6].listeners.click();
  assert.equal(ui.selectedSource(), null);
  await card.children[7].children[1].listeners.click();
  assert.equal(ui.get("slug").value, "my-retail-target");
  assert.equal(ui.get("prompt").value, prompt);
  assert.equal(ui.inputs("industry").find((input) => input.checked).value, "Retail & Consumer Goods");
  assert.equal(ui.inputs("agenticPattern").find((input) => input.checked).value, pattern);
  assert.equal(ui.selectedSource().artifactsDigest, reusePreview.artifactsDigest);
  assert.equal(ui.get("create").textContent, "Refine adapted brief");
  ui.get("intake").listeners.submit({ preventDefault() {}, submitter: { id: "create" } });
  await new Promise(setImmediate);
  const saved = JSON.parse(ui.requests.find((entry) =>
    entry.url === "/api/scenarios" && entry.options.method === "POST").options.body);
  assert.equal(saved.prompt, prompt);
  assert.equal(saved.intakeMode, "scope");
  assert.equal(saved.reuseSource.scenarioId, reusePreview.scenarioId);
});

test("Suggestions disappear on editing and ignore out-of-date asynchronous results", async () => {
  let release;
  const wait = new Promise((resolve) => { release = resolve; });
  const ui = await portal({ recommendations: { matches: [reuseMatch], errors: [] }, recommendationWait: wait });
  draft(ui);
  const pending = ui.suggest();
  ui.get("prompt").value = "A completely different inventory replenishment and recipe management workflow.";
  ui.get("prompt").listeners.input();
  release();
  await pending;
  assert.equal(ui.get("reuse-suggestions").hidden, true);
  assert.equal(ui.get("reuse-suggestion-cards").children.length, 0);
  assert.equal(ui.selectedSource(), null);
});

test("Keep my original idea dismisses that input only, without clearing the draft", async () => {
  const ui = await portal({ recommendations: { matches: [reuseMatch], errors: [] } });
  draft(ui);
  const prompt = ui.get("prompt").value;
  await ui.suggest();
  ui.get("reuse-dismiss").listeners.click();
  await ui.suggest();
  assert.equal(ui.get("reuse-suggestions").hidden, true);
  assert.equal(ui.get("prompt").value, prompt);
  ui.get("prompt").value += " Include case escalation.";
  await ui.suggest();
  assert.equal(ui.get("reuse-suggestions").hidden, false);
  assert.equal(ui.selectedSource(), null);
});

test("Unavailable references remain inspiration-only and comparison failures never disable normal intake", async () => {
  const ui = await portal({ recommendations: { matches: [{ ...reuseMatch, available: false }], errors: [] } });
  draft(ui);
  await ui.suggest();
  const card = ui.get("reuse-suggestion-cards").children[0];
  assert.equal(card.children[6].disabled, true);
  assert.match(card.children[1].textContent, /Inspiration only/);
  const failed = await portal({ recommendationFailure: true });
  draft(failed);
  await failed.suggest();
  assert.match(failed.get("reuse-suggestions-status").textContent, /comparison unavailable.*still refine/i);
  assert.equal(failed.get("create").disabled, false);
  assert.equal(failed.get("refine").disabled, false);
});

test("No-match, vague inputs and manual existing mode do not produce distracting recommendation cards", async () => {
  const ui = await portal();
  draft(ui);
  await ui.suggest();
  assert.equal(ui.get("reuse-suggestions").hidden, true);
  ui.get("prompt").value = "An assistant";
  const before = ui.requests.length;
  await ui.suggest();
  assert.equal(ui.requests.length, before);
  ui.get("entry-existing").listeners.click();
  draft(ui);
  await ui.suggest();
  assert.equal(ui.requests.length, before);
});

test("Source metadata changes during review cannot attach a stale source", async () => {
  const ui = await portal({ recommendations: { matches: [reuseMatch], errors: [] },
    sourcePreview: { ...reusePreview, manifestDigest: "c".repeat(64) } });
  draft(ui);
  await ui.suggest();
  await ui.get("reuse-suggestion-cards").children[0].children[6].listeners.click();
  assert.equal(ui.selectedSource(), null);
  assert.match(ui.get("error").textContent, /metadata changed/);
});

test("Late source choice uses the reviewed brief fingerprint, not a rewritten original intake", async () => {
  const item = scenario("waiting_for_user");
  item.scoping = { available: true, canRespond: true, text: "## A retail target", fingerprint: "target-brief" };
  const ui = await portal({ items: [item], recommendations: { matches: [reuseMatch], errors: [] },
    sourcePreview: reusePreview });
  await ui.choose();
  await ui.compare();
  const card = ui.get("brief-reuse-cards").children[0];
  await card.children[6].listeners.click();
  await card.children[7].children[1].listeners.click();
  const request = ui.requests.find((entry) => entry.url === "/api/reuse-selection");
  const value = JSON.parse(request.options.body);
  assert.equal(value.projectSlug, "test-scenario");
  assert.equal(value.fingerprint, "target-brief");
  assert.equal(value.reuseSource.scenarioId, reuseMatch.scenarioId);
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/scenarios" && entry.options.method === "POST").length, 0);
});

test("A pending late source assessment disables confirmation but retains the existing modification controls", async () => {
  const item = scenario("waiting_for_user");
  item.scoping = { available: true, canRespond: true, canConfirm: false, text: "## Target brief", fingerprint: "brief",
    reuseSelection: { status: "pending-review", source: reusePreview } };
  const ui = await portal({ items: [item] });
  await ui.choose();
  assert.equal(ui.get("scoping-confirm").disabled, true);
  assert.equal(ui.get("scoping-modify").disabled, false);
  assert.match(ui.get("brief-reuse-status").textContent, /must assess.*revise/);
});

test("A source attached before intake save can also be explicitly cleared after refinement", async () => {
  const item = scenario("waiting_for_user");
  item.reuseSource = reusePreview;
  item.scoping = { available: true, canRespond: true, text: "## Adapted target", fingerprint: "adapted-brief" };
  const ui = await portal({ items: [item] });
  await ui.choose();
  assert.equal(ui.get("brief-reuse-clear").hidden, false);
  assert.match(ui.get("brief-reuse-status").textContent, /starts from finance-triage/);
  await ui.get("brief-reuse-clear").listeners.click();
  const request = ui.requests.find((entry) => entry.url === "/api/reuse-selection");
  assert.equal(JSON.parse(request.options.body).reuseSource, null);
});

test("A blocked adaptation can review a new source without claiming the brief is confirmed", async () => {
  const item = scenario("blocked");
  item.reuseSource = reusePreview;
  item.scoping = { available: true, canRespond: false, canSelectReuse: true, blockedReuseRecovery: true,
    text: "## Target brief", fingerprint: "blocked-brief", responseCurrent: true,
    response: { decision: "confirmed", continuation: { status: "dispatched" } } };
  const ui = await portal({ items: [item], recommendations: { matches: [reuseMatch], errors: [] },
    sourcePreview: reusePreview });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("brief-reuse-compare").disabled, false);
  assert.equal(ui.get("scoping-response").hidden, true);
  await ui.compare();
  const card = ui.get("brief-reuse-cards").children[0];
  await card.children[6].listeners.click();
  await card.children[7].children[1].listeners.click();
  const request = ui.requests.find((entry) => entry.url === "/api/reuse-selection");
  assert.equal(JSON.parse(request.options.body).fingerprint, "blocked-brief");
  assert.equal(ui.requests.some((entry) => entry.url === "/api/scoping-response"), false);
});

test("Recovery surfaces the previously selected source even outside the top recommendations", async () => {
  const item = scenario("blocked");
  item.reuseSource = reusePreview;
  item.scoping = { available: true, canRespond: false, canSelectReuse: true, blockedReuseRecovery: true,
    text: "## Target brief", fingerprint: "blocked-brief" };
  const ui = await portal({ items: [item], recommendations: { matches: [], errors: [] }, sourcePreview: reusePreview });
  ui.navigate("build");
  await ui.choose();
  await ui.compare();
  const card = ui.get("brief-reuse-cards").children[0];
  assert.equal(card.children[0].textContent, "Finance triage");
  await card.children[6].listeners.click();
  await card.children[7].children[1].listeners.click();
  assert.equal(JSON.parse(ui.requests.find((entry) => entry.url === "/api/reuse-selection").options.body)
    .reuseSource.scenarioId, "finance-triage");
});

test("Recovery explains when the original source is unavailable and retains the fresh-build option", async () => {
  const item = scenario("blocked");
  item.reuseSource = reusePreview;
  item.scoping = { available: true, canRespond: false, canSelectReuse: true, blockedReuseRecovery: true,
    text: "## Target brief", fingerprint: "blocked-brief" };
  const ui = await portal({ items: [item], recommendations: { matches: [], errors: [] }, sourceFailure: true });
  ui.navigate("build");
  await ui.choose();
  await ui.compare();
  assert.match(ui.get("brief-reuse-status").textContent, /previous source is unavailable/);
  await ui.refresh();
  assert.match(ui.get("brief-reuse-status").textContent, /previous source is unavailable/);
  assert.equal(ui.get("brief-reuse-clear").disabled, false);
});

test("Older live backends keep existing intake working and explain the optional discovery restart", async () => {
  const ui = await portal({ backendVersion: 21 });
  draft(ui);
  await ui.suggest();
  assert.equal(ui.get("create").disabled, false);
  assert.match(ui.get("prompt-help").textContent, /Restart the portal runtime/);
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/reuse-recommendations").length, 0);
});

test("Conversation feedback adds a history without replacing milestones, summaries or native chat actions", async () => {
  const item = scenario("running");
  const ui = await portal({ items: [item], conversation: { canSend: true, messages: [
    { id: "one", role: "agent", stage: "application", status: "running",
      text: "Building application routes.", updatedAtUtc: "2026-10-29T20:00:00Z" },
    { id: "two", role: "agent", stage: "application", status: "running",
      text: "<script>Not executable</script>", updatedAtUtc: "2026-10-29T20:01:00Z" },
  ] } });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("conversation").hidden, false);
  assert.equal(ui.get("conversation-messages").children.length, 2);
  assert.equal(ui.get("conversation-messages").children[1].children[1].textContent, "<script>Not executable</script>");
  assert.equal(ui.get("summary").textContent, item.progress.summary);
  assert.equal(ui.get("open-agent").hidden, false);
  assert.ok(ui.requests.some((request) => request.url.startsWith("/api/files?")));
  const writes = ui.requests.filter((request) => request.options.method === "POST"
    && request.url !== "/api/prerequisites/plan");
  assert.equal(writes.length, 0, "Reading conversation history must never dispatch agent work");
});

test("Conversation is a responsive right-hand aside outside the main scenario content", () => {
  assert.match(html, /<\/main>\s*<aside id="conversation"/);
  assert.match(css, /@media \(min-width: 1200px\)/);
  assert.match(css, /\.workspace:has\(#conversation:not\(\[hidden\]\)\)/);
  assert.match(css, /grid-template-columns: 200px minmax\(0, 1fr\) minmax\(320px, 380px\)/);
  assert.match(css, /#conversation \{ grid-column: 3; position: sticky; top: 20px/);
  assert.match(css, /max-height: calc\(100dvh - 40px\)/);
});

test("The VS Code permission reminder follows the selected workflow without dispatching work", async () => {
  const ui = await portal({ items: [scenario("handed_off")] });
  assert.equal(ui.get("editor-permissions").hidden, true);
  ui.navigate("build");
  assert.equal(ui.get("editor-permissions").hidden, true);
  await ui.choose();
  assert.equal(ui.get("editor-permissions").hidden, false);
  assert.match(ui.get("next-action").textContent, /pending tool approvals/);
  await ui.refresh();
  assert.equal(ui.get("editor-permissions").hidden, false);
  for (const view of ["system", "create", "hack"]) {
    ui.navigate(view);
    assert.equal(ui.get("editor-permissions").hidden, true, view);
  }
  assert.equal(ui.requests.some((entry) => ["/api/handoff", "/api/chat-open", "/api/conversation/send"]
    .includes(entry.url)), false);
});

test("Review permissions opens only the existing scenario or composition chat without sending a message", async () => {
  for (const phase of ["scenario", "composition"]) {
    const item = phase === "scenario" ? scenario("running") : scenario("approved", { canCompose: true });
    const ui = await portal({ items: [item] });
    ui.navigate(phase === "scenario" ? "build" : "hack");
    await ui.choose();
    assert.equal(ui.get("editor-permissions").hidden, false);
    await ui.get("permissions-open-chat").listeners.click();
    const opens = ui.requests.filter((entry) => entry.url === "/api/chat-open");
    assert.equal(opens.length, 1);
    assert.deepEqual(JSON.parse(opens[0].options.body), { projectSlug: "test-scenario", phase });
    assert.equal(ui.requests.some((entry) => ["/api/handoff", "/api/conversation/send"].includes(entry.url)), false);
  }
});

test("Large new/existing choices expose reuse without discarding the intake or dispatching work", async () => {
  const ui = await portal();
  assert.match(html, /id="entry-new"[^>]*aria-pressed="true"/);
  assert.match(html, /id="entry-existing"/);
  assert.match(html, /<section id="reuse-panel"[^>]*hidden/);
  assert.doesNotMatch(html, /<details id="reuse-panel"/);
  ui.get("prompt").value = "Keep this customer idea.";
  ui.get("slug").value = "my-new-scenario";
  const before = ui.requests.length;
  ui.get("entry-existing").listeners.click();
  assert.equal(ui.get("reuse-panel").hidden, false);
  assert.equal(ui.get("entry-existing")["aria-pressed"], "true");
  assert.equal(ui.get("entry-existing")["aria-expanded"], "true");
  assert.equal(ui.get("entry-new")["aria-pressed"], "false");
  ui.get("entry-new").listeners.click();
  assert.equal(ui.get("reuse-panel").hidden, true);
  assert.equal(ui.get("entry-new")["aria-pressed"], "true");
  assert.equal(ui.get("prompt").value, "Keep this customer idea.");
  assert.equal(ui.get("slug").value, "my-new-scenario");
  assert.equal(ui.requests.length, before);
});

test("Existing entry cannot silently submit as a new scenario without loading its source", async () => {
  const ui = await portal();
  ui.get("entry-existing").listeners.click();
  ui.get("slug").value = "adapted-scenario";
  ui.checkChoice("industry", "Manufacturing & Mobility");
  ui.get("prompt").value = "A revised scope.";
  ui.get("intake").listeners.submit({ preventDefault() {}, submitter: { id: "create" } });
  await new Promise(setImmediate);
  assert.match(ui.get("error").textContent, /Choose a source scenario.*Modify brief from source/);
  assert.equal(ui.requests.some((request) => request.url === "/api/scenarios"
    && request.options.method === "POST"), false);
  ui.get("reuse-clear").listeners.click();
  assert.equal(ui.get("reuse-panel").hidden, true);
  assert.equal(ui.get("entry-new")["aria-pressed"], "true");
});

test("Portal replies dispatch explicitly to the current phase and clear only acknowledged input", async () => {
  const ui = await portal({ items: [scenario("running")] });
  ui.navigate("build");
  await ui.choose();
  ui.get("conversation-input").value = "Use supplier records.";
  ui.get("conversation-input").listeners.input();
  assert.equal(ui.get("conversation-send").disabled, false);
  await ui.sendMessage();
  const request = ui.requests.find((value) => value.url === "/api/conversation/send");
  const data = JSON.parse(request.options.body);
  assert.equal(data.projectSlug, "test-scenario");
  assert.equal(data.phase, "scenario");
  assert.equal(data.text, "Use supplier records.");
  assert.match(data.requestId, /^[a-f0-9]{32}$/);
  assert.equal(ui.get("conversation-input").value, "");
  assert.equal(ui.get("conversation-send").disabled, true);
});

async function confirmRecovery(ui) {
  ui.get("recover-scenario").listeners.click();
  assert.equal(ui.get("recovery-dialog").open, true);
  ui.get("recovery-confirmation").value = ui.get("recovery-name").textContent;
  ui.get("recovery-confirmation").listeners.input();
  assert.equal(ui.get("recovery-confirm").disabled, false);
  await ui.recoverScenario();
}

test("Recovery explicitly requests diagnosis in the existing chat without overwriting a draft", async () => {
  const item = scenario("blocked");
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  ui.get("conversation-input").value = "My unsent question";
  ui.get("conversation-input").listeners.input();
  assert.equal(ui.get("recover-scenario").disabled, false);
  await confirmRecovery(ui);
  const request = ui.requests.find((entry) => entry.url === "/api/conversation/send");
  const body = JSON.parse(request.options.body);
  assert.equal(body.projectSlug, "test-scenario");
  assert.equal(body.phase, "scenario");
  assert.match(body.text, /last verified work/);
  assert.match(body.text, /fresh brief confirmation/);
  assert.match(body.text, /grants no new Azure/);
  assert.match(body.text, /user typed the exact scenario name test-scenario/);
  assert.equal(ui.get("conversation-input").value, "My unsent question");
  assert.equal(ui.get("recover-scenario").disabled, true);
  await ui.recoverScenario();
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/conversation/send").length, 1);
  item.progress.updatedAtUtc = new Date(Date.now() + 10000).toISOString();
  await ui.refresh();
  assert.equal(ui.get("recover-scenario").disabled, false);
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/conversation/send").length, 1);
});

test("Recovery confirmation requires the exact name and cancellation never sends", async () => {
  const ui = await portal({ items: [scenario("blocked")] });
  ui.navigate("build");
  await ui.choose();
  ui.get("recover-scenario").listeners.click();
  assert.equal(ui.get("recovery-name").textContent, "test-scenario");
  assert.equal(ui.get("recovery-confirm").disabled, true);
  ui.get("recovery-confirmation").value = "Test-scenario";
  ui.get("recovery-confirmation").listeners.input();
  assert.equal(ui.get("recovery-confirm").disabled, true);
  await ui.recoverScenario();
  ui.get("recovery-cancel").listeners.click();
  ui.get("recovery-confirmation").value = "test-scenario";
  await ui.recoverScenario();
  assert.equal(ui.requests.some((entry) => entry.url === "/api/conversation/send"), false);
  await confirmRecovery(ui);
  assert.equal(ui.get("recovery-dialog").open, false);
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/conversation/send").length, 1);
});

test("Recovery confirmation stays invalid after a selection, report or chat change", async () => {
  for (const change of ["selection", "status", "report", "chat"]) {
    const item = scenario("blocked");
    const conversation = { messages: [], canSend: true };
    const other = { ...scenario("blocked"), projectSlug: "other-scenario" };
    const ui = await portal({ items: [item, other], conversation });
    ui.navigate("build");
    await ui.choose();
    ui.get("recover-scenario").listeners.click();
    ui.get("recovery-confirmation").value = "test-scenario";
    ui.get("recovery-confirmation").listeners.input();
    if (change === "selection") {
      ui.get("active-project").value = "other-scenario";
      await ui.get("active-project").listeners.change();
    } else {
      if (change === "status") item.progress.status = "failed";
      else if (change === "report") item.progress.updatedAtUtc = new Date(Date.now() + 10000).toISOString();
      else conversation.canSend = false;
      await ui.refresh();
    }
    assert.equal(ui.get("recovery-confirm").disabled, true, change);
    assert.equal(ui.get("recovery-confirm-error").hidden, false, change);
    if (change === "selection") await ui.choose();
    else {
      if (change === "status") item.progress.status = "blocked";
      if (change === "chat") conversation.canSend = true;
      await ui.refresh();
    }
    assert.equal(ui.get("recovery-confirm").disabled, true, `${change} restored`);
    await ui.recoverScenario();
    assert.equal(ui.requests.some((entry) => entry.url === "/api/conversation/send"), false, change);
  }
});

test("A portal chat recovery request opens confirmation and clears the command only after dispatch", async () => {
  const ui = await portal({ items: [scenario("blocked")] });
  ui.navigate("build");
  await ui.choose();
  ui.get("conversation-input").value = "recover the selected scenario";
  ui.get("conversation-input").listeners.input();
  await ui.sendMessage();
  assert.equal(ui.get("recovery-dialog").open, true);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/conversation/send"), false);
  ui.get("recovery-cancel").listeners.click();
  assert.equal(ui.get("conversation-input").value, "recover the selected scenario");
  await ui.sendMessage();
  ui.get("recovery-confirmation").value = "test-scenario";
  ui.get("recovery-confirmation").listeners.input();
  await ui.recoverScenario();
  assert.equal(ui.get("conversation-input").value, "");
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/conversation/send").length, 1);
});

test("Recovery appears beside delete only for scenarios needing attention", async () => {
  const item = scenario("running");
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  for (const status of ["running", "in_progress", "waiting_for_user", "saved", "completed"]) {
    item.progress.status = status;
    await ui.refresh();
    assert.equal(ui.get("recover-scenario").hidden, true, status);
    assert.equal(ui.get("recovery-help").hidden, true, status);
    assert.equal(ui.get("recovery-status").hidden, true, status);
  }
  for (const status of ["blocked", "failed"]) {
    item.progress.status = status;
    await ui.refresh();
    assert.equal(ui.get("recover-scenario").hidden, false, status);
    assert.equal(ui.get("recovery-help").hidden, false, status);
    assert.equal(ui.get("recovery-status").hidden, false, status);
  }
  item.progress.status = "waiting_for_user";
  item.scoping = { canRespond: true, responseCurrent: true,
    response: { continuation: { status: "failed" } } };
  await ui.refresh();
  assert.equal(ui.get("recover-scenario").hidden, false);
  assert.match(html, /class="actions scenario-controls">[\s\S]*?id="recover-scenario"[\s\S]*?id="delete-scenario"/);
  assert.match(css, /\.recovery\s*\{[^}]*background:\s*#9c4600/);
});

test("Uncertain recovery delivery cannot be resent, but a proven failure can retry with the same ID", async () => {
  for (const status of ["unknown", "failed"]) {
    const ui = await portal({ items: [scenario("failed")], messageStatus: status });
    ui.navigate("build");
    await ui.choose();
    await confirmRecovery(ui);
    assert.equal(ui.get("recover-scenario").disabled, status === "unknown");
    if (status === "failed") await confirmRecovery(ui);
    else {
      ui.get("conversation-input").value = "recover this scenario";
      await ui.sendMessage();
      assert.equal(ui.get("conversation-error").hidden, false);
    }
    const sent = ui.requests.filter((entry) => entry.url === "/api/conversation/send")
      .map((entry) => JSON.parse(entry.options.body));
    assert.equal(sent.length, status === "unknown" ? 1 : 2);
    if (sent.length === 2) assert.equal(sent[0].requestId, sent[1].requestId);
  }
});

test("Unrecognized recovery receipts and HTTP errors leave delivery uncertain", async () => {
  for (const options of [{ messageStatus: "unexpected" }, { messageHttpStatus: 400 }]) {
    const ui = await portal({ items: [scenario("blocked")], ...options });
    ui.navigate("build");
    await ui.choose();
    await confirmRecovery(ui);
    assert.equal(ui.get("recover-scenario").disabled, true);
    assert.match(ui.get("recovery-status").textContent, /uncertain/);
    assert.equal(ui.requests.filter((entry) => entry.url === "/api/conversation/send").length, 1);
  }
});

test("A failed legacy recovery gets a new confirmed message rather than reusing its old request ID", async () => {
  const conversation = { messages: [], canSend: true };
  const ui = await portal({ items: [scenario("blocked")], conversation });
  ui.navigate("build");
  await ui.choose();
  conversation.messages.push({ id: "a".repeat(32), role: "user", text: ui.legacyRecoveryText(),
    status: "failed", updatedAtUtc: new Date(Date.now() + 10000).toISOString() });
  await ui.refresh();
  await confirmRecovery(ui);
  const sent = JSON.parse(ui.requests.find((entry) => entry.url === "/api/conversation/send").options.body);
  assert.notEqual(sent.requestId, "a".repeat(32));
  assert.match(sent.text, /user typed the exact scenario name test-scenario/);
});

test("Recovery requires an existing chat and a compatible backend", async () => {
  for (const options of [{ conversation: { messages: [], canSend: false } }, { backendVersion: 28 }]) {
    const ui = await portal({ items: [scenario("blocked")], ...options });
    ui.navigate("build");
    await ui.choose();
    assert.equal(ui.get("recover-scenario").disabled, true);
    await ui.recoverScenario();
    assert.equal(ui.requests.some((entry) => entry.url === "/api/conversation/send"), false);
  }
});

test("Unknown delivery retains the draft and request ID so explicit retries cannot duplicate a message", async () => {
  const ui = await portal({ items: [scenario("running")], messageStatus: "unknown" });
  ui.navigate("build");
  await ui.choose();
  ui.get("conversation-input").value = "Which checks failed?";
  ui.get("conversation-input").listeners.input();
  await ui.sendMessage();
  await ui.sendMessage();
  const sends = ui.requests.filter((value) => value.url === "/api/conversation/send")
    .map((value) => JSON.parse(value.options.body));
  assert.equal(sends.length, 2);
  assert.equal(sends[0].requestId, sends[1].requestId);
  assert.equal(ui.get("conversation-input").value, "Which checks failed?");
  assert.equal(ui.get("conversation-error").hidden, false);
  assert.match(ui.get("conversation-error").textContent, /uncertain/);
});

test("Conversation drafts and visibility stay scoped to the selected scenario and workflow phase", async () => {
  const first = scenario("running");
  const second = { ...scenario("running"), projectSlug: "other-scenario" };
  const ui = await portal({ items: [first, second] });
  ui.navigate("build");
  await ui.choose();
  ui.get("conversation-input").value = "First scenario only.";
  ui.get("conversation-input").listeners.input();
  ui.get("active-project").value = "other-scenario";
  await ui.get("active-project").listeners.change();
  assert.equal(ui.get("conversation-input").value, "");
  await ui.choose();
  assert.equal(ui.get("conversation-input").value, "First scenario only.");
  for (const view of ["create", "system", "hack"]) {
    ui.navigate(view);
    assert.equal(ui.get("conversation").hidden, true);
  }
  assert.equal(ui.requests.filter((value) => value.url === "/api/conversation/send").length, 0);
});

test("A conversation without an existing agent session cannot send or start an agent implicitly", async () => {
  const ui = await portal({ items: [scenario("saved")], conversation: { canSend: false, messages: [] } });
  ui.navigate("build");
  await ui.choose();
  ui.get("conversation-input").value = "Continue.";
  ui.get("conversation-input").listeners.input();
  await ui.sendMessage();
  assert.equal(ui.get("conversation-send").disabled, true);
  assert.equal(ui.requests.filter((value) => value.options.method === "POST"
    && value.url !== "/api/prerequisites/plan").length, 0);
});

test("Delete scenario requires the exact name and stopped-work acknowledgement", async () => {
  const ui = await portal({ items: [scenario("saved")] });
  ui.navigate("build");
  await ui.choose();
  ui.get("delete-scenario").listeners.click();
  assert.equal(ui.get("delete-dialog").open, true);
  assert.equal(ui.get("delete-name").textContent, "test-scenario");
  ui.get("delete-confirmation").value = "Test-scenario";
  ui.get("delete-confirmation").listeners.input();
  ui.get("delete-stopped").checked = true;
  ui.get("delete-stopped").listeners.change();
  assert.equal(ui.get("delete-confirm").disabled, true);
  await ui.deleteScenario();
  assert.equal(ui.requests.some((request) => request.url === "/api/scenarios/delete"), false);
  ui.get("delete-confirmation").value = "test-scenario";
  ui.get("delete-confirmation").listeners.input();
  assert.equal(ui.get("delete-confirm").disabled, false);
  await ui.deleteScenario();
  const request = ui.requests.find((value) => value.url === "/api/scenarios/delete");
  assert.deepEqual(JSON.parse(request.options.body), {
    projectSlug: "test-scenario", confirmation: "test-scenario", workStopped: true,
  });
  assert.equal(ui.get("delete-dialog").open, false);
  assert.equal(ui.get("scenario").hidden, true);
});

test("A chat deletion request opens the same confirmation without messaging the agent", async () => {
  const ui = await portal({ items: [scenario("saved")], conversation: { canSend: false, messages: [] } });
  ui.navigate("build");
  await ui.choose();
  ui.get("conversation-input").value = "delete the selected scenario";
  ui.get("conversation-input").listeners.input();
  assert.equal(ui.get("conversation-send").disabled, false);
  await ui.sendMessage();
  assert.equal(ui.get("delete-dialog").open, true);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"
    || request.url === "/api/scenarios/delete"), false);
  ui.get("delete-cancel").listeners.click();
  assert.equal(ui.get("delete-dialog").open, false);
});

test("Four workflow views preserve the brief and selection without triggering execution", async () => {
  const ui = await portal({ items: [scenario("running")] });
  assert.equal(ui.get("view-create").hidden, false);
  assert.equal(ui.get("view-build").hidden, true);
  assert.equal(ui.get("project-switch").hidden, true);
  ui.get("prompt").value = "Customer story in progress";
  ui.navigate("build");
  await ui.choose();
  const requestCount = ui.requests.length;
  for (const view of ["hack", "system", "create", "build"]) {
    ui.navigate(view);
    for (const name of ["create", "build", "hack", "system"]) {
      assert.equal(ui.get(`view-${name}`).hidden, name !== view);
      assert.equal(ui.get(`nav-${name}`)["aria-current"], name === view ? "page" : "false");
    }
    assert.equal(ui.get("active-project").value, view === "hack" ? "" : "test-scenario");
    assert.equal(ui.get("project-switch").hidden, !["build", "hack"].includes(view));
    assert.equal(ui.get("prompt").value, "Customer story in progress");
    assert.equal(ui.location.hash, `#${view}`);
  }
  assert.equal(ui.requests.length, requestCount);
  assert.equal(ui.get("open-composition").hidden, true);
  assert.equal(ui.get("export-actions").hidden, true);
  assert.equal(ui.get("hack-detail").hidden, true);
  assert.equal(ui.get("hack-empty").hidden, false);
});

test("Hash navigation restores views and supports browser back/forward", async () => {
  const ui = await portal({ hash: "#system" });
  assert.equal(ui.get("view-system").hidden, false);
  ui.location.hash = "#hack";
  ui.listeners.hashchange();
  assert.equal(ui.get("view-hack").hidden, false);
  assert.equal(ui.get("hack-title-heading").focused, true);
  ui.location.hash = "#system";
  ui.listeners.hashchange();
  assert.equal(ui.get("view-system").hidden, false);
  ui.location.hash = "#not-a-view";
  ui.listeners.hashchange();
  assert.equal(ui.get("view-create").hidden, false);
});

test("Working scenario selector updates both workflow views and can clear selection", async () => {
  const ui = await portal({ items: [scenario("approved", { canCompose: true })] });
  ui.navigate("hack");
  ui.get("active-project").value = "test-scenario";
  await ui.get("active-project").listeners.change();
  assert.equal(ui.get("hack-detail").hidden, false);
  assert.equal(ui.get("hack-project-title").textContent, "Test scenario");
  assert.equal(ui.get("scenario").hidden, false);
  ui.get("active-project").value = "";
  await ui.get("active-project").listeners.change();
  assert.equal(ui.get("hack-detail").hidden, true);
  assert.equal(ui.get("hack-empty").hidden, true);
  assert.equal(ui.get("hack-select").hidden, false);
  assert.equal(ui.get("scenario").hidden, true);
});

test("Create hack offers ZIP exports and native package browsing instead of detailed file inventories", async () => {
  const item = scenario("completed", { canExport: true });
  item.packageFolder = "C:\\azd-projects\\test-scenario\\packages";
  const ui = await portal({ items: [item], fileText: "# Reference guide",
    files: [{ audience: "reference", path: "reference.md" },
      { audience: "learner", path: "learner.md" }, { audience: "coach", path: "coach.md" }] });
  await ui.choose();
  assert.equal(ui.get("files").children.length, 1);
  assert.equal(ui.get("files").children[0].children[1].textContent, "reference.md");
  assert.doesNotMatch(html, /id="hack-files"/);
  assert.equal(ui.get("package-folder-actions").hidden, false);
  assert.equal(ui.get("package-folder-path").textContent, item.packageFolder);
  ui.navigate("hack");
  assert.equal(ui.requests.some((entry) => entry.url === "/api/open-package-folder"), false);
  await ui.get("open-package-folder").listeners.click();
  const request = ui.requests.find((entry) => entry.url === "/api/open-package-folder");
  assert.deepEqual(JSON.parse(request.options.body), { projectSlug: "test-scenario" });
  assert.equal(ui.get("package-folder-status").textContent, "Opened package folder.");
  ui.navigate("system");
  assert.equal(ui.get("preview").hidden, true);
  ui.navigate("hack");
  assert.equal(ui.get("export-actions").hidden, false);
  ui.navigate("system");
  await ui.get("files").children[0].children[1].listeners.click();
  assert.equal(ui.get("preview").hidden, false);
  assert.equal(ui.get("preview-title").textContent, "reference.md");
  assert.equal(ui.get("preview").scrolled, true);
  ui.navigate("system");
  assert.equal(ui.get("preview").hidden, true);
});

test("Portal uses editor-neutral actions and explicit light/dark styling", () => {
  assert.match(html, /id="create" type="submit" disabled>Start building</);
  assert.match(html, /id="open-agent" type="button" hidden>Open scenario chat</);
  assert.match(html, /Create hack materials/);
  const outsidePermissionGuidance = html.replace(/<section id="editor-permissions"[\s\S]*?<\/section>/, "");
  assert.doesNotMatch(outsidePermissionGuidance, /VS\s*Code/i);
  for (const value of ["system", "light", "dark"]) assert.match(html, new RegExp(`value="${value}"`));
  assert.match(css, /:root\[data-theme="dark"\]/);
  assert.match(css, /:root:not\(\[data-theme="light"\]\)/);
  assert.match(css, /\[hidden\]\s*\{\s*display:\s*none\s*!important;/);
});

test("Milestone checklist visibly preserves completion, pending work, timestamps and limitations", async () => {
  const item = scenario("approved", { canCompose: true });
  item.stages = [
    { id: "bicep", label: "Bicep infrastructure", status: "completed", summary: "Build passed",
      updatedAtUtc: "2026-10-25T00:00:00Z" },
    { id: "live-validation", label: "Live runtime validation", status: "completed",
      summary: "Functional pass; load target unmet" },
    { id: "review", label: "Scenario suitability approval", status: "completed", summary: "User approved" },
    { id: "hack-content", label: "Hack challenges", status: "not_reported", summary: "No completion report recorded." },
  ];
  const ui = await portal({ items: [item] });
  await ui.choose();
  assert.equal(ui.get("scenario-status").textContent, "Scenario approved");
  assert.equal(ui.get("stage-count").textContent, "3 of 3 milestones completed");
  const cards = ui.get("stage-history").children;
  assert.equal(cards.length, 3);
  assert.equal(cards[0].children[0].className, "milestone-icon");
  assert.equal(cards[0].children[0]["aria-hidden"], "true");
  assert.equal(cards[0].children[1].textContent, "Bicep infrastructure");
  assert.equal(cards[0].children[2].textContent, "Completed");
  assert.match(cards[0].children[4].textContent, /Reported:/);
  assert.equal(cards[1].children[3].textContent, "Functional pass; load target unmet");
  const hackRows = ui.get("hack-stage-history").children;
  assert.equal(hackRows.length, 1);
  assert.equal(hackRows[0].children[1].textContent, "Hack challenges");
  assert.equal(hackRows[0].children[2].textContent, "Not started / unreported");
  assert.equal(hackRows[0].dataset.status, "not_reported");
  assert.equal(ui.get("hack-stage-count").textContent, "0 of 1 milestones completed");
  ui.navigate("hack");
  assert.equal(ui.get("view-hack").hidden, false);
  await ui.refresh();
  assert.equal(ui.get("stage-history").children.length, 3);
  assert.equal(ui.get("hack-stage-history").children.length, 1);
  const section = html.slice(html.indexOf('aria-labelledby="stage-history-title"'), html.indexOf('id="next-action"'));
  assert.match(section, /id="stage-history"/);
  assert.doesNotMatch(section, /<details| hidden/);
});

test("Agent-reported steps follow the reference workflow order", async () => {
  const item = scenario("running");
  item.progress.steps = {
    application: { status: "running", summary: "Scaffolding the application" },
    bicep: { status: "running", summary: "Generating infrastructure" },
    diagrams: { status: "completed", summary: "Diagrams generated" },
    architecture: { status: "completed", summary: "Architecture recorded" },
  };
  const ui = await portal({ items: [item] });
  await ui.choose();
  assert.deepEqual(
    [...ui.get("steps").children].map((row) => row.textContent.split(":")[0]),
    ["architecture", "diagrams", "bicep", "application"],
  );
});

test("All hack milestones and counts belong to Create hack, not the reference list", async () => {
  const item = scenario("approved", { canCompose: true });
  item.stages = ["requirements", "review", "hack-content", "hack-starter", "hack-coach", "hack-validation"]
    .map((id, index) => ({ id, label: id, status: index < 3 ? "completed" : "running", summary: id }));
  item.progress.steps = { requirements: { status: "completed", summary: "Story done" },
    "hack-content": { status: "completed", summary: "Challenges done" } };
  const ui = await portal({ items: [item] });
  await ui.choose();
  assert.equal(ui.get("stage-history").children.length, 2);
  assert.equal(ui.get("hack-stage-history").children.length, 4);
  assert.equal(ui.get("stage-count").textContent, "2 of 2 milestones completed");
  assert.equal(ui.get("hack-stage-count").textContent, "1 of 4 milestones completed");
  assert.equal(ui.get("steps").children.length, 1);
  for (const row of ui.get("stage-history").children) assert.doesNotMatch(row.children[1].textContent, /^hack-/);
  for (const row of ui.get("hack-stage-history").children) assert.match(row.children[1].textContent, /^hack-/);
  assert.ok(html.indexOf('id="hack-stage-history"') > html.indexOf('id="view-hack"'));
});

test("Milestone status icons retain text labels and respect reduced motion", async () => {
  const item = scenario("running");
  item.stages = ["running", "not_reported", "blocked", "failed", "waiting_for_user", "available"].map((status) => ({
    id: status, label: status, status, summary: "Recorded stage detail",
  }));
  const ui = await portal({ items: [item] });
  await ui.choose();
  const rows = ui.get("stage-history").children;
  assert.equal(rows[0].children[2].textContent, "Running");
  assert.equal(rows[1].children[0].textContent, "");
  assert.equal(rows[2].children[0].textContent, "!");
  assert.equal(rows[3].children[2].textContent, "Failed");
  assert.equal(rows[4].children[0].textContent, "?");
  assert.equal(rows[5].children[2].textContent, "Artifacts available");
  for (const row of rows) assert.equal(row.children[0]["aria-hidden"], "true");
  assert.match(css, /prefers-reduced-motion:\s*reduce/);
  assert.match(css, /data-status="completed"\] \.milestone-icon\s*\{[^}]*background:\s*#217346/);
  assert.match(css, /\.stage-history\s*\{[^}]*list-style:\s*none/);
  assert.doesNotMatch(css, /\.stage-history\s*\{[^}]*grid-template-columns/);
});

test("System follows OS changes until an explicit choice and can be restored", async () => {
  const ui = await portal({ dark: true });
  assert.equal(ui.theme(), "dark");
  assert.equal(ui.get("theme").value, "system");
  ui.system.matches = false;
  ui.system.change();
  assert.equal(ui.theme(), "light");
  ui.change("dark");
  assert.equal(ui.theme(), "dark");
  assert.equal(ui.storage.get("fbcbuilder-theme"), "dark");
  ui.system.change();
  assert.equal(ui.theme(), "dark");
  ui.change("system");
  assert.equal(ui.storage.has("fbcbuilder-theme"), false);
  assert.equal(ui.theme(), "light");
});

test("Light and dark choices survive reloads and synchronize between tabs", async () => {
  for (const saved of ["light", "dark"]) {
    const ui = await portal({ saved, dark: saved === "light" });
    assert.equal(ui.theme(), saved);
    assert.equal(ui.get("theme").value, saved);
    ui.storage.set("fbcbuilder-theme", saved === "dark" ? "light" : "dark");
    ui.listeners.storage({ key: "unrelated" });
    assert.equal(ui.theme(), saved);
    ui.listeners.storage({ key: "fbcbuilder-theme" });
    assert.notEqual(ui.theme(), saved);
    ui.storage.clear();
    ui.listeners.storage({ key: null });
    assert.equal(ui.get("theme").value, "system");
  }
});

test("Invalid saved appearance is reported and falls back to the system", async () => {
  const ui = await portal({ saved: "invalid", dark: true });
  assert.equal(ui.theme(), "dark");
  assert.equal(ui.get("theme").value, "system");
  assert.equal(ui.warnings.length, 1);
});

test("Blocked or full browser storage leaves appearance usable and displays a notice", async () => {
  for (const name of ["SecurityError", "QuotaExceededError"]) {
    const ui = await portal({ storageError: { name } });
    ui.change("dark");
    assert.equal(ui.theme(), "dark");
    assert.equal(ui.get("theme-notice").hidden, false);
    assert.match(ui.get("theme-notice").textContent, /this tab only/);
    assert.equal(ui.get("error").hidden, true);
  }
});

test("Start building still saves the brief and explicitly hands off the scenario", async () => {
  const ui = await portal();
  ui.get("slug").value = "test-scenario";
  ui.checkChoice("industry", "Manufacturing & Mobility");
  ui.get("prompt").value = "Build a scenario.";
  ui.get("intake").listeners.submit({ preventDefault() {} });
  await new Promise(setImmediate);
  const saved = ui.requests.find((item) => item.url === "/api/scenarios" && item.options.method === "POST");
  assert.equal(JSON.parse(saved.options.body).projectSlug, "test-scenario");
  assert.equal(JSON.parse(saved.options.body).agenticPattern, "ai-decides");
  assert.equal(JSON.parse(saved.options.body).intakeMode, "build");
  const handoff = ui.requests.find((item) => item.url === "/api/handoff");
  assert.deepEqual(JSON.parse(handoff.options.body), { projectSlug: "test-scenario", phase: "scenario" });
  assert.equal(ui.get("handoff-status").textContent, "Brief sent.");
  assert.equal(ui.get("create").disabled, false);
  assert.equal(ui.get("error").hidden, true);
});

test("Refine with AI saves the same selections but requests scoping only, never a build", async () => {
  const ui = await portal();
  ui.get("slug").value = "test-scenario";
  ui.checkChoice("industry", "Manufacturing & Mobility");
  ui.checkChoice("agenticPattern", "human-in-the-loop");
  ui.get("prompt").value = "Help a fictional factory handle ambiguous quality incidents.";
  ui.get("intake").listeners.submit({ preventDefault() {}, submitter: { id: "refine" } });
  assert.equal(ui.get("refine").disabled, true);
  assert.equal(ui.get("create").disabled, true);
  await new Promise(setImmediate);
  const saved = ui.requests.find((item) => item.url === "/api/scenarios" && item.options.method === "POST");
  const brief = JSON.parse(saved.options.body);
  assert.equal(brief.intakeMode, "scope");
  assert.equal(brief.prompt, ui.get("prompt").value);
  assert.equal(brief.agenticPattern, "human-in-the-loop");
  const launches = ui.requests.filter((item) => item.url === "/api/handoff");
  assert.equal(launches.length, 1);
  assert.deepEqual(JSON.parse(launches[0].options.body), { projectSlug: "test-scenario", phase: "scoping" });
  assert.equal(ui.get("refine").disabled, false);
  assert.equal(ui.get("view-build").hidden, false);
  assert.match(html, /id="refine" type="submit" class="secondary" disabled>Refine with AI/);
  assert.match(html, /does not start a build or deploy anything/);
});

test("Missing intake selections block refinement without saving or starting an agent", async () => {
  const ui = await portal();
  ui.get("intake").listeners.submit({ preventDefault() {}, submitter: { id: "refine" } });
  await new Promise(setImmediate);
  assert.match(ui.get("error").textContent, /Choose one industry/);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/handoff"), false);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/scenarios" && entry.options.method === "POST"), false);
  assert.equal(ui.get("refine").disabled, false);
});

test("A failed AI scoping launch surfaces its error rather than claiming that analysis completed", async () => {
  const ui = await portal({ handoffFailure: true });
  ui.get("slug").value = "test-scenario";
  ui.checkChoice("industry", "Manufacturing & Mobility");
  ui.get("prompt").value = "An initial idea.";
  ui.get("intake").listeners.submit({ preventDefault() {}, submitter: { id: "refine" } });
  await new Promise(setImmediate);
  assert.equal(ui.get("error").hidden, false);
  assert.match(ui.get("error").textContent, /launcher unavailable/);
  assert.equal(ui.get("handoff-status").textContent, "");
  const saved = ui.requests.find((item) => item.url === "/api/scenarios" && item.options.method === "POST");
  assert.equal(JSON.parse(saved.options.body).intakeMode, "scope");
  assert.equal(ui.get("refine").disabled, false);
});

test("Saved scoping notes are rendered as safe markdown and cleared for a different scenario", async () => {
  const item = scenario("waiting_for_user");
  item.scoping = { available: true, text: "## Refined brief\n\nHuman review required.\n\n<script>untrusted()</script>" };
  const ui = await portal({ items: [item] });
  await ui.choose();
  assert.equal(ui.get("scoping-notes").hidden, false);
  const flattened = [];
  function visit(element) {
    flattened.push(element.tag);
    for (const child of element.children || []) if (typeof child === "object") visit(child);
  }
  visit(ui.get("scoping-content"));
  assert.equal(flattened.includes("script"), false);
  assert.ok(flattened.includes("h2"));
  item.scoping = { available: false };
  await ui.refresh();
  assert.equal(ui.get("scoping-notes").hidden, true);
  assert.equal(ui.get("scoping-content").children.length, 0);
});

test("A saved scoping brief retries scoping, not implementation, when opening its first chat", async () => {
  const item = scenario("saved", { canContinue: true });
  item.intakeMode = "scope";
  const ui = await portal({ items: [item] });
  await ui.choose();
  await ui.get("open-agent").listeners.click();
  const handoff = ui.requests.find((entry) => entry.url === "/api/handoff");
  assert.equal(JSON.parse(handoff.options.body).phase, "scoping");
});

function scopedScenario() {
  const item = scenario("waiting_for_user");
  item.progress.stage = "requirements";
  item.stages = [
    { id: "requirements", label: "Scenario description", status: "waiting_for_user",
      summary: "Review the refined brief.", updatedAtUtc: "2026-10-27T22:00:00Z" },
    { id: "architecture", label: "Architecture", status: "not_reported", summary: "No completion report recorded." },
  ];
  item.scoping = { available: true, text: "## Grocery brief", fingerprint: "reviewed-version", canRespond: true };
  return item;
}

test("Available briefs are expanded document boxes with a review cue and unchanged confirmation controls", async () => {
  const ui = await portal({ items: [scopedScenario()] });
  await ui.choose();
  assert.match(html, /<section id="scoping-notes" class="brief-document" hidden aria-labelledby="brief-document-title">/);
  assert.doesNotMatch(html, /<details id="scoping-notes"/);
  assert.match(css, /font-family: "Courier New", Courier, monospace/);
  assert.equal(ui.get("scoping-notes").hidden, false);
  assert.equal(ui.get("scoping-notes").dataset.attention, "true");
  assert.match(ui.get("brief-review-cue").textContent, /Ready for your review/);
  assert.equal(ui.get("scoping-response").hidden, false);
  assert.equal(ui.get("scoping-confirm").disabled, false);
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/scoping-response").length, 0);
  await ui.get("scoping-confirm").listeners.click();
  assert.equal(ui.get("scoping-notes").dataset.attention, "false");
  assert.match(ui.get("brief-review-cue").textContent, /Brief confirmed/);
});

test("Saved reference briefs stay visible without asking for confirmation again", async () => {
  const item = scopedScenario();
  item.scoping.canRespond = false;
  const ui = await portal({ items: [item] });
  await ui.choose();
  assert.equal(ui.get("scoping-notes").hidden, false);
  assert.equal(ui.get("scoping-notes").dataset.attention, "false");
  assert.equal(ui.get("scoping-response").hidden, true);
  assert.match(ui.get("brief-review-cue").textContent, /reference copy/);
});

test("Brief confirmation is at the bottom of the brief and saves only the reviewed version", async () => {
  const item = scopedScenario();
  const ui = await portal({ items: [item] });
  await ui.choose();
  assert.equal(ui.get("scoping-response").hidden, false);
  assert.ok(html.indexOf('id="scoping-content"') < html.indexOf('id="scoping-confirm"'));
  await ui.get("scoping-confirm").listeners.click();
  const request = ui.requests.find((entry) => entry.url === "/api/scoping-response");
  assert.deepEqual(JSON.parse(request.options.body), {
    projectSlug: "test-scenario", fingerprint: "reviewed-version", decision: "confirmed", changes: "",
  });
  assert.match(ui.get("scoping-response-status").textContent, /Brief confirmed.*Continuation requested/);
  assert.match(ui.get("next-action").textContent, /normal scenario workflow has been requested/);
  assert.equal(ui.get("scenario-status").textContent, "Starting");
  assert.match(ui.get("summary").textContent, /waiting for its next progress report/);
  assert.doesNotMatch(html, /id="scoping-continue"/);
  assert.equal(ui.get("scoping-open-chat").textContent, "Open scenario chat");
  assert.equal(ui.get("scoping-confirm").textContent, "Brief confirmed");
  assert.equal(ui.get("scoping-confirm").disabled, true);
  assert.equal(ui.get("stage-history").children[0].dataset.status, "brief_confirmed");
  assert.equal(ui.get("stage-history").children[0].children[2].textContent,
    "Brief confirmed");
  assert.match(ui.get("stage-history").children[0].children[3].textContent, /Continuation requested/);
  assert.equal(ui.get("stage-history").children[0].children[0].textContent, "");
  assert.equal(ui.get("stage-history").children[1].dataset.status, "not_reported");
  assert.equal(ui.get("stage-count").textContent, "0 of 2 milestones completed");
  assert.equal(item.stages[0].status, "waiting_for_user");
  await ui.refresh();
  assert.equal(ui.get("scoping-confirm").disabled, true);
  assert.equal(ui.get("stage-history").children[0].dataset.status, "brief_confirmed");
  assert.equal(ui.requests.some((entry) => ["/api/handoff", "/api/chat-open"].includes(entry.url)), false);
  assert.equal(item.progress.status, "waiting_for_user");
});

test("Legacy receipts use the single confirmation control without a user-written prompt", async () => {
  const item = scopedScenario();
  item.scoping.response = { decision: "confirmed" };
  item.scoping.responseCurrent = true;
  const ui = await portal({ items: [item] });
  await ui.choose();
  assert.equal(ui.get("scoping-confirm").disabled, false);
  assert.equal(ui.get("scoping-confirm").textContent, "Confirm brief");
  assert.doesNotMatch(html, /then send this request|Design only: do not implement/);
  await ui.get("scoping-open-chat").listeners.click();
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/chat-open").length, 1);
  assert.match(ui.get("scoping-chat-status").textContent, /controls handle continuation automatically/);
  assert.equal(ui.requests.some((entry) => ["/api/handoff", "/api/scoping-response"].includes(entry.url)), false);
  ui.get("scoping-modify").listeners.click();
  assert.equal(ui.get("scoping-confirm").disabled, true);
  ui.get("scoping-cancel").listeners.click();
  assert.equal(ui.get("scoping-confirm").disabled, false);
  await ui.refresh();
  assert.equal(ui.requests.some((entry) => entry.url === "/api/scoping-response"), false);
  await ui.get("scoping-confirm").listeners.click();
  assert.equal(ui.get("scoping-confirm").disabled, true);
  assert.match(ui.get("summary").textContent, /Continuation requested/);
  assert.equal(ui.get("scoping-open-chat").textContent, "Open scenario chat");
});

test("Failed continuation keeps Confirm brief enabled for an explicit retry, never a polling retry", async () => {
  const item = scopedScenario();
  item.scoping.response = { decision: "confirmed", changes: "", fingerprint: "reviewed-version",
    continuation: { requestId: "a".repeat(32), status: "failed", error: "Bridge unavailable." } };
  item.scoping.responseCurrent = true;
  const ui = await portal({ items: [item] });
  await ui.choose();
  assert.equal(ui.get("scoping-confirm").textContent, "Confirm brief");
  assert.equal(ui.get("scoping-confirm").disabled, false);
  assert.match(ui.get("scoping-response-status").textContent, /Select Confirm brief to retry/);
  assert.equal(ui.get("scoping-notes").hidden, false);
  assert.equal(ui.get("scoping-notes").dataset.attention, "true");
  assert.match(ui.get("brief-review-cue").textContent, /Action needed/);
  assert.equal(ui.get("scenario-status").textContent, "Needs attention");
  await ui.refresh();
  assert.equal(ui.requests.some((entry) => entry.url === "/api/scoping-response"), false);
  await ui.get("scoping-confirm").listeners.click();
  assert.equal(ui.get("scoping-confirm").disabled, true);
  assert.equal(ui.get("scoping-confirm").textContent, "Brief confirmed");
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/scoping-response").length, 1);
});

test("Saved change requests can be retried through Modify brief without losing edited drafts", async () => {
  const item = scopedScenario();
  item.scoping.response = { decision: "changes_requested", changes: "Add delivery slots.",
    continuation: { status: "failed" } };
  item.scoping.responseCurrent = true;
  const ui = await portal({ items: [item] });
  await ui.choose();
  assert.equal(ui.get("scoping-editor").hidden, true);
  ui.get("scoping-modify").listeners.click();
  assert.equal(ui.get("scoping-changes").value, "Add delivery slots.");
  ui.get("scoping-changes").value = "Add delivery slots and substitutions.";
  await ui.refresh();
  assert.equal(ui.get("scoping-changes").value, "Add delivery slots and substitutions.");
  await ui.get("scoping-request-changes").listeners.click();
  const request = ui.requests.find((entry) => entry.url === "/api/scoping-response");
  assert.equal(JSON.parse(request.options.body).changes, "Add delivery slots and substitutions.");
  assert.equal(ui.get("scoping-editor").hidden, true);
});

test("Change requests persist comments and open only the existing chat on explicit navigation", async () => {
  const ui = await portal({ items: [scopedScenario()] });
  await ui.choose();
  assert.equal(ui.get("scoping-editor").hidden, true);
  ui.get("scoping-modify").listeners.click();
  assert.equal(ui.get("scoping-editor").hidden, false);
  assert.equal(ui.get("scoping-confirm").disabled, true);
  ui.get("scoping-changes").value = "Include a late delivery.";
  await ui.get("scoping-request-changes").listeners.click();
  const request = ui.requests.find((entry) => entry.url === "/api/scoping-response");
  assert.equal(JSON.parse(request.options.body).changes, "Include a late delivery.");
  assert.match(ui.get("scoping-response-status").textContent, /Changes requested: Include a late delivery/);
  assert.equal(ui.get("scoping-changes").value, "");
  assert.equal(ui.get("scoping-editor").hidden, true);
  assert.match(ui.get("summary").textContent, /Revision requested.*Waiting for the updated brief/);
  assert.match(ui.get("next-action").textContent, /Revision requested/);
  assert.equal(ui.get("stage-history").children[0].dataset.status, "changes_requested");
  assert.equal(ui.get("stage-history").children[0].children[2].textContent, "Changes saved - revision pending");
  assert.equal(ui.requests.some((entry) => entry.url === "/api/chat-open"), false);
  await ui.get("scoping-open-chat").listeners.click();
  assert.deepEqual(JSON.parse(ui.requests.find((entry) => entry.url === "/api/chat-open").options.body), {
    projectSlug: "test-scenario", phase: "scenario",
  });
  assert.equal(ui.requests.some((entry) => entry.url === "/api/handoff"), false);
});

test("Empty requests and confirmation with unsent edits fail visibly without saving", async () => {
  const ui = await portal({ items: [scopedScenario()] });
  await ui.choose();
  ui.get("scoping-modify").listeners.click();
  await ui.get("scoping-request-changes").listeners.click();
  assert.match(ui.get("error").textContent, /Describe the changes/);
  assert.match(ui.get("scoping-response-error").textContent, /Describe the changes/);
  assert.equal(ui.get("scoping-response-error").hidden, false);
  assert.equal(ui.get("scoping-response-error").focused, true);
  assert.equal(ui.get("scoping-response-error").scrolled, true);
  ui.get("scoping-changes").value = "Pending edit";
  await ui.get("scoping-confirm").listeners.click();
  assert.match(ui.get("error").textContent, /clear them before confirming/);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/scoping-response"), false);
});

test("Modify brief reveals an editor and cancel discards only unsaved comments without submitting", async () => {
  const ui = await portal({ items: [scopedScenario()] });
  await ui.choose();
  assert.equal(ui.get("scoping-editor").hidden, true);
  assert.equal(ui.get("scoping-modify")["aria-expanded"], "false");
  ui.get("scoping-modify").listeners.click();
  assert.equal(ui.get("scoping-editor").hidden, false);
  assert.equal(ui.get("scoping-modify")["aria-expanded"], "true");
  assert.equal(ui.get("scoping-changes").focused, true);
  ui.get("scoping-changes").value = "Discard this unsent draft";
  await ui.refresh();
  assert.equal(ui.get("scoping-editor").hidden, false);
  assert.equal(ui.get("scoping-changes").value, "Discard this unsent draft");
  ui.get("scoping-cancel").listeners.click();
  assert.equal(ui.get("scoping-editor").hidden, true);
  assert.equal(ui.get("scoping-changes").value, "");
  assert.equal(ui.get("scoping-confirm").disabled, false);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/scoping-response"), false);
});

test("Disconnected saves show an adjacent actionable error and preserve comments for retry", async () => {
  const ui = await portal({ items: [scopedScenario()], scopingFailure: "offline" });
  await ui.choose();
  ui.get("scoping-modify").listeners.click();
  ui.get("scoping-changes").value = "Keep this change";
  await ui.get("scoping-request-changes").listeners.click();
  assert.match(ui.get("scoping-response-error").textContent, /Cannot reach the local portal.*runtime/);
  assert.equal(ui.get("scoping-response-error").hidden, false);
  assert.equal(ui.get("scoping-editor").hidden, false);
  assert.equal(ui.get("scoping-changes").value, "Keep this change");
  assert.equal(ui.get("scoping-request-changes").disabled, false);
  await ui.refresh();
  assert.equal(ui.get("scoping-response-error").hidden, false);
  assert.doesNotMatch(ui.get("summary").textContent, /Change request saved/);
});

test("A slow save shows pending feedback and updates the current scenario after a concurrent poll", async () => {
  let release;
  const scopingWait = new Promise((resolve) => { release = resolve; });
  const items = [scopedScenario()];
  const ui = await portal({ items, scopingWait });
  await ui.choose();
  const saving = ui.get("scoping-confirm").listeners.click();
  assert.match(ui.get("scoping-response-status").textContent, /Saving your brief response/);
  assert.equal(ui.get("scoping-confirm").disabled, true);
  items[0] = { ...items[0], scoping: { ...items[0].scoping } };
  await ui.refresh();
  assert.match(ui.get("scoping-response-status").textContent, /Saving your brief response/);
  release();
  await saving;
  assert.match(ui.get("summary").textContent, /Brief confirmed/);
  assert.equal(ui.get("scoping-confirm").textContent, "Brief confirmed");
  assert.equal(ui.get("scoping-confirm").disabled, true);
});

test("A pre-confirmation backend asks for restart rather than silently hiding brief controls", async () => {
  const ui = await portal({ backendVersion: 16 });
  assert.match(ui.get("error").textContent, /Restart the portal/);
  assert.equal(ui.get("refine").disabled, true);
});

test("Polling preserves unsent changes and a stale or failed confirmation never appears accepted", async () => {
  const item = scopedScenario();
  const ui = await portal({ items: [item], scopingFailure: true });
  await ui.choose();
  ui.get("scoping-changes").value = "Draft";
  await ui.refresh();
  assert.equal(ui.get("scoping-changes").value, "Draft");
  ui.get("scoping-changes").value = "";
  await ui.get("scoping-confirm").listeners.click();
  assert.match(ui.get("error").textContent, /brief changed/);
  assert.equal(ui.get("scoping-confirm").disabled, false);
  assert.equal(ui.get("scoping-response-error").hidden, false);
  assert.doesNotMatch(ui.get("scoping-response-status").textContent, /Brief confirmed/);
  item.scoping.response = { decision: "confirmed" };
  item.scoping.responseCurrent = false;
  await ui.refresh();
  assert.match(ui.get("scoping-response-status").textContent, /Review it again/);
  assert.equal(ui.get("scenario-status").textContent, "Waiting for you");
  assert.equal(ui.get("stage-history").children[0].dataset.status, "waiting_for_user");
  item.scoping.canRespond = false;
  await ui.refresh();
  assert.equal(ui.get("scoping-response").hidden, true);
});

test("Brief confirmation never hides a running, failed, blocked or completed requirements report", async () => {
  for (const status of ["running", "failed", "blocked", "completed"]) {
    const item = scopedScenario();
    item.scoping.response = { decision: "confirmed" };
    item.scoping.responseCurrent = true;
    item.scoping.canRespond = false;
    item.stages[0].status = status;
    const ui = await portal({ items: [item] });
    await ui.choose();
    assert.equal(ui.get("stage-history").children[0].dataset.status, status);
  }
});

test("Create form shows 18 numbered patterns plus Let AI decide outside advanced selections", async () => {
  const ui = await portal();
  const selector = ui.get("agentic-pattern");
  assert.equal(selector.children.length, 19);
  assert.equal(ui.inputs("agenticPattern").filter((input) => input.checked).length, 1);
  assert.equal(ui.inputs("agenticPattern")[0].checked, true);
  assert.equal(selector.children[0].children[1].textContent, "Let AI decide");
  assert.match(selector.children[1].children[1].textContent, /^01\. Single-Agent Tool Loop$/);
  assert.match(selector.children[18].children[1].textContent, /^18\. Adaptive Hybrid/);
  assert.ok(ui.inputs("agenticPattern").every((input) => input.type === "radio" && input.required));
  assert.match(ui.get("pattern-help").textContent, /customer scenario/);
  assert.ok(html.indexOf('id="agentic-pattern"') < html.indexOf("<details>"));
});

test("Every explicit pattern updates its explanation and is included unchanged in the submitted brief", async () => {
  for (const pattern of catalogPatterns.slice(1)) {
    const ui = await portal();
    ui.checkChoice("agenticPattern", pattern.id);
    assert.equal(ui.get("pattern-help").textContent, pattern.description);
    ui.get("slug").value = "test-scenario";
    ui.checkChoice("industry", "Manufacturing & Mobility");
    ui.get("prompt").value = "A fictional manufacturer's supply quality workflow.";
    ui.get("intake").listeners.submit({ preventDefault() {} });
    await new Promise(setImmediate);
    const saved = ui.requests.find((item) => item.url === "/api/scenarios" && item.options.method === "POST");
    assert.equal(JSON.parse(saved.options.body).agenticPattern, pattern.id);
    assert.equal(ui.get("view-build").hidden, false);
    assert.equal(ui.location.hash, "#build");
    assert.equal(ui.get("error").hidden, true);
    ui.checkChoice("agenticPattern", "ai-decides");
    assert.equal(ui.get("pattern-help").textContent, catalogPatterns[0].description);
  }
});

test("Every catalog industry has an icon and a required single-choice control, not a dropdown", async () => {
  const ui = await portal();
  assert.equal(ui.get("industry").children.length, industries.length);
  assert.ok(ui.inputs("industry").every((input) => input.type === "radio" && input.required && !input.checked));
  const iconPaths = new Set();
  for (const card of ui.get("industry").children) {
    const [input, icon, label] = card.children;
    assert.equal(label.textContent, input.value);
    assert.equal(icon.tag, "svg");
    assert.equal(icon["aria-hidden"], "true");
    assert.ok(icon.children[0].d);
    iconPaths.add(icon.children[0].d);
  }
  assert.equal(iconPaths.size, industries.length);
  for (const industry of industries) {
    ui.checkChoice("industry", industry);
    assert.equal(ui.inputs("industry").filter((input) => input.checked).length, 1);
    ui.get("slug").value = "test-scenario";
    ui.get("prompt").value = "A scenario.";
    ui.get("intake").listeners.submit({ preventDefault() {} });
    await new Promise(setImmediate);
    const saved = ui.requests.filter((item) => item.url === "/api/scenarios" && item.options.method === "POST").at(-1);
    assert.equal(JSON.parse(saved.options.body).industry, industry);
  }
  assert.doesNotMatch(html, /<select[^>]*id="(?:industry|agentic-pattern)"/);
  assert.match(css, /\.selection-card:has\(input:focus-visible\)/);
});

test("Missing industry selection reports an error without creating or handing off a scenario", async () => {
  const ui = await portal();
  ui.get("intake").listeners.submit({ preventDefault() {} });
  await new Promise(setImmediate);
  assert.match(ui.get("error").textContent, /Choose one industry/);
  assert.equal(ui.requests.some((item) => item.url === "/api/handoff"), false);
  assert.equal(ui.requests.some((item) => item.url === "/api/scenarios" && item.options.method === "POST"), false);
});

test("Missing or incomplete pattern catalog displays an explicit error rather than silently dropping choices", async () => {
  for (const patterns of [null, [], catalogPatterns.slice(0, 18)]) {
    const ui = await portal({ patterns });
    assert.equal(ui.get("error").hidden, false);
    assert.match(ui.get("error").textContent, /pattern catalog is unavailable or incomplete/);
    assert.equal(ui.get("create").disabled, true);
    assert.equal(ui.requests.some((item) => item.options.method === "POST"), false);
  }
});

test("An old server cannot silently discard the selected pattern", async () => {
  const ui = await portal({ backendVersion: 9 });
  assert.equal(ui.get("create").disabled, true);
  assert.equal(ui.get("error").hidden, false);
  assert.match(ui.get("error").textContent, /Restart the portal/);
});

test("A pre-scoping server cannot silently turn refinement into a build", async () => {
  const ui = await portal({ backendVersion: 15 });
  assert.equal(ui.get("create").disabled, true);
  assert.equal(ui.get("refine").disabled, true);
  assert.match(ui.get("error").textContent, /Restart the portal/);
  assert.equal(ui.requests.some((entry) => entry.options.method === "POST"), false);
});

test("System checklist starts unchecked and executes diagnostics only after explicit permission", async () => {
  const ui = await portal();
  assert.equal(ui.get("system-status").textContent, "Not checked");
  assert.equal(ui.get("system-checks").children.length, 1);
  assert.match(ui.get("system-checks").children[0].children[0].textContent, /Not checked/);
  assert.equal(ui.requests.some((item) => item.url === "/api/prerequisites/check"), false);
  await ui.get("system-check").listeners.click();
  assert.equal(ui.requests.some((item) => item.url === "/api/prerequisites/check"), false);
  ui.get("system-consent").checked = true;
  ui.get("system-consent").listeners.change();
  await ui.get("system-check").listeners.click();
  assert.equal(ui.get("system-status").textContent, "Sign-in not checked");
  assert.equal(ui.get("system-nav-status").textContent, "Sign-in not checked");
  const check = ui.requests.find((item) => item.url === "/api/prerequisites/check");
  assert.deepEqual(JSON.parse(check.options.body), { toolConsent: true });
  assert.match(ui.get("system-summary").textContent, /1\/1 checks passed/);
  await ui.get("system-identity").listeners.click();
  assert.equal(ui.get("system-status").textContent, "Ready");
  assert.equal(ui.get("system-nav-status").textContent, "Ready");
});

test("System is workspace-wide and selecting scenarios never changes or reruns its profile", async () => {
  const ui = await portal({ hash: "#system", items: [scenario("running")] });
  assert.equal(ui.get("project-switch").hidden, true);
  for (const id of ["system-scope", "system-build-mode", "system-local-functions"]) {
    assert.doesNotMatch(html, new RegExp(`id="${id}"`));
    assert.doesNotMatch(source, new RegExp(`\\$\\("${id}"\\)`));
  }
  const plans = () => ui.requests.filter((item) => item.url === "/api/prerequisites/plan");
  assert.deepEqual(JSON.parse(plans()[0].options.body), {});
  const before = plans().length;
  ui.navigate("build");
  await ui.choose();
  ui.navigate("system");
  assert.equal(plans().length, before);
  assert.equal(ui.get("project-switch").hidden, true);
});

test("System prerequisite failures show remedies, and command failures never look ready", async () => {
  for (const systemFailure of [false, true]) {
    const ui = await portal({ systemReady: false, systemFailure });
    ui.get("system-consent").checked = true;
    await ui.get("system-check").listeners.click();
    assert.equal(ui.get("system-status").textContent, systemFailure ? "Check failed" : "Needs attention");
    if (!systemFailure) {
      assert.match(ui.get("system-checks").children[0].children[2].textContent, /Install SDK/);
    } else assert.match(ui.get("system-summary").textContent, /timed out/);
  }
});

test("System sign-in check displays CLI-derived IDs without creating a deployment approval", async () => {
  const ui = await portal();
  ui.get("system-consent").checked = true;
  await ui.get("system-identity").listeners.click();
  assert.match(ui.get("system-identity-status").textContent, /tenant tenant; subscription sub/);
  assert.match(ui.get("system-identity-status").textContent, /No IDs need to be typed/);
  assert.equal(ui.get("system-status").textContent, "Not checked");
  assert.equal(ui.requests.some((item) => item.url === "/api/handoff"), false);
});

test("Successful sign-in cannot hide a failing toolchain", async () => {
  const ui = await portal({ systemReady: false });
  ui.get("system-consent").checked = true;
  await ui.get("system-check").listeners.click();
  await ui.get("system-identity").listeners.click();
  assert.equal(ui.get("system-status").textContent, "Needs attention");
  assert.equal(ui.get("system-nav-status").textContent, "Needs attention");
});

test("Failed Azure authentication prevents Ready even when all tools passed", async () => {
  const ui = await portal({ identityFailure: true });
  ui.get("system-consent").checked = true;
  await ui.get("system-check").listeners.click();
  await ui.get("system-identity").listeners.click();
  assert.equal(ui.get("system-status").textContent, "Needs attention");
  assert.match(ui.get("system-identity-status").textContent, /CLI accounts differ/);
});

test("Waiting review uses the one scenario chat action without submitting a new approval or a review prompt", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.chatLinks = { scenario: true };
  const review = { available: true, path: "local-evidence/review/deployment-review.md",
    fingerprint: "review-fingerprint", text: "# Review\n\n**Read-only** preparation.\n\n- Choose the next step." };
  const ui = await portal({ items: [item], review });
  await ui.choose();
  assert.equal(ui.get("deployment-review").hidden, false);
  assert.equal(ui.get("review-path").textContent, review.path);
  assert.equal(ui.get("review-content").children[0].tag, "h1");
  assert.equal(ui.get("open-agent").hidden, false);
  ui.get("open-agent").listeners.click();
  await new Promise(setImmediate);
  const request = ui.requests.find((entry) => entry.url === "/api/chat-open");
  assert.deepEqual(JSON.parse(request.options.body), {
    projectSlug: "test-scenario", phase: "scenario",
  });
  assert.equal(ui.get("scenario-chat-link-status").textContent, "Existing scenario chat reopened automatically.");
  assert.match(ui.get("next-action").textContent, /Matching prior consent is reused/);
  item.progress.status = "running";
  await ui.refresh();
  assert.equal(ui.get("deployment-review").hidden, true);
  assert.equal(ui.get("open-agent").hidden, false);
});

test("Deployment approval is prepared for explicit chat submission and identifies the reviewed scope", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  const review = { available: true, path: "local-evidence/review/deployment-review.md",
    fingerprint: "review-fingerprint", text: "# Deployment review\n\nProposed operations and costs." };
  const ui = await portal({ items: [item], review });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("deployment-approval-action").hidden, false);
  ui.get("prepare-deployment-approval").listeners.click();
  assert.match(ui.get("conversation-input").value, /I approve the Azure deployment explicitly proposed/);
  assert.match(ui.get("conversation-input").value, /review fingerprint: review-fingerprint/);
  assert.match(ui.get("conversation-input").value, /does not approve separate Entra directory operations/);
  assert.match(ui.get("deployment-approval-status").textContent, /not sent/);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
  await ui.sendMessage();
  const send = ui.requests.find((request) => request.url === "/api/conversation/send");
  const data = JSON.parse(send.options.body);
  assert.equal(data.projectSlug, "test-scenario");
  assert.equal(data.phase, "scenario");
  assert.match(data.text, /review fingerprint: review-fingerprint/);
  assert.equal(ui.get("conversation-input").value, "");
  assert.match(ui.get("deployment-approval-status").textContent, /agent response is not yet confirmed/);
});

test("Deployment approval preserves drafts and refuses stale reviews", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "local-validation";
  const review = { available: true, path: "deployment-review.md", fingerprint: "first", text: "# Review" };
  const ui = await portal({ items: [item], review });
  ui.navigate("build");
  await ui.choose();
  ui.get("conversation-input").value = "My existing draft";
  ui.get("conversation-input").listeners.input();
  ui.get("prepare-deployment-approval").listeners.click();
  assert.equal(ui.get("conversation-input").value, "My existing draft");
  assert.match(ui.get("deployment-approval-status").textContent, /Send or clear/);
  ui.get("conversation-input").value = "";
  ui.get("conversation-input").listeners.input();
  ui.get("prepare-deployment-approval").listeners.click();
  ui.get("conversation-input").value += " No other changes.";
  ui.get("conversation-input").listeners.input();
  review.fingerprint = "changed";
  await ui.sendMessage();
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
  assert.match(ui.get("conversation-error").textContent, /review or status changed/);
  assert.match(ui.get("conversation-input").value, /review fingerprint: first/);
});

test("Deployment approval requires a scenario chat and is not offered for suitability review", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "architecture";
  const review = { available: true, path: "deployment-review.md", fingerprint: "first", text: "# Review" };
  const ui = await portal({ items: [item], review, conversation: { canSend: false, messages: [] } });
  ui.navigate("build");
  await ui.choose();
  ui.get("prepare-deployment-approval").listeners.click();
  assert.match(ui.get("deployment-approval-status").textContent, /Open the existing scenario chat/);
  assert.equal(ui.get("conversation-input").value, "");
  item.progress.stage = "review";
  await ui.refresh();
  assert.equal(ui.get("deployment-approval-action").hidden, true);
});

test("A missing deployment review explains how to prepare an approval", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("deployment-review").hidden, true);
  assert.match(ui.get("next-action").textContent, /save a deployment-review\.md/);
});

test("Suitability approval requires review confirmation and dispatches the exact snapshot to the agent", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "review";
  const suitability = { available: true, fingerprint: "reviewed-snapshot", evidenceType: "runtime-validation",
    applicationUrl: "https://example.invalid", checkedAtUtc: "2026-10-22T12:01:00Z",
    checks: { deployment: true, agentInvocation: true }, limitations: ["A known limitation."] };
  const ui = await portal({ items: [item], suitability });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("suitability-review").hidden, false);
  assert.equal(ui.get("suitability-approve").disabled, true);
  assert.equal(ui.get("suitability-app").href, suitability.applicationUrl);
  assert.match(ui.get("suitability-limitations").textContent, /known limitation/);
  ui.get("conversation-input").value = "Preserve my draft";
  ui.get("conversation-input").listeners.input();
  await ui.approveSuitability();
  assert.equal(ui.requests.filter((request) => request.url === "/api/conversation/send").length, 0);
  ui.get("suitability-confirm").checked = true;
  ui.get("suitability-confirm").listeners.change();
  assert.equal(ui.get("suitability-approve").disabled, false);
  await ui.approveSuitability();
  const sends = ui.requests.filter((request) => request.url === "/api/conversation/send");
  assert.equal(sends.length, 1);
  const sent = JSON.parse(sends[0].options.body);
  assert.equal(sent.suitabilityFingerprint, "reviewed-snapshot");
  assert.equal(sent.phase, "scenario");
  assert.match(sent.text, /explicitly approve this working scenario/);
  assert.match(sent.text, /Do not start hack composition automatically/);
  assert.match(ui.get("suitability-status").textContent, /Waiting for the agent/);
  assert.equal(ui.get("conversation-input").value, "Preserve my draft");
  assert.equal(ui.get("suitability-approve").disabled, true);
  await ui.approveSuitability();
  assert.equal(ui.requests.filter((request) => request.url === "/api/conversation/send").length, 1);
});

test("Suitability approval is unavailable for stale reviews and preserves uncertain delivery IDs", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "review";
  const suitability = { available: true, fingerprint: "first", evidenceType: "historical-user-attestation",
    applicationUrl: null, checkedAtUtc: null, checks: {}, limitations: ["No live endpoint."] };
  const ui = await portal({ items: [item], suitability, messageStatus: "unknown" });
  ui.navigate("build");
  await ui.choose();
  assert.match(ui.get("suitability-evidence").textContent, /not independently observed/);
  assert.equal(ui.get("suitability-app").hidden, true);
  ui.get("suitability-confirm").checked = true;
  ui.get("suitability-confirm").listeners.change();
  await ui.approveSuitability();
  await ui.approveSuitability();
  const sends = ui.requests.filter((request) => request.url === "/api/conversation/send")
    .map((request) => JSON.parse(request.options.body));
  assert.equal(sends.length, 2);
  assert.equal(sends[0].requestId, sends[1].requestId);
  suitability.fingerprint = "changed";
  await ui.refresh();
  assert.equal(ui.get("suitability-confirm").checked, false);
  suitability.available = false;
  await ui.refresh();
  assert.equal(ui.get("suitability-review").hidden, true);
});

test("Scenario approval explains when the portal runtime needs restarting", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "review";
  const ui = await portal({ items: [item], backendVersion: 26 });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("suitability-review").hidden, true);
  assert.match(ui.get("suitability-unavailable").textContent, /Restart the portal/);
  assert.equal(ui.requests.some((request) => request.url.startsWith("/api/suitability-review?")), false);
});

test("Unconfirmed deployment completion is visible without a running spinner", async () => {
  const item = scenario("waiting_for_user");
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "unconfirmed",
    summary: "A later live validation was reported, but completion is unconfirmed." }];
  const ui = await portal({ items: [item] });
  await ui.choose();
  const card = ui.get("stage-history").children[0];
  assert.equal(card.dataset.status, "unconfirmed");
  assert.equal(card.children[2].textContent, "Completion unconfirmed");
});

test("Listed Markdown gets a formatted preview while HTML remains inert text", async () => {
  const ui = await portal({ items: [scenario("running")], fileText: "# Document\n<script>not executed</script>" });
  await ui.choose();
  await ui.preview("README.md");
  assert.equal(ui.get("preview-markdown").hidden, false);
  assert.equal(ui.get("preview-markdown").children[0].tag, "h1");
  assert.equal(ui.get("preview-text").hidden, true);
  await ui.preview("document.html");
  assert.equal(ui.get("preview-markdown").hidden, true);
  assert.equal(ui.get("preview-text").hidden, false);
  assert.match(ui.get("preview-text").textContent, /<script>/);
});

test("Shared Markdown renderer supports tables, escaped pipes, code and safe links without executing HTML", async () => {
  const ui = await portal();
  const target = ui.render("# Title\n\n| Host | Runtime |\n| --- | --- |\n| App | DOTNETCORE\\|10.0 |\n\n"
    + "```powershell\naz deployment sub what-if\n```\n\n- **First**\n- Second\n\n"
    + "<script>alert(1)</script>\n[unsafe](javascript:alert)\n[safe](https://example.com)\n[local](../secret.json)");
  const tags = [];
  const visit = (node) => {
    if (typeof node === "string") return;
    tags.push(node.tag);
    for (const child of node.children) visit(child);
  };
  visit(target);
  assert.ok(tags.includes("table"));
  assert.ok(tags.includes("pre"));
  assert.ok(tags.includes("ul"));
  assert.equal(tags.filter((tag) => tag === "a").length, 1);
  assert.equal(tags.includes("script"), false);
  const table = target.children.find((node) => node.tag === "table");
  const cells = table.children[1].children[0].children;
  assert.equal(cells.length, 2);
  assert.equal(cells[1].children[0], "DOTNETCORE|10.0");
  assert.doesNotMatch(markdownSource, /innerHTML|insertAdjacentHTML|document\.write/);
});

function scenario(status, actions = {}) {
  const approved = Boolean(actions.canCompose || actions.canExport);
  return { projectSlug: "test-scenario", title: "Test scenario", progress: { status, summary: "Latest report" },
    approval: { approved },
    stages: approved ? ["requirements", "architecture", "diagrams", "bicep", "application",
      "local-validation", "deployment", "live-validation", "review"]
      .map((id) => ({ id, label: id, status: "completed", summary: "Completed" })) : [],
    actions: { canContinue: false, canCompose: false, canExport: false, ...actions } };
}

test("Create hack board groups eligible scenarios by current hack evidence", async () => {
  const ready = scenario("approved", { canCompose: true });
  const building = scenario("in_progress");
  building.projectSlug = "building";
  building.approval = { approved: true };
  building.stages = [...ready.stages, { id: "hack-content", status: "running" }];
  building.progress.stage = "hack-starter";
  const completed = scenario("completed", { canExport: true });
  completed.projectSlug = "completed";
  const blocked = scenario("blocked", { canCompose: true });
  blocked.projectSlug = "blocked";
  blocked.progress.stage = "hack-validation";
  const stale = scenario("approved", { canCompose: true });
  stale.projectSlug = "stale";
  stale.composition = { status: "stale" };
  const unapproved = scenario("running");
  unapproved.projectSlug = "unapproved";
  const ui = await portal({ items: [ready, building, completed, blocked, stale, unapproved], hash: "#hack" });
  const columns = () => ui.get("hack-board").children;
  assert.deepEqual(columns().map((column) => column.children[0].textContent), [
    "Ready for hack creation (1)", "Building hack (1)", "Completed hack creation (1)", "Needs attention (2)",
  ]);
  assert.equal(ui.get("hack-empty").hidden, true);
  assert.equal(ui.get("hack-select").hidden, false);
  assert.equal(columns()[1].children[1].children[0].textContent, "building");
  assert.match(columns()[1].children[1].children[1].textContent, /step completed; work may continue/);
  await columns()[2].children[1].listeners.click();
  assert.equal(ui.get("active-project").value, "completed");
  assert.equal(ui.get("hack-status").textContent, "Completed hack creation");
  assert.equal(ui.get("hack-select").hidden, true);
  assert.equal(ui.get("hack-detail").hidden, false);
  assert.equal(ui.requests.some((request) => request.options.method === "POST"
    && ["/api/handoff", "/api/conversation/send"].includes(request.url)), false);
  completed.actions.canExport = false;
  completed.composition = { status: "packages_validated" };
  completed.progress.stage = "hack-validation";
  await ui.get("refresh-hack").listeners.click();
  assert.equal(columns()[1].children[0].textContent, "Building hack (2)");
  assert.equal(columns()[2].children[0].textContent, "Completed hack creation (0)");
});

test("Create hack lists only approved references with every prerequisite completed", async () => {
  const eligible = scenario("approved", { canCompose: true });
  const items = [eligible];
  const add = (item, slug) => { item.projectSlug = slug; items.push(item); };
  for (const id of eligible.stages.map((stage) => stage.id)) {
    for (const status of ["running", "blocked", "failed", "waiting_for_user", "available", "not_reported", "missing"]) {
      const item = scenario("approved", { canCompose: true });
      if (status === "missing") item.stages = item.stages.filter((stage) => stage.id !== id);
      else item.stages.find((stage) => stage.id === id).status = status;
      add(item, `${id}-${status}`);
    }
  }
  const unapproved = scenario("completed", { canExport: true });
  unapproved.approval.approved = false;
  add(unapproved, "stale-approval");
  const noApproval = scenario("approved", { canCompose: true });
  delete noApproval.approval;
  add(noApproval, "missing-approval");
  for (const status of ["saved", "unknown", "blocked", "running"]) add(scenario(status), status);
  const composing = scenario("running", {});
  composing.approval = eligible.approval;
  composing.stages = [...eligible.stages,
    { id: "hack-content", status: "running", summary: "Authoring challenges" }];
  add(composing, "composing");
  add(scenario("completed", { canExport: true }), "exportable");
  const ui = await portal({ items, hash: "#hack" });
  const slugs = () => ui.get("active-project").children.map((option) => option.value);
  assert.deepEqual(slugs(), ["", "test-scenario", "composing", "exportable"]);
  ui.navigate("build");
  assert.equal(slugs().length, items.length - 3 + 1);
  assert.equal(slugs().includes("test-scenario"), false);
  assert.equal(slugs().includes("composing"), false);
  assert.equal(slugs().includes("exportable"), false);
  ui.navigate("system");
  assert.equal(slugs().length, items.length + 1);
  assert.equal(ui.requests.some((entry) => ["/api/handoff", "/api/chat-link", "/api/scenarios"]
    .includes(entry.url) && entry.options.method === "POST"), false);
});

test("Validated hacks move to Create hack even when legacy granular reference reports are missing", async () => {
  const item = scenario("completed", { canExport: true });
  item.progress.stage = "hack-validation";
  item.composition = { status: "packages_validated" };
  item.stages = [{ id: "requirements", status: "available" }, { id: "review", status: "completed" },
    { id: "hack-validation", status: "completed" }];
  const ui = await portal({ items: [item], hash: "#build" });
  assert.equal(ui.get("active-project").children.length, 1);
  assert.equal(ui.get("board").children.length, 0);
  assert.equal(ui.get("hack-board").children.length, 3);
  assert.equal(ui.get("hack-board").children[2].children[0].textContent, "Completed hack creation (1)");
  ui.navigate("hack");
  assert.equal(ui.get("active-project").children[1].value, "test-scenario");
  await ui.get("hack-board").children[2].children[1].listeners.click();
  assert.equal(ui.get("hack-detail").hidden, false);
  ui.navigate("build");
  assert.equal(ui.get("active-project").value, "");
  assert.equal(ui.get("scenario").hidden, true);
  assert.equal(ui.get("open-agent").hidden, true);
  ui.navigate("hack");
  assert.equal(ui.get("active-project").value, "test-scenario");
  assert.equal(ui.get("hack-detail").hidden, false);
  for (const status of ["running", "failed", "blocked", "waiting_for_user"]) {
    item.stages[0].status = status;
    await ui.refresh();
    assert.equal(ui.get("active-project").children.length, 1);
    assert.equal(ui.get("hack-board").children.length, 3);
    assert.equal(ui.get("hack-board").children[2].children[0].textContent, "Completed hack creation (0)");
    assert.equal(ui.get("board").children.length, 1);
  }
  item.stages[0].status = "available";
  item.approval.approved = false;
  await ui.refresh();
  assert.equal(ui.get("hack-board").children[2].children[0].textContent, "Completed hack creation (0)");
  item.approval.approved = true;
  item.composition.status = "stale";
  await ui.refresh();
  assert.equal(ui.get("hack-board").children[2].children[0].textContent, "Completed hack creation (0)");
});

test("Create hack hides an ineligible selection and restores it in Build & validate", async () => {
  const item = scenario("blocked");
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  ui.navigate("hack");
  assert.equal(ui.get("active-project").value, "");
  assert.equal(ui.get("hack-detail").hidden, true);
  assert.equal(ui.get("hack-empty").hidden, false);
  assert.equal(ui.get("open-agent").hidden, true);
  assert.equal(ui.get("scenario-chat-link-status").hidden, true);
  ui.navigate("build");
  assert.equal(ui.get("active-project").value, "test-scenario");
  assert.equal(ui.get("scenario").hidden, false);
  assert.equal(ui.get("open-agent").hidden, false);
});

test("Polling adds completed references and removes newly blocked or stale approvals from Create hack", async () => {
  const item = scenario("blocked");
  const ui = await portal({ items: [item], hash: "#hack" });
  await ui.choose();
  assert.equal(ui.get("active-project").children.length, 1);
  Object.assign(item, scenario("approved", { canCompose: true }));
  await ui.refresh();
  assert.equal(ui.get("active-project").value, "test-scenario");
  assert.equal(ui.get("hack-detail").hidden, false);
  assert.equal(ui.get("open-agent").hidden, false);
  assert.equal(ui.get("board").children.length, 0);
  assert.equal(ui.get("hack-board").children[0].children[0].textContent, "Ready for hack creation (1)");
  item.stages.find((stage) => stage.id === "live-validation").status = "blocked";
  await ui.refresh();
  assert.equal(ui.get("active-project").children.length, 1);
  assert.equal(ui.get("active-project").value, "");
  assert.equal(ui.get("hack-detail").hidden, true);
  assert.equal(ui.get("open-agent").hidden, true);
  assert.equal(ui.get("board").children.length, 1);
  assert.equal(ui.get("hack-board").children[0].children[0].textContent, "Ready for hack creation (0)");
  item.stages.find((stage) => stage.id === "live-validation").status = "completed";
  item.approval.approved = false;
  await ui.refresh();
  assert.equal(ui.get("active-project").children.length, 1);
  assert.equal(ui.get("hack-detail").hidden, true);
});

test("Build and handoff states hide phase actions, exports and empty material groups", async () => {
  for (const status of ["running", "in_progress", "handed_off"]) {
    const ui = await portal({ items: [scenario(status)], files: [{ audience: "reference", path: "README.md" }] });
    await ui.choose();
    for (const id of ["open-composition", "scenario-actions",
      "learner-zip", "coach-zip", "export-actions", "export-help"]) {
      assert.equal(ui.get(id).hidden, true, `${status}: ${id}`);
    }
    assert.equal(ui.get("open-agent").hidden, false);
    assert.equal(ui.get("open-agent").textContent, "Open scenario chat");
    assert.equal(ui.get("scenario-status").textContent, status === "handed_off" ? "Starting" : "Building");
    assert.equal(ui.get("files").children.length, 1);
    assert.match(ui.get("next-action").textContent, /Check VS Code/);
  }
});

test("Unstarted brief offers the single Start scenario chat action", async () => {
  const ui = await portal({ items: [scenario("saved", { canContinue: true })] });
  await ui.choose();
  assert.equal(ui.get("scenario-status").textContent, "Ready to start");
  assert.equal(ui.get("open-agent").hidden, false);
  assert.equal(ui.get("open-agent").textContent, "Start scenario chat");
  assert.equal(ui.get("open-composition").hidden, true);
  assert.match(ui.get("next-action").textContent, /building has not started/);
});

test("Approval unlocks composition, not exports or a second scenario build", async () => {
  const ui = await portal({ items: [scenario("waiting_for_user", { canCompose: true })] });
  await ui.choose();
  assert.equal(ui.get("open-agent").hidden, false);
  assert.equal(ui.get("open-composition").hidden, false);
  assert.equal(ui.get("export-actions").hidden, true);
  assert.match(ui.get("next-action").textContent, /Scenario approved/);
});

test("Open scenario chat automatically resolves an unlinked conversation without a Copy Link prompt", async () => {
  const item = scenario("blocked", { canContinue: true });
  item.chatLinks = { scenario: false };
  const ui = await portal({ items: [item] });
  await ui.choose();
  assert.match(ui.get("scenario-chat-link-status").textContent, /Automatically finds and reopens/);
  await ui.get("open-agent").listeners.click();
  const request = ui.requests.find((entry) => entry.url === "/api/chat-open");
  assert.deepEqual(JSON.parse(request.options.body), { projectSlug: "test-scenario", phase: "scenario" });
  assert.equal(ui.requests.some((entry) => entry.url === "/api/handoff"), false);
  assert.match(ui.get("scenario-chat-link-status").textContent, /reopened automatically/);
});

test("Single chat navigation follows the selected scenario across views and exposes no replacement action", async () => {
  const item = scenario("approved", { canCompose: true });
  item.chatLinks = { scenario: true };
  const ui = await portal({ items: [item] });
  await ui.choose();
  ui.navigate("hack");
  await ui.get("open-agent").listeners.click();
  const request = ui.requests.find((entry) => entry.url === "/api/chat-open");
  assert.equal("newChat" in JSON.parse(request.options.body), false);
  assert.deepEqual(JSON.parse(request.options.body), { projectSlug: "test-scenario", phase: "scenario" });
  assert.doesNotMatch(html, /id="(?:link-|replace-|continue-review)/);
  assert.equal((html.match(/id="open-agent"/g) || []).length, 1);
  assert.ok(html.indexOf('id="open-agent"') < html.indexOf('id="view-system"'));
});

test("Draft files do not unlock exports; current validation does, and a new build hides them again", async () => {
  const item = scenario("in_progress");
  const ui = await portal({ items: [item], files: [{ audience: "learner", path: "packages/hack/README.md" }] });
  await ui.choose();
  assert.equal(ui.get("learner-zip").hidden, true);
  item.progress.status = "completed";
  item.actions.canExport = true;
  await ui.refresh();
  assert.equal(ui.get("scenario-status").textContent, "Ready to export");
  assert.equal(ui.get("learner-zip").hidden, false);
  assert.equal(ui.get("coach-zip").hidden, true);
  assert.equal(ui.get("export-actions").hidden, false);
  item.progress.status = "running";
  item.actions.canExport = false;
  await ui.refresh();
  assert.equal(ui.get("export-actions").hidden, true);
  assert.equal(ui.get("learner-zip").hidden, true);
});
