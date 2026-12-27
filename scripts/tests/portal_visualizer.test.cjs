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
  append(...children) {
    for (const child of children) {
      if (child instanceof Element) {
        if (child.parentNode) child.parentNode.children = child.parentNode.children.filter((entry) => entry !== child);
        child.parentNode = this;
      }
      this.children.push(child);
    }
  }
  replaceChildren(...children) {
    for (const child of this.children) if (child instanceof Element) child.parentNode = null;
    this.children = [];
    this.append(...children);
  }
  add(child) { this.append(child); }
  setAttribute(name, value) { this[name] = value; }
  focus() { this.focused = true; }
  scrollIntoView() { this.scrolled = true; }
  showModal() { this.open = true; }
  close() { this.open = false; }
}

async function portal({ saved = null, dark = false, storageError = null, items = [], files = [],
  patterns = catalogPatterns, backendVersion = 45, review = { available: false },
  deploymentSummary = { available: false },
  suitability = { available: false }, fileText = "",
  systemReady = true, systemFailure = false, identityFailure = false, handoffFailure = false,
  scopingFailure = false, scopingWait = null, hash = "", conversation = { messages: [], canSend: true },
  messageStatus = "dispatched", messageWait = null, messageHttpStatus = null, recommendations = { matches: [], errors: [] },
  recommendationWait = null, recommendationFailure = false, sourcePreview = null, sourceFailure = false,
  saveFailure = null, fileReadFailure = false, importFailure = null, testPreviewWait = null, testSavedPublication = null,
  savedView = null, testPublicationPending = false,
  scenarioLoad = {}, catalogFailure = false, catalogWait = null,
  testStatusWait = null, testPublicationFailure = false,
  testPublicationStatus = { status: "handed_off", summary: "Waiting for a report." },
  clipboardFailure = false, testPreviewResult = {
    previewId: "a".repeat(32), eligible: true, files: ["README.md"], resources: [],
    errors: [], warnings: ["Static checks are limited."],
  } } = {}) {
  const elements = new Map();
  const get = (id) => {
    if (!elements.has(id)) {
      const element = new Element();
      if (id === "create" || id === "refine") element.disabled = true;
      if (id === "active-project") element.disabled = true;
      if (id === "scenarios-loading") element.hidden = false;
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
  if (testSavedPublication) storage.set("fbcbuilder-test-publication", testSavedPublication);
  if (savedView) storage.set("fbcbuilder-active-view", savedView);
  if (testPublicationPending) storage.set("fbcbuilder-test-publication-pending", "true");
  const listeners = {};
  const system = { matches: dark, addEventListener(name, handler) { this[name] = handler; } };
  const requests = [];
  const warnings = [];
  const copied = [];
  const intervals = [];
  const location = { hash };
  let systemReport = null;
  let systemIdentity = null;
  const findElement = (id) => {
    const element = get(id);
    for (let parent = element.parentNode; parent; parent = parent.parentNode) {
      if (parent.tag === "li" && !parent.parentNode) return null;
    }
    return element;
  };
  const context = vm.createContext({
    document: {
      documentElement: new Element(), getElementById: findElement, createElement: (tag) => new Element(tag),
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
      readAsDataURL(file) {
        if (fileReadFailure) { this.onerror(); return; }
        this.result = `data:application/octet-stream;base64,${file.content}`;
        this.onload();
      }
    },
    URL,
    navigator: { clipboard: { writeText: async (value) => {
      if (clipboardFailure) throw new Error("Clipboard unavailable");
      copied.push(value);
    } } },
    crypto: require("node:crypto").webcrypto,
    location,
    history: { state: null, replaceState(_state, _unused, hash) { location.hash = hash; } },
    setInterval: (callback) => { intervals.push(callback); },
    setTimeout: () => 1,
    clearTimeout: () => {},
    fetch: async (url, options = {}) => {
      requests.push({ url, options });
      const data = options.body ? JSON.parse(options.body) : {};
      if (url === "/api/catalog") {
        if (catalogWait) await catalogWait;
        if (catalogFailure) return { ok: false, json: async () => ({ error: "Catalog unavailable." }) };
      }
      if (url === "/api/scenarios" && options.method !== "POST") {
        if (scenarioLoad.wait) await scenarioLoad.wait;
        if (scenarioLoad.failure) {
          return { ok: false, json: async () => ({ error: "Scenarios unavailable." }) };
        }
      }
      if (url === "/api/test-preview") {
        if (testPreviewWait) await testPreviewWait;
        return { ok: true, json: async () => testPreviewResult };
      }
      if (url === "/api/test-publication") {
        if (testPublicationFailure) return { ok: false, json: async () => ({ error: "Connection lost." }) };
        return { ok: true, json: async () => ({ status: "handed_off", publicationId: "b".repeat(32) }) };
      }
      if (url === "/api/test-publication-open") {
        return { ok: true, json: async () => ({ message: "Existing publication chat opened. No message was sent." }) };
      }
      if (url.startsWith("/api/test-publication-status?")) {
        if (testStatusWait) await testStatusWait;
        return { ok: true, json: async () => testPublicationStatus };
      }
      if (url === "/api/scenarios/delete") {
        const index = items.findIndex((item) => item.projectSlug === data.projectSlug);
        if (index >= 0) items.splice(index, 1);
        return { ok: true, json: async () => ({ status: "deleted" }) };
      }
      if (url === "/api/scenarios/delete-orphan") {
        return { ok: true, json: async () => ({ status: "deleted" }) };
      }
      if (url === "/api/import") {
        if (importFailure) return { ok: false, status: 409, json: async () => importFailure };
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
        : url.startsWith("/api/deployment-summary?") ? deploymentSummary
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
  return { get, storage, listeners, system, requests, warnings, copied, intervals, change, theme, choose, refresh, preview, render,
    navigate, location, checkChoice, inputs, sendMessage,
    setNow: (value) => vm.runInContext(`Date.now = () => ${value}`, context),
    approveSuitability: () => vm.runInContext("approveSuitability()", context),
    recoverScenario: () => vm.runInContext("recoverScenario()", context),
    legacyRecoveryText: () => vm.runInContext("recoveryText", context),
    deleteScenario: () => vm.runInContext("deleteScenario()", context),
    importInputs: () => vm.runInContext("importInputs()", context),
    previewTestPackage: (fixture) => vm.runInContext(`previewTestPackage(${Boolean(fixture)})`, context),
    openTestPublication: () => vm.runInContext("openTestPublication()", context),
    refreshTestPublication: () => vm.runInContext("refreshTestPublication()", context),
    suggest: () => vm.runInContext("suggestMatches()", context),
    compare: () => vm.runInContext("compareBriefMatches()", context),
    selectedSource: () => vm.runInContext("reuseSource", context) };
}

test("Scenario loading is visible throughout startup and does not interrupt later polling", async () => {
  assert.match(html, /id="scenarios-loading"[^>]*role="status"/);
  assert.match(html, /class="loading-spinner" aria-hidden="true"/);
  assert.match(css, /prefers-reduced-motion:[\s\S]*?\.loading-spinner \{ animation: none;/);
  let releaseCatalog;
  let releaseScenarios;
  const catalogWait = new Promise((resolve) => { releaseCatalog = resolve; });
  const scenarioLoad = { wait: new Promise((resolve) => { releaseScenarios = resolve; }) };
  const ui = await portal({ catalogWait, scenarioLoad, items: [scenario("in_progress")] });
  ui.navigate("build");
  assert.equal(ui.get("scenarios-loading").hidden, false);
  assert.equal(ui.get("active-project").disabled, true);
  assert.equal(ui.get("board").hidden, true);
  ui.navigate("hack");
  assert.equal(ui.get("scenarios-loading").hidden, false);
  assert.equal(ui.get("hack-empty").hidden, true);
  assert.equal(ui.get("hack-board").hidden, true);

  releaseCatalog();
  await new Promise(setImmediate);
  assert.equal(ui.get("scenarios-loading").hidden, false);
  releaseScenarios();
  await new Promise(setImmediate);
  assert.equal(ui.get("scenarios-loading").hidden, true);
  assert.equal(ui.get("active-project").disabled, false);
  assert.equal(ui.get("hack-empty").hidden, false);
  assert.equal(ui.get("hack-board").hidden, false);
  ui.navigate("build");
  assert.equal(ui.get("board").hidden, false);
  assert.ok(ui.get("active-project").children.some((option) => option.value === "test-scenario"));

  let releasePoll;
  scenarioLoad.wait = new Promise((resolve) => { releasePoll = resolve; });
  ui.intervals[0]();
  assert.equal(ui.get("scenarios-loading").hidden, true);
  assert.equal(ui.get("board").hidden, false);
  releasePoll();
  await new Promise(setImmediate);
});

test("Empty scenario results are distinguished from loading and errors", async () => {
  const ui = await portal();
  ui.navigate("hack");
  assert.equal(ui.get("scenarios-loading").hidden, true);
  assert.equal(ui.get("scenarios-unavailable").hidden, true);
  assert.equal(ui.get("hack-empty").hidden, false);
  assert.equal(ui.get("active-project").disabled, false);
});

test("Failed initial scenario loading reports an error and recovers on automatic retry", async () => {
  const scenarioLoad = { failure: true };
  const ui = await portal({ scenarioLoad, items: [scenario("in_progress")] });
  ui.navigate("hack");
  assert.equal(ui.get("scenarios-loading").hidden, true);
  assert.equal(ui.get("scenarios-unavailable").hidden, false);
  assert.equal(ui.get("error").hidden, false);
  assert.match(ui.get("error").textContent, /Scenarios unavailable/);
  assert.equal(ui.get("hack-empty").hidden, true);
  assert.equal(ui.get("active-project").disabled, true);
  assert.equal(ui.intervals.length, 1);
  scenarioLoad.failure = false;
  ui.intervals[0]();
  await new Promise(setImmediate);
  assert.equal(ui.get("scenarios-loading").hidden, true);
  assert.equal(ui.get("scenarios-unavailable").hidden, true);
  assert.equal(ui.get("error").hidden, true);
  assert.equal(ui.get("active-project").disabled, false);
  assert.equal(ui.get("hack-empty").hidden, false);
});

test("A startup failure before scenario loading stops the indicator", async () => {
  const ui = await portal({ catalogFailure: true });
  ui.navigate("build");
  assert.equal(ui.get("scenarios-loading").hidden, true);
  assert.equal(ui.get("scenarios-unavailable").hidden, false);
  assert.equal(ui.get("board").hidden, true);
  assert.match(ui.get("error").textContent, /Catalog unavailable/);
});

test("Skillable Deploy previews the test fixture and requires a separate publication review", async () => {
  const ui = await portal();
  ui.navigate("test");
  await ui.previewTestPackage(true);
  const previewRequest = ui.requests.find((item) => item.url === "/api/test-preview");
  assert.equal(JSON.parse(previewRequest.options.body).kind, "fixture");
  assert.equal(ui.get("test-results").hidden, false);
  assert.equal(ui.get("test-publish").disabled, true);
  for (const [id, value] of Object.entries({
    "test-account": "tester", "test-owner": "tester", "test-repository": "lab",
    "test-branch": "main", "test-destination": "new",
  })) ui.get(id).value = value;
  ui.get("test-reviewed").checked = true;
  ui.get("test-reviewed").listeners.change();
  assert.equal(ui.get("test-publish").disabled, false);
  await ui.openTestPublication();
  assert.ok(ui.requests.some((item) => item.url === "/api/test-publication"));
  assert.match(ui.get("test-publication-status").textContent, /Waiting/);
  assert.equal(ui.get("test-publication-url").hidden, true);
  ui.get("test-source").listeners.input();
  assert.equal(ui.get("test-results").hidden, true);
  assert.equal(ui.get("test-publish").disabled, true);
});

test("Skillable Deploy focuses its guidance on GitHub publication", async () => {
  const section = html.split('<section id="view-test"')[1].split('<section id="view-system"')[0];
  assert.doesNotMatch(section, /\bAzure\b/i);
  assert.match(section, /Publication does not deploy the application/);
  const ui = await portal({ testPreviewResult: {
    previewId: "a".repeat(32), eligible: true, files: [], resources: [], errors: [],
    warnings: ["Static checks do not prove Azure deployment, initialization, application behavior or Skillable import."],
  } });
  await ui.previewTestPackage(true);
  assert.match(ui.get("test-warnings").children[0].textContent, /do not prove deployment/);
  assert.doesNotMatch(ui.get("test-warnings").children[0].textContent, /\bAzure\b/i);
});

test("A saved publication review does not override an explicit page on reload", async () => {
  const ui = await portal({
    testSavedPublication: "d".repeat(32),
    hash: "#build",
  });
  assert.equal(ui.location.hash, "#build");
  assert.equal(ui.get("view-build").hidden, false);
  assert.equal(ui.get("test-publication-active").hidden, false);
  assert.equal(ui.get("test-publication-details").open, true);
  assert.match(ui.get("test-publication-active").textContent, /Restored publication review/);
  assert.match(ui.get("test-publication-status").textContent, /Waiting for a report/);
});

test("Explicit routes take precedence over saved views and pending publications", async () => {
  for (const hash of ["#create", "#build", "#hack", "#deploy", "#system"]) {
    for (const options of [{ savedView: "test" }, { testPublicationPending: true },
      { testSavedPublication: "d".repeat(32) }]) {
      const ui = await portal({ hash, ...options });
      assert.equal(ui.location.hash, hash);
      assert.equal(ui.get(`view-${hash === "#deploy" ? "test" : hash.slice(1)}`).hidden, false);
    }
  }
  const restored = await portal({ testSavedPublication: "d".repeat(32) });
  assert.equal(restored.location.hash, "#deploy");
});

test("Restored completed publication reports identify their source and start collapsed", async () => {
  for (const [source, label] of [
    [{ kind: "scenario", projectSlug: "my-scenario" }, "Scenario: my-scenario"],
    [{ kind: "fixture" }, "Test data"],
    [undefined, "Source not recorded"],
  ]) {
    const ui = await portal({ hash: "#deploy", testSavedPublication: "d".repeat(32),
      testPublicationStatus: { status: "completed", summary: "Verified.", publicationSource: source,
        url: "https://github.com/example/lab" } });
    assert.equal(ui.get("test-publication-details").hidden, false);
    assert.equal(ui.get("test-publication-details").open, false);
    assert.match(ui.get("test-publication-heading").textContent, new RegExp(label));
    assert.match(ui.get("test-publication-active").textContent, /completed/);
    assert.equal(ui.get("test-publication-url").href, "https://github.com/example/lab");
  }
});

test("A restored active publication stays open when it later completes", async () => {
  const status = { status: "running", summary: "Reviewing.", publicationSource: { kind: "fixture" } };
  const ui = await portal({ hash: "#deploy", testSavedPublication: "d".repeat(32), testPublicationStatus: status });
  assert.equal(ui.get("test-publication-details").open, true);
  status.status = "completed";
  status.summary = "Verified.";
  await ui.refreshTestPublication();
  assert.equal(ui.get("test-publication-details").open, true);
  assert.match(ui.get("test-publication-heading").textContent, /Test data/);
});

test("A launcher homepage keeps saved publication state without redirecting", async () => {
  const createSection = html.split('<section id="view-create"')[1].split('<section id="view-build"')[0];
  assert.doesNotMatch(createSection, /Skillable publication handoff or review was saved/);
  for (const options of [
    { savedView: "test" },
    { savedView: "test", testPublicationPending: true },
    { savedView: "test", testSavedPublication: "d".repeat(32) },
  ]) {
    const ui = await portal({ hash: "#create", ...options });
    assert.equal(ui.location.hash, "#create");
    assert.equal(ui.get("view-create").hidden, false);
    if (options.testSavedPublication) {
      assert.equal(ui.storage.get("fbcbuilder-test-publication"), options.testSavedPublication);
      assert.ok(ui.requests.some((request) => request.url.startsWith("/api/test-publication-status?")));
    }
    if (options.testPublicationPending) {
      assert.equal(ui.storage.get("fbcbuilder-test-publication-pending"), "true");
    }
    if (options.testSavedPublication || options.testPublicationPending) {
      ui.navigate("test");
      assert.equal(ui.get("test-publication-active").hidden, false);
      assert.match(ui.get("test-publication-active").textContent, /Restored/);
    }
  }
});

test("Deploy links use the canonical route and preserve legacy links", async () => {
  for (const hash of ["#deploy", "#test"]) {
    const ui = await portal({ hash, savedView: "build" });
    assert.equal(ui.location.hash, "#deploy");
    assert.equal(ui.get("view-test").hidden, false);
    assert.equal(ui.get("nav-test")["aria-current"], "page");
  }
  const ui = await portal({ hash: "#build" });
  ui.location.hash = "#test";
  ui.listeners.hashchange();
  assert.equal(ui.location.hash, "#deploy");
  assert.equal(ui.get("view-test").hidden, false);
  assert.equal(ui.storage.get("fbcbuilder-active-view"), "test");
});

test("Publication chat button only requests reopening the existing chat", async () => {
  const ui = await portal({ backendVersion: 32, testSavedPublication: "d".repeat(32) });
  assert.equal(ui.get("test-publication-chat").hidden, false);
  ui.get("test-publication-chat").listeners.click();
  await new Promise(setImmediate);
  const request = ui.requests.find((item) => item.url === "/api/test-publication-open");
  assert.equal(JSON.parse(request.options.body).publicationId, "d".repeat(32));
  assert.match(ui.get("test-publication-chat-status").textContent, /No message was sent/);
});

test("GitHub device login shows and copies only the current reported code", async () => {
  const status = { status: "waiting_for_user", summary: "Sign in to GitHub.", deviceCode: "ABCD-1234" };
  const ui = await portal({ backendVersion: 33, testSavedPublication: "d".repeat(32),
    testPublicationStatus: status });
  assert.equal(ui.get("test-device-login").hidden, false);
  assert.equal(ui.get("test-device-code").textContent, "ABCD-1234");
  ui.get("test-device-copy").listeners.click();
  await new Promise(setImmediate);
  assert.deepEqual(ui.copied, ["ABCD-1234"]);
  assert.match(ui.get("test-device-copy-status").textContent, /copied/i);
  assert.equal([...ui.storage.values()].includes("ABCD-1234"), false);
  delete status.deviceCode;
  status.summary = "Review publication in chat.";
  await ui.refreshTestPublication();
  assert.equal(ui.get("test-device-login").hidden, true);
  assert.equal(ui.get("test-device-code").textContent, "");
  assert.equal(ui.get("test-device-copy-status").textContent, "");
});

test("GitHub device login gives a manual-copy fallback", async () => {
  const ui = await portal({ backendVersion: 33, testSavedPublication: "d".repeat(32), clipboardFailure: true,
    testPublicationStatus: { status: "waiting_for_user", summary: "Sign in.", deviceCode: "ABCD-1234" } });
  ui.get("test-device-copy").listeners.click();
  await new Promise(setImmediate);
  assert.match(ui.get("test-device-copy-status").textContent, /copy it manually/);
});

test("Publication chat button explains when the portal needs updating", async () => {
  const ui = await portal({ backendVersion: 31, testSavedPublication: "d".repeat(32) });
  ui.get("test-publication-chat").listeners.click();
  await new Promise(setImmediate);
  assert.match(ui.get("test-publication-chat-status").textContent, /Restart the portal/);
  assert.equal(ui.requests.some((item) => item.url === "/api/test-publication-open"), false);
});

test("Test data button opens a nested file-name-only preview", async () => {
  const ui = await portal({ testPreviewResult: {
    previewId: "a".repeat(32), eligible: true,
    files: ["Challenger Assets/README.md", "Challenger Assets/payload/app.cs", "README.md"],
    resources: [], errors: [], warnings: ["Static checks are limited."], mode: "test",
  } });
  ui.get("test-fixture").listeners.click();
  await new Promise(setImmediate);
  assert.equal(JSON.parse(ui.requests.find((item) => item.url === "/api/test-preview").options.body).kind, "fixture");
  assert.equal(ui.get("test-results").hidden, false);
  assert.equal(ui.get("test-file-details").open, true);
  const [folder, rootFile] = ui.get("test-files").children;
  assert.equal(folder.children[0].tag, "details");
  assert.equal(folder.children[0].children[0].textContent, "Challenger Assets");
  assert.equal(rootFile.textContent, "README.md");
  const [readme, payload] = folder.children[0].children[1].children;
  assert.equal(readme.textContent, "README.md");
  assert.equal(payload.children[0].children[0].textContent, "payload");
  assert.equal(payload.children[0].children[1].children[0].textContent, "app.cs");
});

test("Editing the GitHub destination does not discard an in-flight package preview", async () => {
  let release;
  const wait = new Promise((resolve) => { release = resolve; });
  const ui = await portal({ testPreviewWait: wait });
  const pending = ui.previewTestPackage(true);
  ui.get("test-account").value = "tester";
  ui.get("test-account").listeners.input();
  release();
  await pending;
  assert.equal(ui.get("test-results").hidden, false);
  assert.equal(ui.get("test-file-details").open, true);
});

test("Skillable Deploy discards a preview if the URL changes while it is loading", async () => {
  let release;
  const wait = new Promise((resolve) => { release = resolve; });
  const ui = await portal({ testPreviewWait: wait });
  ui.get("test-kind").value = "https";
  ui.get("test-source").value = "https://github.com/example/repo";
  const pending = ui.previewTestPackage(false);
  ui.get("test-source").value = "https://github.com/example/other";
  ui.get("test-source").listeners.input();
  release();
  await pending;
  assert.equal(ui.get("test-results").hidden, true);
  assert.equal(ui.get("test-publish").disabled, true);
});

test("Skillable Deploy sends the selected URL and requires the current backend", async () => {
  const ui = await portal();
  ui.get("test-kind").value = "https";
  ui.get("test-source").value = "https://github.com/example/lab";
  await ui.previewTestPackage(false);
  const request = JSON.parse(ui.requests.find((item) => item.url === "/api/test-preview").options.body);
  assert.equal(request.kind, "https");
  assert.equal(request.source, "https://github.com/example/lab");
  const old = await portal({ backendVersion: 30 });
  assert.equal(old.get("test-preview").disabled, true);
  assert.match(old.get("test-status").textContent, /Restart/);
  await old.previewTestPackage(true);
  assert.equal(old.requests.some((item) => item.url === "/api/test-preview"), false);
});

test("A failed Skillable handoff cannot be overwritten by an older status poll", async () => {
  let release;
  const wait = new Promise((resolve) => { release = resolve; });
  const ui = await portal({
    testSavedPublication: "c".repeat(32), testStatusWait: wait, testPublicationFailure: true,
  });
  await ui.previewTestPackage(true);
  for (const [id, value] of Object.entries({
    "test-account": "tester", "test-owner": "tester", "test-repository": "lab",
    "test-branch": "main", "test-destination": "new",
  })) ui.get(id).value = value;
  ui.get("test-reviewed").checked = true;
  ui.get("test-reviewed").listeners.change();
  await ui.openTestPublication();
  release();
  await new Promise(setImmediate);
  assert.match(ui.get("test-publication-status").textContent, /Check the agent chat before retrying/);
  assert.equal(ui.storage.has("fbcbuilder-test-publication"), false);
});

test("ZIP import sends the selected file and explicitly hands off the imported project", async () => {
  const ui = await portal();
  ui.get("import-zip").files = [{ name: "import-test.zip", size: 3, content: "YWJj" }];
  await ui.importInputs();
  const imported = ui.requests.find((entry) => entry.url === "/api/import");
  assert.deepEqual(JSON.parse(imported.options.body), { kind: "zip", name: "import-test.zip", content: "YWJj" });
  const handoff = ui.requests.find((entry) => entry.url === "/api/handoff");
  assert.deepEqual(JSON.parse(handoff.options.body), { projectSlug: "import-test", phase: "scenario" });
});

test("Import errors stay in Create and orphan cleanup requires a separate confirmation", async () => {
  const section = html.split('<section id="view-create"')[1].split('<section id="view-build"')[0];
  assert.match(section, /id="import-error"/);
  const ui = await portal({ hash: "#create", importFailure: {
    error: "Unlinked workspace exists.",
    orphanWorkspace: { projectSlug: "import-test", path: "C:\\azd-projects\\import-test", identity: "1:2:3" },
  } });
  ui.get("import-zip").files = [{ name: "import-test.zip", size: 3, content: "YWJj" }];
  ui.get("import-form").listeners.submit({ preventDefault() {} });
  await new Promise(setImmediate);
  assert.match(ui.get("import-error").textContent, /Unlinked workspace/);
  assert.equal(ui.get("import-error").hidden, false);
  assert.equal(ui.get("error").hidden, true);
  ui.navigate("build");
  assert.equal(ui.get("view-create").hidden, true);
  assert.equal(ui.get("error").hidden, true);
  ui.navigate("create");
  ui.get("import-orphan-review").listeners.click();
  assert.equal(ui.get("orphan-path").textContent, "C:\\azd-projects\\import-test");
  assert.equal(ui.get("orphan-confirm").disabled, true);
  ui.get("orphan-confirmation").value = "import-test";
  ui.get("orphan-reviewed").checked = true;
  ui.get("orphan-confirmation").listeners.input();
  assert.equal(ui.get("orphan-confirm").disabled, true);
  ui.get("orphan-stopped").checked = true;
  ui.get("orphan-stopped").listeners.change();
  assert.equal(ui.get("orphan-confirm").disabled, false);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/scenarios/delete-orphan"), false);
  ui.get("orphan-confirm").listeners.click();
  await new Promise(setImmediate);
  const request = ui.requests.find((entry) => entry.url === "/api/scenarios/delete-orphan");
  assert.deepEqual(JSON.parse(request.options.body), { projectSlug: "import-test", confirmation: "import-test",
    expectedIdentity: "1:2:3", reviewedFolder: true, workStopped: true });
  assert.equal(ui.get("import-error").hidden, true);
  assert.match(ui.get("import-status").textContent, /retry the import/);
});

test("ZIP and folder imports accept files larger than the former 25 MiB limit", async () => {
  for (const kind of ["zip", "folder"]) {
    const ui = await portal();
    const file = { name: kind === "zip" ? "import-test.zip" : "data.csv",
      webkitRelativePath: "import-test/data.csv", size: 25 * 1024 * 1024 + 1, content: "YWJj" };
    ui.get(`import-${kind}`).files = [file];
    await ui.importInputs();
    assert.equal(ui.requests.filter((entry) => entry.url === "/api/import").length, 1);
  }
});

test("Folder imports still reject more than 1000 files", async () => {
  const ui = await portal();
  ui.get("import-folder").files = Array.from({ length: 1001 }, () => ({
    name: "file.txt", webkitRelativePath: "import-test/file.txt", size: 0, content: "",
  }));
  await assert.rejects(ui.importInputs(), /1000-file limit/);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/import"), false);
});

test("A file read failure clears the in-progress import status", async () => {
  const ui = await portal({ fileReadFailure: true });
  ui.get("import-zip").files = [{ name: "import-test.zip", size: 1 }];
  await assert.rejects(ui.importInputs(), /Cannot read import-test.zip/);
  assert.match(ui.get("import-status").textContent, /could not be confirmed/);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/import"), false);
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

test("An upload with a reviewed source keeps using the imported target and scoping handoff", async () => {
  const ui = await portal({ sourcePreview: reusePreview });
  await reviewImportSource(ui);
  ui.get("import-zip").files = [{ name: "import-test.zip", size: 3, content: "YWJj" }];
  ui.get("import-zip").listeners.change();
  await ui.importInputs();
  const imported = JSON.parse(ui.requests.find((entry) => entry.url === "/api/import").options.body);
  assert.equal(imported.name, "import-test.zip");
  assert.equal(imported.reuseSource.scenarioId, reusePreview.scenarioId);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/scenarios" && entry.options.method === "POST"), false);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/adapt"), false);
  assert.deepEqual(JSON.parse(ui.requests.find((entry) => entry.url === "/api/handoff").options.body),
    { projectSlug: "import-test", phase: "scoping" });
});

test("A reviewed source cannot be used without uploading target requirements", async () => {
  const ui = await portal({ sourcePreview: reusePreview });
  await reviewImportSource(ui);
  await assert.rejects(ui.importInputs(), /Choose a ZIP archive or input folder/);
  assert.equal(ui.requests.some((entry) => ["/api/adapt", "/api/import", "/api/handoff"]
    .includes(entry.url)), false);
  assert.doesNotMatch(html, /id="intake"|id="import-target"/);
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
  assert.match(html, /<div id="export-actions"[^>]*>[\s\S]*?id="coach-zip"[^>]*>[^<]*<\/a>\s*<\/div>/);
  assert.match(html, /id="package-folder-status"[^>]*><\/p>\s*<\/div>\s*<\/section>\s*<\/section>/);
  assert.match(css, /@media \(min-width: 1000px\)/);
  assert.match(css, /\.workspace:has\(#conversation:not\(\[hidden\]\)\)/);
  assert.match(css, /grid-template-columns: 76px minmax\(0, 1fr\) minmax\(290px, 380px\)/);
  assert.match(css, /#conversation \{ grid-column: 3; grid-row: 1; position: sticky; top: 20px/);
  assert.match(css, /max-height: calc\(100dvh - 40px\)/);
});

test("A reported decision is prominent and its milestone opens the existing chat without sending a response", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "review";
  item.progress.summary = "Review the proposed deployment scope.";
  item.stages = [{ id: "review", label: "Agent review and decision", status: "waiting_for_user",
    summary: item.progress.summary }];
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.doesNotMatch(html, /id="waiting-notice"/);
  const button = ui.get("stage-history").children[0].children[4];
  assert.equal(button.textContent, "Open VS Code chat");
  assert.match(button["aria-label"], /Agent review and decision/);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/conversation/send"), false);
  await button.listeners.click();
  const request = ui.requests.find((entry) => entry.url === "/api/chat-open");
  assert.deepEqual(JSON.parse(request.options.body), { projectSlug: "test-scenario", phase: "scenario" });
  assert.equal(ui.requests.some((entry) => entry.url === "/api/conversation/send"), false);
  item.progress.status = "running";
  item.stages[0].status = "running";
  await ui.refresh();
  assert.equal(ui.get("stage-history").children[0].children.length, 4);
});

test("A pending review offers explicit portal drafts and distinguishes earlier running reports", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "review";
  item.stages = [
    { id: "bicep", label: "Bicep", status: "running", summary: "Generating",
      updatedAtUtc: "2026-12-23T12:00:00Z" },
    { id: "review", label: "Agent review and decision", status: "waiting_for_user", summary: "Review scope",
      updatedAtUtc: "2026-12-23T12:01:00Z" },
  ];
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  const [earlier, review] = ui.get("stage-history").children;
  assert.equal(earlier.dataset.earlier, "true");
  assert.equal(earlier.children[2].textContent, "Earlier report: running");
  assert.equal(ui.get("suitability-unavailable").hidden, true);
  const actions = review.children.find((child) => child.className === "actions milestone-actions").children;
  assert.deepEqual(actions.map((button) => button.textContent),
    ["Request review details", "Request changes", "Request stop"]);
  actions[0].listeners.click();
  assert.match(ui.get("conversation-input").value, /pending decision and its options/);
  assert.match(ui.get("conversation-input").value, /Do not deploy/);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
  actions[1].listeners.click();
  assert.match(ui.get("conversation-error").textContent, /Send or clear/);
  ui.get("conversation-input").value = "";
  ui.get("conversation-input").listeners.input();
  actions[1].listeners.click();
  assert.match(ui.get("conversation-input").value, /My requested changes:/);
  ui.get("conversation-input").value = "";
  ui.get("conversation-input").listeners.input();
  actions[2].listeners.click();
  assert.match(ui.get("conversation-input").value, /stop work on this scenario/);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
  await ui.sendMessage();
  assert.match(JSON.parse(ui.requests.find((request) => request.url === "/api/conversation/send").options.body).text,
    /stop work on this scenario/);
});

test("A deployment review moves to the deployment milestone without changing the reported decision", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "architecture";
  item.progress.decision = "deployment-authorization";
  item.pendingFingerprint = "pending";
  item.stages = [
    { id: "architecture", label: "Architecture", status: "waiting_for_user", summary: "Review scope" },
    { id: "deployment", label: "Azure deployment", status: "not_reported", summary: "No report" },
  ];
  const review = { available: true, canApprove: true, path: "deployment-review.md", fingerprint: "current",
    text: "# Review" };
  const ui = await portal({ items: [item], review });
  ui.navigate("build");
  await ui.choose();
  const [architecture, deployment] = ui.get("stage-history").children;
  assert.ok(deployment.children.includes(ui.get("deployment-review")));
  assert.equal(architecture.children.includes(ui.get("deployment-review")), false);
  assert.equal(architecture.dataset.status, "waiting_for_user");
  assert.equal(deployment.dataset.status, "not_reported");
  assert.equal(ui.get("deployment-review").hidden, false);
  assert.match(ui.get("deployment-review-origin").textContent, /pending report is under Architecture/);
  const link = architecture.children.find((child) =>
    child.children?.some((entry) => entry.textContent === "Review the Azure deployment request")).children[0];
  let prevented = false;
  link.listeners.click({ preventDefault() { prevented = true; } });
  assert.equal(prevented, true);
  assert.equal(ui.get("deployment-review").scrolled, true);
  assert.equal(ui.get("deployment-review-title").focused, true);
  assert.equal(architecture.children.some((child) => child.textContent === "Continue within existing approvals"), false);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
  assert.equal(ui.get("deployment-approval-action").hidden, true);
  assert.equal(ui.get("prepare-readiness").textContent, "Ask agent to update readiness results");
});

test("A review-stage readiness request remains read-only when its review is displayed under deployment", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "review";
  item.progress.decision = "readiness-authorization";
  item.pendingFingerprint = "pending";
  item.stages = [
    { id: "deployment", label: "Azure deployment", status: "not_reported", summary: "No report" },
    { id: "review", label: "Agent review and decision", status: "waiting_for_user", summary: "Review readiness" },
  ];
  const review = { available: true, canApprove: false, canAuthorizeReadiness: true,
    path: "deployment-review.md", fingerprint: "readiness", text: "# Read-only checks" };
  const ui = await portal({ items: [item], review });
  ui.navigate("build");
  await ui.choose();
  const [deployment, reported] = ui.get("stage-history").children;
  assert.ok(deployment.children.includes(ui.get("deployment-review")));
  assert.equal(deployment.dataset.status, "not_reported");
  assert.equal(reported.dataset.status, "waiting_for_user");
  assert.equal(ui.get("readiness-approval-action").hidden, true);
  assert.equal(ui.get("deployment-approval-action").hidden, true);
  assert.match(ui.get("next-action").textContent, /under Azure deployment/i);
  assert.match(ui.get("deployment-review-origin").textContent, /Agent review and decision/);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
  item.stages = [item.stages[1]];
  await ui.refresh();
  assert.ok(ui.get("stage-history").children[0].children.includes(ui.get("deployment-review")));
  assert.equal(ui.get("deployment-review-origin").hidden, true);
});

test("An untyped deployment request asks the existing agent to prepare checks without granting authority", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "review";
  item.pendingFingerprint = "pending";
  item.stages = [
    { id: "deployment", label: "Azure deployment", status: "not_reported", summary: "No report" },
    { id: "review", label: "Agent review and decision", status: "waiting_for_user", summary: "Review proposal" },
  ];
  const review = { available: true, canApprove: false, canAuthorizeReadiness: false,
    path: "deployment-review.md", fingerprint: "review", text: "# Proposal" };
  const ui = await portal({ items: [item], review });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("prepare-readiness-action").hidden, false);
  assert.equal(ui.get("deployment-approval-action").hidden, true);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
  ui.get("prepare-readiness").listeners.click();
  await new Promise(setImmediate);
  const sends = ui.requests.filter((request) => request.url === "/api/conversation/send");
  assert.equal(sends.length, 1);
  const data = JSON.parse(sends[0].options.body);
  assert.equal(data.pendingStageFingerprint, "pending");
  assert.equal(data.pendingStage, "review");
  assert.equal(data.readinessReviewFingerprint, undefined);
  assert.equal(data.deploymentReviewFingerprint, undefined);
  assert.match(data.text, /grants no consent to checks, writes or deployment/);
  assert.match(data.text, /Do not query Azure beyond existing authority/);
  ui.get("prepare-readiness").listeners.click();
  await new Promise(setImmediate);
  assert.equal(ui.requests.filter((request) => request.url === "/api/conversation/send").length, 1);
});

test("An older server cannot expose deployment authorization even if it reports approval available", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.progress.decision = "deployment-authorization";
  item.pendingFingerprint = "pending";
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "waiting_for_user", summary: "Review" }];
  const review = { available: true, canApprove: true, path: "deployment-review.md", fingerprint: "review",
    text: "# Review" };
  const ui = await portal({ items: [item], review, backendVersion: 42 });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("deployment-approval-action").hidden, true);
  assert.equal(ui.get("prepare-readiness-action").hidden, false);
  assert.match(ui.get("next-action").textContent, /restart the portal server/i);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
});

test("A server without milestone consistency checks requires a safe restart before approval", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.progress.decision = "deployment-ready-authorization";
  item.pendingFingerprint = "pending";
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "waiting_for_user", summary: "Review" }];
  const review = { available: true, canApprove: true, path: "deployment-review.md", fingerprint: "review",
    text: "# Review" };
  const ui = await portal({ items: [item], review, backendVersion: 43 });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("deployment-approval-action").hidden, true);
  assert.match(ui.get("stage-count").textContent, /milestone consistency unavailable/i);
  assert.match(ui.get("next-action").textContent, /restart the portal server/i);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
});

test("Deployment panel labels shared System observations without claiming scenario readiness", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.pendingFingerprint = "pending";
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "waiting_for_user", summary: "Review" }];
  const ui = await portal({ items: [item], systemReady: false });
  ui.navigate("build");
  await ui.choose();
  assert.match(ui.get("deployment-system-tools").textContent, /not checked/);
  ui.get("system-consent").checked = true;
  await ui.get("system-check").listeners.click();
  await ui.get("system-identity").listeners.click();
  assert.match(ui.get("deployment-system-tools").textContent, /need attention/);
  assert.match(ui.get("deployment-system-identity").textContent, /passed/);
  assert.match(html, /They do not prove this scenario's target, access, quota, policy or what-if readiness/);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
});

test("Pre-deployment details do not expose the historical deployed-resources section or approval", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.pendingFingerprint = "pending";
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "waiting_for_user", summary: "Review what-if" }];
  const deploymentSummary = { available: true, canRespond: true, path: "06-deployment-summary.md",
    fingerprint: "summary-fingerprint", text: "# Step 5: Deployment Summary\n\n## Deployment Details\n\n"
      + "Group what-if is pending.\n\n## Deployed Resources\n\nNone." };
  const review = { available: true, canApprove: false, fingerprint: "review", path: "deployment-review.md",
    text: "# Proposed deployment" };
  const ui = await portal({ items: [item], deploymentSummary, review });
  ui.navigate("build");
  await ui.choose();
  const card = ui.get("stage-history").children[0];
  assert.ok(card.children.includes(ui.get("deployment-review")));
  assert.equal(ui.get("deployment-summary").hidden, true);
  assert.equal(ui.get("deployment-readiness-evidence").hidden, false);
  assert.match(ui.get("deployment-readiness-evidence-content").children[0].children.join(""), /what-if is pending/);
  assert.equal(ui.get("deployment-summary-action").hidden, true);
  assert.equal(card.children.some((child) => child.textContent === "Continue within existing approvals"), false);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
});

test("A readiness request does not offer deployment approval despite existing review documents", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.progress.decision = "readiness-authorization";
  item.pendingFingerprint = "pending";
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "waiting_for_user",
    summary: "May I query the selected subscription for readiness?" }];
  const deploymentSummary = { available: true, canRespond: false, path: "06-deployment-summary.md",
    fingerprint: "summary", text: "# Summary" };
  const review = { available: true, canApprove: false, path: "deployment-review.md", fingerprint: "review",
    text: "# Deployment review" };
  const ui = await portal({ items: [item], deploymentSummary, review });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("deployment-summary-action").hidden, true);
  assert.equal(ui.get("deployment-approval-action").hidden, true);
  assert.match(ui.get("next-action").textContent, /ask the agent to prepare readiness checks/);
  const card = ui.get("stage-history").children[0];
  assert.equal(card.children.some((child) => child.textContent === "Continue within existing approvals"), false);
  const actions = card.children.find((child) => child.tag === "details").children
    .find((child) => child.className === "actions milestone-actions").children;
  assert.deepEqual(actions.map((button) => button.textContent),
    ["Request review details", "Request changes", "Request stop"]);
  actions[0].listeners.click();
  await new Promise(setImmediate);
  const details = JSON.parse(ui.requests.find((request) => request.url === "/api/conversation/send").options.body);
  assert.match(details.text, /Describe the pending decision/);
  assert.match(details.text, /Do not perform operations beyond my existing authorization/);
  assert.equal(details.readinessReviewFingerprint, undefined);
  assert.equal(details.deploymentReviewFingerprint, undefined);
});

test("Secondary deployment actions remain open across status polling", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.pendingFingerprint = "pending";
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "waiting_for_user", summary: "Review" }];
  const review = { available: true, canApprove: false, path: "deployment-review.md", fingerprint: "review",
    text: "# Review" };
  const ui = await portal({ items: [item], review });
  ui.navigate("build");
  await ui.choose();
  const findDetails = () => ui.get("stage-history").children[0].children.find((child) => child.tag === "details");
  findDetails().open = true;
  findDetails().listeners.toggle();
  await ui.refresh();
  assert.equal(findDetails().open, true);
});

test("Unchanged status polls preserve deployment and brief content while updates remain visible", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.pendingFingerprint = "pending";
  item.scoping = { available: true, text: "# Brief\n\nOriginal brief." };
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "waiting_for_user", summary: "Review" }];
  const review = { available: true, canApprove: false, fingerprint: "review", path: "deployment-review.md",
    text: "# Proposed deployment" };
  const deploymentSummary = { available: true, fingerprint: "summary",
    text: "## Deployment Details\n\nWhat-if is pending." };
  const ui = await portal({ items: [item], review, deploymentSummary });
  ui.navigate("build");
  await ui.choose();
  const card = ui.get("stage-history").children[0];
  const reviewContent = ui.get("review-content").children[0];
  const evidenceContent = ui.get("deployment-readiness-evidence-content").children[0];
  const briefContent = ui.get("scoping-content").children[0];
  const outcomes = ui.get("deployment-preparation-outcomes").children[0];
  const board = ui.get("board").children[0];
  await ui.refresh();
  await ui.refresh();
  assert.equal(ui.get("stage-history").children[0], card);
  assert.equal(ui.get("review-content").children[0], reviewContent);
  assert.equal(ui.get("deployment-readiness-evidence-content").children[0], evidenceContent);
  assert.equal(ui.get("scoping-content").children[0], briefContent);
  assert.equal(ui.get("deployment-preparation-outcomes").children[0], outcomes);
  assert.equal(ui.get("board").children[0], board);
  assert.equal(ui.get("deployment-readiness-evidence").hidden, false);

  deploymentSummary.text = "## Deployment Details\n\nWhat-if passed.";
  await ui.refresh();
  assert.equal(ui.get("stage-history").children[0], card);
  assert.match(ui.get("deployment-readiness-evidence-content").children[0].children.join(""), /What-if passed/);

  item.stages[0].summary = "Readiness updated";
  item.scoping.text = "# Brief\n\nUpdated brief.";
  await ui.refresh();
  assert.match(ui.get("stage-history").children[0].children[3].textContent, /Readiness updated/);
  assert.match(ui.get("scoping-content").children[1].children.join(""), /Updated brief/);
  assert.equal(ui.requests.filter((request) => request.url === "/api/scenarios").length >= 4, true);
});

test("A scoped readiness review dispatches only read-only authorization beside its milestone", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.progress.decision = "readiness-authorization";
  item.pendingFingerprint = "pending";
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "waiting_for_user", summary: "Review checks" }];
  const review = { available: true, canApprove: false, canAuthorizeReadiness: true,
    path: "deployment-review.md", fingerprint: "readiness", text: "# Read-only checks" };
  const ui = await portal({ items: [item], review });
  ui.navigate("build");
  await ui.choose();
  const card = ui.get("stage-history").children[0];
  const reviewIndex = card.children.indexOf(ui.get("deployment-review"));
  const chatIndex = card.children.findIndex((child) => child.textContent === "Open VS Code chat");
  assert.ok(reviewIndex >= 0 && reviewIndex < chatIndex, "Reviewed authorization precedes secondary chat navigation");
  assert.equal(card.children.some((child) => child.textContent === "Continue within existing approvals"), false);
  assert.equal(ui.get("deployment-review-title").textContent, "Read-only Azure readiness authorization");
  assert.match(ui.get("next-action").textContent, /select Authorize reviewed read-only checks and continue/);
  assert.equal(ui.get("readiness-approval-action").hidden, false);
  assert.equal(ui.get("deployment-approval-action").hidden, true);
  assert.equal(ui.get("approve-readiness").disabled, true);
  ui.get("approve-readiness").listeners.click();
  await new Promise(setImmediate);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
  ui.get("readiness-confirm").checked = true;
  ui.get("readiness-confirm").listeners.change();
  ui.get("approve-readiness").listeners.click();
  await new Promise(setImmediate);
  const sent = JSON.parse(ui.requests.find((request) => request.url === "/api/conversation/send").options.body);
  assert.equal(sent.readinessReviewFingerprint, "readiness");
  assert.match(sent.text, /SHA-256 of the file's raw bytes/);
  assert.match(sent.text, /Get-FileHash -Algorithm SHA256/);
  assert.match(sent.text, /portal status updates do not invalidate this review/);
  assert.match(sent.text, /Do not require the fingerprint to be embedded in the file/);
  assert.match(sent.text, /does not authorize deployment, writes/);
  assert.equal(sent.deploymentReviewFingerprint, undefined);
  ui.get("approve-readiness").listeners.click();
  await new Promise(setImmediate);
  assert.equal(ui.requests.filter((request) => request.url === "/api/conversation/send").length, 1);
});

test("The reviewed authorization control is above the full document and names continuation", () => {
  const review = html.slice(html.indexOf('id="deployment-review"'), html.indexOf('id="scenario-handoff-status"'));
  assert.ok(review.indexOf('id="readiness-approval-action"') < review.indexOf('id="review-content"'));
  assert.ok(review.indexOf('id="deployment-approval-action"') < review.indexOf('id="review-content"'));
  assert.match(review, />Authorize reviewed read-only checks and continue<\/button>/);
  assert.match(review, />Authorize reviewed Azure deployment and continue<\/button>/);
});

test("A milestone continuation grants no new authority and is not resent on uncertain delivery", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "bicep";
  item.pendingFingerprint = "pending";
  item.stages = [{ id: "bicep", label: "Bicep", status: "waiting_for_user", summary: "Continue?" }];
  const ui = await portal({ items: [item], messageStatus: "unknown" });
  ui.navigate("build");
  await ui.choose();
  const button = ui.get("stage-history").children[0].children.find((child) =>
    child.textContent === "Continue within existing approvals");
  button.listeners.click();
  await new Promise(setImmediate);
  button.listeners.click();
  await new Promise(setImmediate);
  const sends = ui.requests.filter((request) => request.url === "/api/conversation/send");
  assert.equal(sends.length, 1);
  const sent = JSON.parse(sends[0].options.body);
  assert.equal(sent.pendingStageFingerprint, "pending");
  assert.equal(sent.pendingStage, "bicep");
  assert.match(sent.text, /grants no new Azure/);
  assert.equal(button.disabled, true);
});

test("Enter sends a chat message; Shift+Enter and IME composition do not", async () => {
  const ui = await portal({ items: [scenario("running")] });
  ui.navigate("build");
  await ui.choose();
  const input = ui.get("conversation-input");
  input.value = "Hello";
  input.listeners.input();
  let prevented = false;
  const key = (extra = {}) => ({ key: "Enter", preventDefault() { prevented = true; }, ...extra });
  input.listeners.keydown(key({ shiftKey: true }));
  input.listeners.keydown(key({ isComposing: true }));
  assert.equal(prevented, false);
  assert.equal(ui.requests.filter((request) => request.url === "/api/conversation/send").length, 0);
  input.listeners.keydown(key());
  await new Promise(setImmediate);
  assert.equal(prevented, true);
  assert.equal(ui.requests.filter((request) => request.url === "/api/conversation/send").length, 1);
});

test("An older portal backend requires restart before a deployment authorization is prepared", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.progress.decision = "deployment-ready-authorization";
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "waiting_for_user", summary: "Review" }];
  const deploymentSummary = { available: true, canRespond: true, path: "06-deployment-summary.md",
    fingerprint: "summary", text: "# Summary" };
  const review = { available: true, path: "deployment-review.md", fingerprint: "review", text: "# Review" };
  const ui = await portal({ items: [item], deploymentSummary, review, backendVersion: 34 });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("deployment-summary-action").hidden, true);
  assert.equal(ui.get("deployment-approval-action").hidden, true);
  assert.match(ui.get("next-action").textContent, /restart the portal server/i);
});

test("Deployment summary responses stop when the document or decision changes", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "waiting_for_user", summary: "Review" }];
  const deploymentSummary = { available: true, canRespond: true, path: "06-deployment-summary.md",
    fingerprint: "first", text: "# Review" };
  const ui = await portal({ items: [item], deploymentSummary });
  ui.navigate("build");
  await ui.choose();
  deploymentSummary.fingerprint = "changed";
  await ui.refresh();
  assert.equal(ui.get("summary-confirm").checked, false);
  assert.equal(ui.get("prepare-summary-response").disabled, true);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
});

test("Deployment report is hidden before completion and shown for a completed or failed attempt", async () => {
  const item = scenario("running");
  item.progress.stage = "deployment";
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "running", summary: "Preparing" }];
  const deploymentSummary = { available: true, canRespond: false, path: "06-deployment-summary.md",
    fingerprint: "first", text: "# Review" };
  const review = { available: false };
  const ui = await portal({ items: [item], deploymentSummary, review });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("deployment-summary").hidden, true);
  assert.equal(ui.get("deployment-summary-action").hidden, true);
  item.progress.status = "waiting_for_user";
  item.progress.decision = "deployment-ready-authorization";
  item.stages[0].status = "waiting_for_user";
  deploymentSummary.canRespond = true;
  Object.assign(review, { available: true, canApprove: true, path: "deployment-review.md",
    fingerprint: "review", text: "# Scope" });
  await ui.refresh();
  assert.equal(ui.get("deployment-summary-action").hidden, true);
  assert.equal(ui.get("deployment-review").hidden, false);
  assert.equal(ui.get("deployment-approval-action").hidden, false);
  assert.equal(ui.get("deployment-summary").hidden, true);
  item.progress.status = "failed";
  item.stages[0].status = "failed";
  await ui.refresh();
  assert.equal(ui.get("deployment-summary").hidden, false);
  assert.match(ui.get("deployment-summary-title").textContent, /attempt/);
  item.progress.status = "completed";
  item.stages[0].status = "completed";
  await ui.refresh();
  assert.equal(ui.get("deployment-summary").hidden, false);
  assert.equal(ui.get("deployment-summary-title").textContent, "Azure deployment report");
  item.progress.stage = "review";
  await ui.refresh();
  assert.equal(ui.get("deployment-approval-action").hidden, true);
  assert.equal(ui.get("deployment-summary-action").hidden, true);
});

test("Missing or unsupported deployment summaries give an explicit explanation", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "completed", summary: "Completed" }];
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.match(ui.get("deployment-summary-path").textContent, /not saved/);
  assert.equal(ui.get("deployment-summary-action").hidden, true);
  const old = await portal({ items: [item], backendVersion: 33 });
  old.navigate("build");
  await old.choose();
  assert.match(old.get("deployment-summary-path").textContent, /Restart the portal server/);
  assert.equal(old.requests.some((request) => request.url.startsWith("/api/deployment-summary?")), false);
});

test("Polling updates reported milestones and resolved decisions without user action", async () => {
  const item = scenario("running");
  item.progress.stage = "deployment";
  item.stages = [
    { id: "bicep", label: "Bicep", status: "unconfirmed", summary: "Earlier running report" },
    { id: "review", label: "Agent review and decision", status: "waiting_for_user", summary: "Review scope" },
    { id: "deployment", label: "Deployment", status: "running", updatedAtUtc: "2026-12-23T12:02:00Z" },
  ];
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("stage-history").children[0].children[2].textContent, "Status unconfirmed");
  item.stages[0].status = "completed";
  item.stages[1].status = "completed";
  await ui.refresh();
  assert.equal(ui.get("stage-history").children[0].children[2].textContent, "Completed");
  assert.equal(ui.get("stage-history").children[1].children[2].textContent, "Completed");
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
  assert.doesNotMatch(html, /Request milestone status update/);
});

test("Conflicting deployment reports stay visible without claiming prerequisites passed", async () => {
  const item = scenario("running");
  item.progress.stage = "deployment";
  item.stages = [
    { id: "application", label: "Application", status: "blocked", summary: "Application incomplete" },
    { id: "local-validation", label: "Local validation", status: "failed", summary: "Tests failed" },
    { id: "deployment", label: "Azure deployment", status: "running", summary: "Deployment started",
      prerequisiteConflicts: [
        { stage: "application", label: "Application", status: "blocked" },
        { stage: "local-validation", label: "Local validation", status: "failed" },
      ] },
  ];
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  const cards = ui.get("stage-history").children;
  assert.equal(cards[0].children[2].textContent, "Blocked");
  assert.equal(cards[1].children[2].textContent, "Failed");
  assert.equal(cards[2].children[2].textContent, "Needs reconciliation");
  assert.equal(cards[2].dataset.status, "unconfirmed");
  assert.match(cards[2].children[4].textContent, /Agent reported Running.*Application \(Blocked\).*Local validation \(Failed\)/);
  assert.match(cards[2].children[3].textContent, /Deployment started/);
  item.stages[2].status = "completed";
  await ui.refresh();
  assert.equal(ui.get("stage-history").children[2].children[2].textContent, "Needs reconciliation");
  assert.equal(ui.get("stage-count").textContent, "0 of 3 milestones completed");
  assert.match(ui.get("stage-history").children[2].children[4].textContent, /Agent reported Completed/);
  item.stages[2].status = "running";
  item.stages[0].status = "completed";
  item.stages[1].status = "completed";
  delete item.stages[2].prerequisiteConflicts;
  await ui.refresh();
  assert.equal(ui.get("stage-history").children[2].children[2].textContent, "Running");
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
});

test("Implementation milestones surface incomplete design without changing reported status", async () => {
  const item = scenario("running");
  item.progress.stage = "bicep";
  item.stages = [
    { id: "architecture", label: "Architecture", status: "running", summary: "Designing" },
    { id: "diagrams", label: "Diagrams", status: "blocked", summary: "Needs design review" },
    { id: "bicep", label: "Bicep", status: "running", summary: "Implementation reported" },
    { id: "application", label: "Application", status: "running", summary: "Implementation reported" },
  ];
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  for (const card of ui.get("stage-history").children.slice(2)) {
    assert.equal(card.children[2].textContent, "Running");
    assert.match(card.children.at(-1).textContent, /Architecture and diagrams must be completed/);
  }
  item.stages[0].status = "completed";
  item.stages[1].status = "completed";
  await ui.refresh();
  for (const card of ui.get("stage-history").children.slice(2)) {
    assert.equal(card.children[2].textContent, "Running");
    assert.equal(card.children.at(-1).textContent, "Implementation reported");
  }
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
});

test("The VS Code permission reminder follows the selected workflow without dispatching work", async () => {
  const second = { ...scenario("handed_off"), projectSlug: "other-scenario" };
  const ui = await portal({ items: [scenario("handed_off"), second] });
  assert.match(html, /<details id="editor-permissions"[^>]*hidden>/);
  assert.match(html, /cannot check permission settings or pending prompts/);
  assert.equal(ui.get("editor-permissions").hidden, true);
  ui.navigate("build");
  assert.equal(ui.get("editor-permissions").hidden, true);
  await ui.choose();
  assert.equal(ui.get("editor-permissions").hidden, false);
  assert.equal(ui.get("editor-permissions").open, false);
  assert.match(ui.get("next-action").textContent, /pending tool approvals/);
  ui.get("editor-permissions").open = true;
  await ui.refresh();
  assert.equal(ui.get("editor-permissions").hidden, false);
  assert.equal(ui.get("editor-permissions").open, true);
  ui.get("active-project").value = "other-scenario";
  await ui.get("active-project").listeners.change();
  assert.equal(ui.get("editor-permissions").open, false);
  for (const view of ["system", "create", "hack"]) {
    ui.navigate(view);
    assert.equal(ui.get("editor-permissions").hidden, true, view);
  }
  assert.equal(ui.requests.some((entry) => ["/api/handoff", "/api/chat-open", "/api/conversation/send"]
    .includes(entry.url)), false);
});

test("A new scenario opens the permission reminder without overriding the user's choice on refresh", async () => {
  const item = scenario("handed_off");
  item.stages = ["requirements", "architecture", "diagrams", "bicep", "application", "local-validation",
    "deployment", "live-validation", "review", "hack-content"]
    .map((id) => ({ id, label: id, status: "not_reported", summary: "No report." }));
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("editor-permissions").hidden, false);
  assert.equal(ui.get("editor-permissions").open, true);
  ui.get("editor-permissions").open = false;
  await ui.refresh();
  assert.equal(ui.get("editor-permissions").open, false);
  ui.get("editor-permissions").open = true;
  item.stages[0].status = "running";
  await ui.refresh();
  assert.equal(ui.get("editor-permissions").open, true);
  const returning = await portal({ items: [item] });
  returning.navigate("build");
  await returning.choose();
  assert.equal(returning.get("editor-permissions").hidden, false);
  assert.equal(returning.get("editor-permissions").open, false);
});

test("A new handoff highlights the first report and clears the notice when progress arrives", async () => {
  const item = scenario("handed_off");
  item.progress.summary = "Brief sent; waiting for the agent's first status report.";
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("summary-panel").dataset.handoff, "true");
  assert.equal(ui.get("handoff-heading").hidden, false);
  assert.equal(ui.get("handoff-guidance").hidden, false);
  assert.match(html, /Waiting for the first agent update/);
  assert.match(html, /does not confirm\s+the agent has started/);
  assert.match(css, /#summary-panel\[data-handoff="true"\][^{]*\{[^}]*border-left-width/);
  await ui.refresh();
  assert.equal(ui.requests.some((entry) => ["/api/handoff", "/api/chat-open", "/api/conversation/send"]
    .includes(entry.url)), false);
  item.progress = { status: "running", stage: "requirements", updatedAtUtc: new Date().toISOString(),
    summary: "Reviewing the imported requirements." };
  await ui.refresh();
  assert.equal(ui.get("summary-panel").dataset.handoff, "false");
  assert.equal(ui.get("handoff-heading").hidden, true);
  assert.equal(ui.get("handoff-guidance").hidden, true);
  assert.equal(ui.get("summary").textContent, "Reviewing the imported requirements.");
});

test("Handoff notice preserves scoping-only wording and does not hide a pending brief decision", async () => {
  const item = scenario("handed_off");
  item.progress.summary = "Brief sent for AI scoping only; answer follow-up questions in the agent chat.";
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("summary-panel").dataset.handoff, "true");
  assert.match(ui.get("summary").textContent, /scoping only/);
  item.scoping = { canRespond: true, available: true, responseCurrent: false, text: "# Scenario brief" };
  await ui.refresh();
  assert.equal(ui.get("summary-panel").dataset.handoff, "false");
  assert.equal(ui.get("handoff-guidance").hidden, true);
  assert.match(ui.get("next-action").textContent, /Review Your scenario brief/);
});

test("Handoff notice follows the selected scenario", async () => {
  const handoff = scenario("handed_off");
  const blocked = scenario("blocked");
  blocked.projectSlug = "blocked-scenario";
  blocked.progress.summary = "An explicit decision is needed.";
  const ui = await portal({ items: [handoff, blocked] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("handoff-guidance").hidden, false);
  ui.get("active-project").value = "blocked-scenario";
  await ui.get("active-project").listeners.change();
  assert.equal(ui.get("summary-panel").dataset.handoff, "false");
  assert.equal(ui.get("handoff-guidance").hidden, true);
  assert.equal(ui.get("summary").textContent, "An explicit decision is needed.");
  ui.get("active-project").value = "test-scenario";
  await ui.get("active-project").listeners.change();
  assert.equal(ui.get("handoff-guidance").hidden, false);
});

test("Reported activity, existing artifacts and incomplete milestone data do not auto-open permissions", async () => {
  for (const activity of ["running", "completed", "available", "blocked", "progress", "missing"]) {
    const item = scenario("handed_off");
    item.stages = ["requirements", "architecture", "diagrams", "bicep", "application", "local-validation",
      "deployment", "live-validation", "review"]
      .map((id) => ({ id, label: id, status: "not_reported", summary: "No report." }));
    if (activity === "progress") item.progress.stage = "architecture";
    else if (activity === "missing") item.stages.pop();
    else item.stages[1].status = activity;
    const ui = await portal({ items: [item] });
    ui.navigate("build");
    await ui.choose();
    assert.equal(ui.get("editor-permissions").open, false, activity);
  }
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

test("A stop signal offers confirmed recovery without claiming live inactivity", async () => {
  const item = scenario("running");
  item.progress.updatedAtUtc = "2026-01-01T10:00:00Z";
  item.reportedProgress = { ...item.progress };
  item.chatActivity = { status: "unknown", lastSignal: "stop", observedAtUtc: "2026-01-01T10:01:00Z" };
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.match(ui.get("updated").textContent, /Last reported stage/);
  assert.match(ui.get("chat-activity").textContent, /current state unknown.*turn stop requested/);
  assert.equal(ui.get("recover-scenario").textContent, "Check / resume in existing chat");
  assert.equal(ui.get("recover-scenario").hidden, false);
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/conversation/send").length, 0);
  await confirmRecovery(ui);
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/conversation/send").length, 1);
});

test("Recovery is invalidated if the observed chat signal changes", async () => {
  const item = scenario("running");
  item.progress.updatedAtUtc = "2026-01-01T10:00:00Z";
  item.chatActivity = { status: "unknown", lastSignal: "stop", observedAtUtc: "2026-01-01T10:01:00Z" };
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  ui.get("recover-scenario").listeners.click();
  ui.get("recovery-confirmation").value = "test-scenario";
  item.chatActivity = { status: "unknown", lastSignal: "tool", observedAtUtc: "2026-01-01T10:02:00Z" };
  await ui.refresh();
  await ui.recoverScenario();
  assert.equal(ui.requests.some((entry) => entry.url === "/api/conversation/send"), false);
  assert.equal(ui.get("recovery-confirm").disabled, true);
});

test("Old or ambiguous chat signals never imply stopped work or hide blockers", async () => {
  const item = scenario("running");
  const now = Date.now();
  item.progress.updatedAtUtc = new Date(now).toISOString();
  item.chatActivity = { status: "unknown", lastSignal: "stop", observedAtUtc: new Date(now - 1000).toISOString() };
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("scenario-status").textContent, "Building");
  assert.equal(ui.get("recover-scenario").hidden, false);
  for (const signal of ["tool", "prompt", "stop-blocked"]) {
    item.chatActivity = { status: "unknown", lastSignal: signal, observedAtUtc: new Date(now).toISOString() };
    await ui.refresh();
    assert.equal(ui.get("scenario-status").textContent, "Building", signal);
    assert.match(ui.get("chat-activity").textContent, /current state unknown/);
  }
  item.progress.status = "waiting_for_user";
  item.chatActivity.lastSignal = "stop";
  await ui.refresh();
  assert.equal(ui.get("scenario-status").textContent, "Waiting for you");
  assert.equal(ui.get("recover-scenario").hidden, true);
  item.progress.status = "blocked";
  await ui.refresh();
  assert.equal(ui.get("recover-scenario").textContent, "Recover scenario");
  assert.equal(ui.get("recover-scenario").hidden, false);
});

test("A two-minute-old signal flags unverified activity without automatically dispatching work", async () => {
  const now = Date.parse("2026-12-27T04:40:00Z");
  const item = scenario("running");
  item.progress.updatedAtUtc = new Date(now - 300000).toISOString();
  item.chatActivity = { status: "unknown", lastSignal: "tool", observedAtUtc: new Date(now - 119999).toISOString() };
  const ui = await portal({ items: [item] });
  ui.setNow(now);
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("scenario-status").textContent, "Building");
  assert.equal(ui.get("recover-scenario").hidden, false);
  ui.setNow(now + 1);
  await ui.refresh();
  assert.equal(ui.get("scenario-status").textContent, "Needs attention");
  assert.match(ui.get("recovery-help").textContent, /at least 2 minutes.*activity is unknown.*may still be working/);
  assert.match(ui.get("board").children[0].children[1].children[1].textContent, /Activity unverified/);
  assert.equal(ui.requests.some((entry) => ["/api/conversation/send", "/api/handoff"].includes(entry.url)), false);
  item.progress.status = "waiting_for_user";
  item.progress.nextAction = "Respond in the existing chat.";
  await ui.refresh();
  assert.equal(ui.get("scenario-status").textContent, "Waiting for you");
  assert.match(ui.get("agent-next-action").textContent, /Respond in the existing chat/);
  assert.equal(ui.get("recover-scenario").hidden, true);
  item.progress.status = "blocked";
  await ui.refresh();
  assert.equal(ui.get("recover-scenario").textContent, "Recover scenario");
  assert.match(ui.get("agent-next-action").textContent, /Respond in the existing chat/);
});

test("Missing chat signals still offer explicit, guarded recovery without a new chat", async () => {
  for (const dated of [true, false]) {
    const item = scenario("running");
    item.chatLinks = { scenario: true };
    if (dated) item.progress.updatedAtUtc = "2026-12-27T04:37:00Z";
    const ui = await portal({ items: [item], messageStatus: "unknown" });
    ui.setNow(Date.parse("2026-12-27T04:40:00Z"));
    ui.navigate("build");
    await ui.choose();
    assert.equal(ui.get("scenario-status").textContent, "Needs attention");
    assert.match(ui.get("recovery-help").textContent, dated ? /at least 2 minutes/ : /No dated progress report/);
    await ui.refresh();
    assert.equal(ui.requests.some((entry) => entry.url === "/api/conversation/send"), false);
    await confirmRecovery(ui);
    const sends = ui.requests.filter((entry) => entry.url === "/api/conversation/send");
    assert.equal(sends.length, 1);
    const body = JSON.parse(sends[0].options.body);
    assert.equal(body.phase, "scenario");
    assert.match(body.text, /user typed the exact scenario name test-scenario/);
    assert.equal(ui.get("recover-scenario").disabled, true);
    await ui.refresh();
    await ui.recoverScenario();
    assert.equal(ui.requests.filter((entry) => entry.url === "/api/conversation/send").length, 1);
    assert.equal(ui.requests.some((entry) => entry.url === "/api/handoff"), false);
  }
});

test("A new signal, report or decision cancels a stale-activity recovery confirmation", async () => {
  for (const change of ["signal", "reported", "decision"]) {
    const now = Date.parse("2026-12-27T04:40:00Z");
    const item = scenario("running");
    item.progress.updatedAtUtc = new Date(now - 180000).toISOString();
    item.reportedProgress = { ...item.progress };
    const ui = await portal({ items: [item] });
    ui.setNow(now);
    ui.navigate("build");
    await ui.choose();
    ui.get("recover-scenario").listeners.click();
    ui.get("recovery-confirmation").value = "test-scenario";
    ui.get("recovery-confirmation").listeners.input();
    if (change === "signal") {
      item.chatActivity = { status: "unknown", lastSignal: "tool", observedAtUtc: new Date(now).toISOString() };
    } else if (change === "reported") {
      item.reportedProgress.updatedAtUtc = new Date(now).toISOString();
    } else {
      item.progress.status = "waiting_for_user";
    }
    await ui.refresh();
    assert.equal(ui.get("recovery-confirm").disabled, true, change);
    await ui.recoverScenario();
    assert.equal(ui.requests.some((entry) => entry.url === "/api/conversation/send"), false, change);
  }
});

test("A scoping decision or continuation failure takes precedence over old activity", async () => {
  const item = scenario("running");
  item.progress.stage = "requirements";
  item.progress.updatedAtUtc = "2026-12-27T04:37:00Z";
  item.scoping = { canRespond: true, responseCurrent: true,
    response: { continuation: { status: "failed" } } };
  const ui = await portal({ items: [item] });
  ui.setNow(Date.parse("2026-12-27T04:40:00Z"));
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("scenario-status").textContent, "Needs attention");
  assert.equal(ui.get("recover-scenario").textContent, "Recover scenario");
  assert.doesNotMatch(ui.get("board").children[0].children[1].children[1].textContent, /Activity unverified/);
  item.scoping.response = { decision: "confirmed" };
  await ui.refresh();
  assert.equal(ui.get("scenario-status").textContent, "Ready to start");
  assert.equal(ui.get("recover-scenario").hidden, true);
  assert.doesNotMatch(ui.get("board").children[0].children[1].children[1].textContent, /Activity unverified/);
});

test("An older portal backend explains why chat signals are unavailable", async () => {
  const ui = await portal({ items: [scenario("running")], backendVersion: 37 });
  ui.navigate("build");
  await ui.choose();
  assert.match(ui.get("chat-activity").textContent, /restart the portal and reload/);
});

test("An older portal backend explains why blocker details may be unavailable", async () => {
  const ui = await portal({ items: [scenario("blocked")], backendVersion: 38 });
  ui.navigate("build");
  await ui.choose();
  assert.match(ui.get("agent-next-action").textContent, /Restart the portal when safe/);
});

test("Blocker actions are attributed to the agent and status check only opens the existing chat", async () => {
  const item = scenario("blocked");
  item.progress.nextAction = "Maintainer: inspect policy validation.";
  item.progress.independentWork = "Agent: continue local tests.";
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("agent-next-action").textContent,
    "Agent-reported next action: Maintainer: inspect policy validation.");
  assert.equal(ui.get("independent-work").textContent, "Agent-reported independent work: Agent: continue local tests.");
  await ui.get("check-chat-status").listeners.click();
  await new Promise(setImmediate);
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/chat-open").length, 1);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/conversation/send"), false);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/handoff"), false);
  delete item.progress.nextAction;
  delete item.progress.independentWork;
  await ui.refresh();
  assert.match(ui.get("agent-next-action").textContent, /No next action was recorded/);
  assert.equal(ui.get("independent-work").hidden, true);
});

test("Work tracking is displayed as an advisory report and never dispatches work", async () => {
  const item = scenario("running");
  item.workTracking = { items: [
    { id: "local-tests", summary: "Run local tests", state: "pending", scope: "local",
      dependsOn: ["design"], reportedReady: true },
    { id: "azure-check", summary: "Azure check", state: "blocked", scope: "azure-read",
      nextAction: "User: review access." },
  ] };
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("work-tracking").hidden, false);
  assert.match(ui.get("work-items").children[0].textContent, /reported dependencies complete/);
  assert.match(ui.get("work-items").children[0].textContent, /Dependencies: design/);
  assert.match(ui.get("work-items").children[1].textContent, /User: review access/);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/conversation/send"), false);
  item.workTracking = { items: [], error: "Invalid work record" };
  await ui.refresh();
  assert.match(ui.get("work-tracking-error").textContent, /Invalid work record/);
  assert.equal(ui.get("work-summary").hidden, false);
  assert.match(ui.get("work-summary").textContent, /Invalid work record/);
});

test("Pending work shows the next owner and a dependency-aware queue without dispatching", async () => {
  const item = scenario("pending");
  item.progress.stage = "bicep";
  item.progress.nextAction = "Agent: finish local integration.";
  item.progress.independentWork = "Agent: run independent tests.";
  item.workTracking = { summary: { completed: 0, remaining: 2, readyLocal: 1, blocked: 1 }, items: [
    { id: "integration", summary: "Integrate", state: "completed", scope: "local",
      dependsOn: ["design"], blockedBy: ["design"], reportedCompleted: false, reportedReady: false },
    { id: "design", summary: "Reconcile design", state: "pending", scope: "local",
      dependsOn: [], blockedBy: [], reportedCompleted: false, reportedReady: true },
  ] };
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("scenario-status").textContent, "Work pending");
  assert.match(ui.get("next-action").textContent, /Unfinished work is pending/);
  assert.equal(ui.get("agent-next-action").hidden, false);
  assert.match(ui.get("agent-next-action").textContent, /Agent: finish local integration/);
  assert.equal(ui.get("independent-work").hidden, false);
  assert.equal(ui.get("handoff-guidance").hidden, true);
  assert.equal(ui.get("work-summary").hidden, false);
  assert.match(ui.get("work-summary").textContent, /0 completed; 2 remaining; 1 local candidates; 1 blocked/);
  assert.match(ui.get("work-items").children[0].textContent, /^design:/);
  assert.match(ui.get("work-items").children[1].textContent, /Unresolved prerequisites: design/);
  assert.match(ui.get("work-items").children[1].textContent, /Completion needs reconciliation/);
  await ui.refresh();
  assert.equal(ui.requests.some((entry) => ["/api/conversation/send", "/api/handoff"].includes(entry.url)), false);
});

test("A partial-stage handoff is pending work, not a new brief dispatch", async () => {
  const item = scenario("handed_off");
  item.progress.stage = "bicep";
  item.progress.nextAction = "Agent: finish the remaining integration.";
  item.stages = [{ id: "bicep", label: "Infrastructure", status: "handed_off", summary: "Partial foundation" }];
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("scenario-status").textContent, "Work pending");
  assert.match(ui.get("next-action").textContent, /Partial-stage work remains pending/);
  assert.doesNotMatch(ui.get("next-action").textContent, /brief was sent|first report/);
  assert.equal(ui.get("handoff-heading").hidden, true);
  assert.equal(ui.get("handoff-guidance").hidden, true);
  assert.equal(ui.get("agent-next-action").hidden, false);
  assert.match(ui.get("stage-history").children[0].children[2].textContent,
    /handoff does not prove completion/);
  assert.equal(ui.requests.some((entry) => ["/api/conversation/send", "/api/handoff"].includes(entry.url)), false);
});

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

test("Recovery appears beside delete for building scenarios and those needing attention", async () => {
  const item = scenario("running");
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  for (const status of ["waiting_for_user", "saved", "completed"]) {
    item.progress.status = status;
    await ui.refresh();
    assert.equal(ui.get("recover-scenario").hidden, true, status);
    assert.equal(ui.get("recovery-help").hidden, true, status);
    assert.equal(ui.get("recovery-status").hidden, true, status);
  }
  for (const status of ["running", "in_progress", "blocked", "failed"]) {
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

test("Homepage cards navigate to workspace views without dispatching work", async () => {
  const ui = await portal();
  const routes = ["create", "build", "hack", "test", "system"];
  const requestCount = ui.requests.length;
  for (const route of routes) {
    const fragment = route === "test" ? "deploy" : route;
    assert.match(html, new RegExp(`<a id="flow-${route}" href="#${fragment}">`));
    ui.navigate("create");
    let prevented = false;
    ui.get(`flow-${route}`).listeners.click({ preventDefault() { prevented = true; } });
    assert.equal(prevented, true);
    assert.equal(ui.get(`view-${route}`).hidden, false);
    assert.equal(ui.get(`nav-${route}`)["aria-current"], "page");
    assert.equal(ui.location.hash, `#${fragment}`);
    if (route === "create") assert.equal(ui.get("import-heading").focused, true);
  }
  assert.equal(ui.requests.length, requestCount);
});

test("Four workflow views preserve the upload and selection without triggering execution", async () => {
  const ui = await portal({ items: [scenario("running")] });
  assert.equal(ui.get("view-create").hidden, false);
  assert.equal(ui.get("view-build").hidden, true);
  assert.equal(ui.get("project-switch").hidden, true);
  ui.get("import-zip").files = [{ name: "target.zip", size: 3, content: "YWJj" }];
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
    assert.equal(ui.get("import-zip").files[0].name, "target.zip");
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

test("Portal distinguishes its conversation from VS Code and supports light/dark styling", () => {
  assert.match(html, /id="import-submit" type="submit">Import and open scenario chat</);
  assert.match(html, /id="open-agent" type="button" hidden>Open scenario chat</);
  assert.match(html, /Create hack materials/);
  assert.match(html, /id="conversation-title">Portal conversation</);
  assert.match(html, /id="conversation-open"[^>]*>Open VS Code chat</);
  for (const value of ["system", "light", "dark"]) assert.match(html, new RegExp(`value="${value}"`));
  assert.match(css, /:root\[data-theme="dark"\]/);
  assert.match(css, /:root:not\(\[data-theme="light"\]\)/);
  assert.match(css, /\[hidden\]\s*\{\s*display:\s*none\s*!important;/);
});

test("Completed diagrams appear in a collapsed milestone viewer that stays open during polling", async () => {
  assert.match(html, /id="diagram-panel" class="brief-document"/);
  assert.match(html, /class="brief-document-title">Architecture and runtime diagrams/);
  assert.match(css, /#diagram-panel\.brief-document\s*\{[^}]*border-top:\s*6px/);
  const item = scenario("running");
  item.stages = [{ id: "diagrams", label: "Architecture and runtime diagrams", status: "completed",
    summary: "Diagrams generated", updatedAtUtc: "2026-12-27T00:00:00Z" }];
  const files = [
    { audience: "reference", path: "03-architect-diagram.png", size: 100 },
    { audience: "reference", path: "04-runtime-diagram.png", size: 200 },
  ];
  const ui = await portal({ items: [item], files });
  ui.navigate("build");
  await ui.choose();
  const panel = ui.get("diagram-panel");
  assert.equal(panel.hidden, false);
  assert.notEqual(panel.open, true);
  assert.equal(panel.parentNode, ui.get("stage-history").children[0]);
  const figures = ui.get("diagram-files").children;
  assert.equal(figures.length, 2);
  assert.equal(figures[0].children[0].textContent, "Architecture diagram");
  assert.equal(figures[0].children[1].children[0].alt, "Architecture diagram");
  assert.equal(figures[0].children[1].href,
    "/api/file?project=test-scenario&path=03-architect-diagram.png");
  assert.equal(figures[1].children[1].children[0].alt, "Runtime diagram");
  panel.open = true;
  await ui.refresh();
  assert.equal(panel.open, true);
  assert.equal(ui.get("diagram-files").children[0], figures[0]);
  assert.equal(ui.requests.some((request) => request.options.method === "POST"
    && request.url !== "/api/prerequisites/plan"), false);
});

test("Diagram viewer waits for completion and reports missing, oversized or unreadable files", async () => {
  const item = scenario("running");
  item.stages = [{ id: "diagrams", label: "Architecture and runtime diagrams", status: "running",
    summary: "Creating diagrams" }];
  const files = [{ audience: "reference", path: "03-architect-diagram.png", size: 6 * 1024 * 1024 }];
  const ui = await portal({ items: [item], files });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("diagram-panel").hidden, true);
  item.stages[0].status = "completed";
  await ui.refresh();
  assert.equal(ui.get("diagram-panel").hidden, false);
  assert.match(ui.get("diagram-files").children[0].children[1].textContent, /5 MiB preview limit/);
  assert.match(ui.get("diagram-files").children[1].children[1].textContent, /not available/);
  files[0].size = 100;
  files.push({ audience: "reference", path: "04-runtime-diagram.png", size: 100 });
  await ui.refresh();
  const figure = ui.get("diagram-files").children[0];
  const image = figure.children[1].children[0];
  image.listeners.error();
  assert.equal(image.hidden, true);
  assert.equal(figure.children[2].hidden, false);
  assert.match(figure.children[2].textContent, /Unable to load/);
});

test("Diagram viewer resets when switching scenarios", async () => {
  const first = scenario("running");
  first.stages = [{ id: "diagrams", label: "Diagrams", status: "completed", summary: "Done" }];
  const second = scenario("running");
  second.projectSlug = "second-scenario";
  second.stages = [{ id: "diagrams", label: "Diagrams", status: "completed", summary: "Done" }];
  const files = [{ audience: "reference", path: "03-architect-diagram.png", size: 100 }];
  const ui = await portal({ items: [first, second], files });
  ui.navigate("build");
  await ui.choose();
  ui.get("diagram-panel").open = true;
  ui.get("active-project").value = "second-scenario";
  await ui.get("active-project").listeners.change();
  assert.equal(ui.get("diagram-panel").open, false);
  assert.match(ui.get("diagram-files").children[0].children[1].href, /project=second-scenario/);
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
  assert.equal(hackRows[0].children[2].textContent, "Pending");
  assert.equal(hackRows[0].children[2].title, "Not started / unreported");
  assert.equal(hackRows[0].dataset.status, "not_reported");
  assert.equal(ui.get("hack-stage-count").textContent, "0 of 1 milestones completed");
  ui.navigate("hack");
  assert.equal(ui.get("view-hack").hidden, false);
  await ui.refresh();
  assert.equal(ui.get("stage-history").children.length, 3);
  assert.equal(ui.get("hack-stage-history").children.length, 1);
  const section = html.slice(html.indexOf('aria-labelledby="stage-history-title"'), html.indexOf('id="next-action"'));
  assert.match(section, /<ol id="stage-history" class="stage-history"><\/ol>/);
  assert.doesNotMatch(section, /<details/);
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
  assert.equal(rows[0].children[2].className, "tag milestone-status");
  assert.equal(rows[1].children[2].textContent, "Pending");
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
  assert.match(css, /data-status="running"\]\s*\{[^}]*box-shadow:\s*inset 4px 0 var\(--accent\)/);
  assert.match(css, /data-status="running"\] strong\s*\{[^}]*font-weight:\s*800/);
  assert.match(css, /data-status="running"\] \.milestone-status\s*\{[^}]*background:\s*var\(--accent\)/);
  assert.match(css, /data-status="not_reported"\]\s*\{[^}]*color:\s*var\(--muted\)/);
  assert.match(css, /data-status="not_reported"\] strong\s*\{[^}]*font-weight:\s*500/);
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

test("A brief awaiting confirmation is expanded with its review controls", async () => {
  const ui = await portal({ items: [scopedScenario()] });
  await ui.choose();
  assert.match(html, /<details id="scoping-notes" class="brief-document" hidden open>/);
  assert.match(html, /<summary class="brief-document-heading">/);
  assert.match(css, /font-family: "Courier New", Courier, monospace/);
  assert.equal(ui.get("scoping-notes").hidden, false);
  assert.equal(ui.get("scoping-notes").open, true);
  assert.equal(ui.get("scoping-notes").dataset.attention, "true");
  assert.match(ui.get("brief-review-cue").textContent, /Ready for your review/);
  assert.equal(ui.get("scoping-response").hidden, false);
  assert.equal(ui.get("scoping-confirm").disabled, false);
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/scoping-response").length, 0);
  await ui.get("scoping-confirm").listeners.click();
  assert.equal(ui.get("scoping-notes").dataset.attention, "false");
  assert.equal(ui.get("scoping-notes").open, false);
  assert.match(ui.get("brief-review-cue").textContent, /Brief confirmed/);
});

test("A confirmed brief stays retrievable and a revised brief opens for review", async () => {
  const item = scopedScenario();
  item.scoping.canRespond = false;
  item.scoping.responseCurrent = true;
  item.scoping.response = { decision: "confirmed", continuation: { status: "dispatched" } };
  const ui = await portal({ items: [item] });
  await ui.choose();
  assert.equal(ui.get("scoping-notes").hidden, false);
  assert.equal(ui.get("scoping-notes").open, false);
  ui.get("scoping-notes").open = true;
  await ui.refresh();
  assert.equal(ui.get("scoping-notes").open, true);
  ui.get("scoping-notes").open = false;
  await ui.refresh();
  assert.equal(ui.get("scoping-notes").open, false);
  item.scoping.fingerprint = "revised-version";
  item.scoping.responseCurrent = false;
  item.scoping.canRespond = true;
  await ui.refresh();
  assert.equal(ui.get("scoping-notes").open, true);
  assert.equal(ui.get("scoping-confirm").disabled, false);
});

test("A confirmation update does not collapse an in-progress brief edit", async () => {
  const item = scopedScenario();
  const ui = await portal({ items: [item] });
  await ui.choose();
  ui.get("scoping-modify").listeners.click();
  ui.get("scoping-changes").value = "Keep this draft.";
  ui.get("scoping-changes").listeners.input();
  item.scoping.responseCurrent = true;
  item.scoping.response = { decision: "confirmed", continuation: { status: "dispatched" } };
  await ui.refresh();
  assert.equal(ui.get("scoping-notes").open, true);
  assert.equal(ui.get("scoping-changes").value, "Keep this draft.");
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
  assert.equal(ui.get("scoping-notes").open, true);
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

test("System offers user-run setup without dispatching installation or changing diagnostics", async () => {
  const ui = await portal({ systemReady: false });
  ui.get("system-consent").checked = true;
  await ui.get("system-check").listeners.click();
  const setup = html.match(/<details id="system-setup">([\s\S]*?)<\/details>/)[1];
  const steps = [
    "python scripts\\start_portal.py --stop",
    ".\\system-tools\\Install-SystemTools.ps1 -Install -WhatIf",
    ".\\system-tools\\Install-SystemTools.ps1 -Install -AcceptPackageAgreements -Verbose",
    ".\\system-tools\\Install-SystemTools.ps1 -Mode Check",
    "python scripts\\start_portal.py</code>",
  ];
  let position = -1;
  for (const step of steps) {
    const next = setup.indexOf(step, position + 1);
    assert.ok(next > position, `Missing or misordered setup step: ${step}`);
    position = next;
  }
  assert.match(setup, /Docker installation requires separate license acceptance/);
  assert.match(setup, /even if a check remains unmet/);
  assert.match(setup, /re-run the affected diagnostics/);
  assert.doesNotMatch(setup, /<button|on(?:click|submit)=/i);
  assert.equal(ui.get("system-status").textContent, "Needs attention");
  assert.equal(ui.requests.some((item) => /install|setup|restart/.test(item.url)), false);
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
  assert.match(ui.get("next-action").textContent, /respond in the existing scenario chat/);
  item.progress.status = "running";
  await ui.refresh();
  assert.equal(ui.get("deployment-review").hidden, true);
  assert.equal(ui.get("open-agent").hidden, false);
});

test("Deployment approval sends the explicitly reviewed scope without a second send", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.progress.decision = "deployment-ready-authorization";
  item.pendingFingerprint = "pending";
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "waiting_for_user", summary: "Review scope" }];
  const review = { available: true, canApprove: true, path: "local-evidence/review/deployment-review.md",
    fingerprint: "review-fingerprint", text: "# Deployment review\n\nProposed operations and costs." };
  const ui = await portal({ items: [item], review });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("deployment-approval-action").hidden, false);
  assert.equal(ui.get("prepare-readiness-action").hidden, true);
  const card = ui.get("stage-history").children[0];
  assert.equal(card.children.some((child) => child.textContent === "Continue within existing approvals"), false);
  assert.ok(card.children.indexOf(ui.get("deployment-review"))
    < card.children.findIndex((child) => child.textContent === "Open VS Code chat"));
  assert.equal(ui.get("deployment-review-title").textContent, "Azure deployment authorization");
  assert.match(ui.get("next-action").textContent, /portal does not independently verify/);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
  ui.get("deployment-confirm").checked = true;
  ui.get("deployment-confirm").listeners.change();
  ui.get("prepare-deployment-approval").listeners.click();
  await new Promise(setImmediate);
  const send = ui.requests.find((request) => request.url === "/api/conversation/send");
  const data = JSON.parse(send.options.body);
  assert.equal(data.projectSlug, "test-scenario");
  assert.equal(data.phase, "scenario");
  assert.equal(data.deploymentReviewFingerprint, "review-fingerprint");
  assert.match(data.text, /review fingerprint: review-fingerprint/);
  assert.match(data.text, /Verify the file before editing it/);
  assert.match(data.text, /Reuse matching prior authority for unchanged targets and operations/);
  assert.match(data.text, /authorize the necessary read-only Azure readiness, quota and what-if/);
  assert.match(data.text, /does not approve separate directory operations/);
  assert.equal(ui.get("conversation-input").value, "");
  assert.match(ui.get("deployment-approval-status").textContent, /Waiting for its response/);
});

test("Deployment review highlights incomplete preparation without repeating completed milestones", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.progress.decision = "deployment-authorization";
  item.stages = [
    { id: "requirements", label: "Scenario description", status: "completed", summary: "Requirements complete" },
    { id: "architecture", label: "Architecture", status: "completed", summary: "Design complete" },
    { id: "diagrams", label: "Diagrams", status: "completed", summary: "Diagrams complete" },
    { id: "bicep", label: "Bicep infrastructure", status: "completed", summary: "Build passed" },
    { id: "application", label: "Application", status: "failed", summary: "Build failed" },
    { id: "deployment", label: "Azure deployment", status: "waiting_for_user", summary: "Review" },
  ];
  const review = { available: true, canApprove: false, path: "deployment-review.md", fingerprint: "review",
    text: "# Review" };
  const ui = await portal({ items: [item], review });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("deployment-preparation-attention").hidden, false);
  assert.deepEqual(ui.get("deployment-preparation-outcomes").children.map((entry) => entry.textContent),
    ["Application: failed - Build failed", "Local validation: not reported"]);
  assert.equal(ui.get("prepare-readiness-action").hidden, true);
  assert.equal(ui.get("deployment-approval-action").hidden, true);
  assert.match(ui.get("next-action").textContent, /all required checks passed/);
  item.stages.find((stage) => stage.id === "application").status = "completed";
  item.stages.push({ id: "local-validation", label: "Local validation", status: "completed", summary: "Passed" });
  await ui.refresh();
  assert.equal(ui.get("deployment-preparation-attention").hidden, true);
  assert.equal(ui.get("deployment-preparation-outcomes").children.length, 0);
});

test("A missing or outdated deployment review offers a non-authorizing update request", async () => {
  for (const review of [
    { available: false },
    { available: true, canApprove: false, path: "deployment-review.md", fingerprint: "review", text: "# Review" },
  ]) {
    const item = scenario("waiting_for_user");
    item.progress.stage = "deployment";
    item.progress.decision = "deployment-authorization";
    item.pendingFingerprint = "pending";
    item.stages = [{ id: "deployment", label: "Azure deployment", status: "waiting_for_user", summary: "Review" }];
    const deploymentSummary = { available: true, canRespond: true, path: "06-deployment-summary.md",
      fingerprint: "summary", text: "# Summary" };
    const ui = await portal({ items: [item], review, deploymentSummary });
    ui.navigate("build");
    await ui.choose();
    assert.equal(ui.get("prepare-readiness-action").hidden, false);
    assert.equal(ui.get("prepare-readiness").textContent, "Ask agent to update readiness results");
    assert.equal(ui.get("deployment-approval-action").hidden, true);
    assert.equal(ui.get("deployment-summary-action").hidden, true);
    assert.match(ui.get("next-action").textContent, /review is missing|all required checks passed/);
    assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
  }
});

test("Deployment approval preserves drafts and refuses stale reviews", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.progress.decision = "deployment-ready-authorization";
  const review = { available: true, canApprove: true, path: "deployment-review.md", fingerprint: "first",
    text: "# Review" };
  const ui = await portal({ items: [item], review });
  ui.navigate("build");
  await ui.choose();
  ui.get("conversation-input").value = "My existing draft";
  ui.get("conversation-input").listeners.input();
  ui.get("deployment-confirm").checked = true;
  ui.get("deployment-confirm").listeners.change();
  ui.get("prepare-deployment-approval").listeners.click();
  await new Promise(setImmediate);
  assert.equal(ui.get("conversation-input").value, "My existing draft");
  assert.equal(ui.requests.filter((request) => request.url === "/api/conversation/send").length, 1);
  review.fingerprint = "changed";
  await ui.refresh();
  assert.equal(ui.get("deployment-confirm").checked, false);
  assert.equal(ui.get("prepare-deployment-approval").disabled, true);
  assert.equal(ui.get("conversation-input").value, "My existing draft");
});

test("A changed pending decision clears confirmation even when the review file is unchanged", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "deployment";
  item.progress.decision = "deployment-ready-authorization";
  item.pendingFingerprint = "pending";
  item.stages = [{ id: "deployment", label: "Azure deployment", status: "waiting_for_user", summary: "Review" }];
  const review = { available: true, canApprove: true, path: "deployment-review.md", fingerprint: "same",
    text: "# Review" };
  const ui = await portal({ items: [item], review });
  ui.navigate("build");
  await ui.choose();
  ui.get("deployment-confirm").checked = true;
  ui.get("deployment-confirm").listeners.change();
  item.progress.decision = "readiness-authorization";
  review.canApprove = false;
  review.canAuthorizeReadiness = true;
  await ui.refresh();
  assert.equal(ui.get("deployment-confirm").checked, false);
  assert.equal(ui.get("deployment-approval-action").hidden, true);
  assert.equal(ui.get("readiness-approval-action").hidden, false);
  assert.equal(ui.requests.some((request) => request.url === "/api/conversation/send"), false);
});

test("Deployment approval requires a scenario chat and is not offered for suitability review", async () => {
  const item = scenario("waiting_for_user");
  item.progress.stage = "architecture";
  const review = { available: true, path: "deployment-review.md", fingerprint: "first", text: "# Review" };
  const ui = await portal({ items: [item], review, conversation: { canSend: false, messages: [] } });
  ui.navigate("build");
  await ui.choose();
  ui.get("prepare-deployment-approval").listeners.click();
  assert.match(ui.get("deployment-approval-status").textContent, /open its existing conversation/);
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
  assert.equal(sends.length, 1);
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
  assert.equal(card.children[2].textContent, "Status unconfirmed");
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
