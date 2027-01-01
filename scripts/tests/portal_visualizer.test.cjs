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

async function portal({ saved = null, dark = false, storageError = null, sessionError = null,
  sessionData = new Map(), items = [], files = [],
  patterns = catalogPatterns, backendVersion = 51, review = { available: false },
  deploymentSummary = { available: false },
  suitability = { available: false }, fileText = "",
  systemReady = true, systemFailure = false, identityFailure = false, handoffFailure = false,
  scopingFailure = false, scopingWait = null, hash = "", conversation = { messages: [], canSend: true },
  messageStatus = "dispatched", messageWait = null, messageHttpStatus = null, workflowDecision = {},
  recommendations = { matches: [], errors: [] },
  recommendationWait = null, recommendationFailure = false, sourcePreview = null, sourceFailure = false,
  saveFailure = null, fileReadFailure = false, filePreviewFailure = false, importFailure = null, importWarnings = [],
  testPreviewWait = null, testSavedPublication = null,
  savedView = null, testPublicationPending = false,
  scenarioLoad = {}, catalogFailure = false, catalogWait = null,
  testStatusWait = null, testPublicationFailure = false, connectionFailure = null, refreshAck = true,
  azdAccount = "user@example.test", azureTenant = "tenant-one", azdTenant = "tenant-one", omitTenant = false,
  diagnosticFailure = false, diagnosticResult = {
    tool: { status: "available", detail: "CLI is available on the portal PATH." },
    network: [
      { endpoint: "Sign-in", url: "https://login.example.test/", status: "failed", detail: "DNS lookup failed." },
      { endpoint: "Management", url: "https://management.example.test/", status: "responded", detail: "HTTP 400." },
    ],
    authentication: { status: "not_verified", detail: "The authentication check did not complete." },
  },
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
  const eventStreams = [];
  const location = { hash, reloads: 0, reload() { this.reloads++; } };
  let systemReport = null;
  let systemIdentity = null;
  const findElement = (id) => {
    const find = (element) => element.id === id ? element
      : element.children.filter((child) => child instanceof Element).map(find).find(Boolean);
    const element = [...elements.values()].map(find).find(Boolean) || get(id);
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
    sessionStorage: {
      getItem(key) { if (sessionError) throw sessionError; return sessionData.get(key) ?? null; },
      setItem(key, value) { if (sessionError) throw sessionError; sessionData.set(key, value); },
      removeItem(key) { if (sessionError) throw sessionError; sessionData.delete(key); },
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
    EventSource: class {
      constructor(url) { this.url = url; this.listeners = {}; eventStreams.push(this); }
      addEventListener(name, handler) { this.listeners[name] = handler; }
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
      if (url === "/api/portal-tab/acknowledge") {
        return { ok: true, json: async () => ({ accepted: refreshAck }) };
      }
      if (url.startsWith("/api/file?") && filePreviewFailure) {
        return { ok: false, status: 404 };
      }
      if (url === "/api/catalog") {
        if (catalogWait) await catalogWait;
        if (catalogFailure) return { ok: false, json: async () => ({ error: "Catalog unavailable." }) };
      }
      if (url === "/api/connections/check") {
        if (connectionFailure === data.service) {
          return { ok: false, status: 400, json: async () => ({ error: "CLI unavailable." }) };
        }
        return { ok: true, json: async () => data.service === "azure"
          ? { account: "user@example.test", subscription: "Test subscription",
            ...(omitTenant ? {} : { tenantId: azureTenant }) }
          : data.service === "azd" ? { account: azdAccount, ...(omitTenant ? {} : { tenantId: azdTenant }) }
            : { account: "test-user" } };
      }
      if (url === "/api/connections/chat") {
        return { ok: true, json: async () => ({ message: "Sign-in request sent to VS Code. Check again." }) };
      }
      if (url === "/api/connections/diagnose") {
        if (diagnosticFailure) {
          return { ok: false, status: 500, json: async () => ({ error: "Diagnostics unavailable." }) };
        }
        return { ok: true, json: async () => diagnosticResult };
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
          projectSlug: "import-test", intakeMode: data.reuseSource ? "scope" : "build", intakeWarnings: importWarnings,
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
      if (url === "/api/workflow/decision") {
        if (workflowDecision.wait) await workflowDecision.wait;
        if (workflowDecision.httpStatus) return { ok: false, status: workflowDecision.httpStatus,
          json: async () => ({ error: "The workflow review changed." }) };
        return { ok: true, json: async () => ({ status: workflowDecision.status || "dispatched",
          error: workflowDecision.error }) };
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
  return { get: findElement, storage, listeners, system, requests, warnings, copied, intervals, eventStreams,
    change, theme, choose, refresh,
    preview, render,
    navigate, location, checkChoice, inputs, sendMessage,
    connectionAction: (service, action) => vm.runInContext(
      `connectionAction(${JSON.stringify(service)}, ${JSON.stringify(action)})`, context),
    diagnoseConnection: (service) => vm.runInContext(`diagnoseConnection(${JSON.stringify(service)})`, context),
    setNow: (value) => vm.runInContext(`Date.now = () => ${value}`, context),
    approveSuitability: () => vm.runInContext("approveSuitability()", context),
    approveWorkflow: (kind) => vm.runInContext(
      `approveWorkflow([...workflowControls.keys()].find(key => key.includes(":${kind}:")))`, context),
    selectSlug: (slug) => vm.runInContext(`select(${JSON.stringify(slug)})`, context),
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

test("Existing tab requests confirmation before discarding drafts on refresh", async () => {
  const ui = await portal({ backendVersion: 53 });
  assert.equal(ui.eventStreams.length, 1);
  assert.equal(ui.eventStreams[0].url, "/api/portal-tab/events");
  await ui.eventStreams[0].listeners["refresh-request"]({ data: "request-id" });
  assert.equal(ui.get("portal-refresh-request").hidden, false);
  assert.equal(ui.location.reloads, 0);
  ui.get("portal-refresh-dismiss").listeners.click();
  assert.equal(ui.get("portal-refresh-request").hidden, true);
  await ui.eventStreams[0].listeners["refresh-request"]({ data: "another-request" });
  ui.get("portal-refresh-confirm").listeners.click();
  assert.equal(ui.location.reloads, 1);
  assert.match(html, /Refreshing this page discards unsaved drafts/);

  const expired = await portal({ backendVersion: 53, refreshAck: false });
  await expired.eventStreams[0].listeners["refresh-request"]({ data: "expired" });
  assert.equal(expired.get("portal-refresh-request").hidden, true);
  assert.equal(expired.location.reloads, 0);
});

test("Connection checks and sign-in chats are independently requested", async () => {
  const summary = html.match(/<details class="connections" open>\s*<summary>([\s\S]*?)<\/summary>/);
  assert.ok(summary, "Connection statuses must remain visible in the collapsible summary");
  for (const service of ["azure", "azd", "github"]) {
    assert.match(summary[1], new RegExp(`id="connection-${service}-indicator"[\\s\\S]*?data-state="unknown" role="img" aria-label="[^"]+">\\?`));
  }
  const ui = await portal();
  assert.equal(ui.requests.some((entry) => entry.url.startsWith("/api/connections/")), false);
  await ui.connectionAction("azure", "check");
  assert.match(ui.get("connection-azure-status").textContent, /user@example\.test.*Test subscription/);
  assert.equal(ui.get("connection-azure-indicator").dataset.state, "connected");
  assert.equal(ui.get("connection-azure-indicator").textContent, "✓");
  assert.equal(ui.get("connection-azure-indicator")["aria-label"], "Azure: last connection check passed");
  await ui.connectionAction("github", "check");
  assert.match(ui.get("connection-github-status").textContent, /test-user/);
  assert.equal(ui.get("connection-github-indicator").dataset.state, "connected");
  await ui.connectionAction("azure", "chat");
  assert.match(ui.get("connection-azure-status").textContent, /Check again/);
  assert.equal(ui.get("connection-azure-indicator").dataset.state, "unknown");
  assert.equal(ui.get("connection-azure-indicator").textContent, "?");
  assert.equal(ui.get("connection-azure-indicator")["aria-label"], "Azure: not checked");
  const requests = ui.requests.filter((entry) => entry.url.startsWith("/api/connections/"));
  assert.deepEqual(requests.map((entry) => [entry.url, JSON.parse(entry.options.body).service]), [
    ["/api/connections/check", "azure"], ["/api/connections/check", "github"],
    ["/api/connections/chat", "azure"],
  ]);
  const old = await portal({ backendVersion: 50 });
  assert.equal(old.get("connection-github-chat").disabled, true);
  assert.match(old.get("connection-support").textContent, /Restart/);
});

test("On-demand diagnostics show separate results, persist per tab and are invalidated by sign-in", async () => {
  const sessionData = new Map();
  const ui = await portal({ backendVersion: 55, sessionData });
  assert.equal(ui.requests.some((entry) => entry.url.startsWith("/api/connections/")), false);
  for (const service of ["azure", "azd", "github"]) {
    assert.equal(ui.get(`connection-${service}-diagnose`).disabled, false);
    await ui.diagnoseConnection(service);
    const text = ui.get(`connection-${service}-diagnostics`).textContent;
    assert.match(text, /Tool \(available\)/);
    assert.match(text, /Network - Sign-in.*failed.*DNS lookup failed/);
    assert.match(text, /Network - Management.*responded.*HTTP 400/);
    assert.match(text, /Authentication \(not verified\)/);
    assert.notEqual(ui.get(`connection-${service}-indicator`).dataset.state, "connected");
  }
  assert.deepEqual(ui.requests.filter((entry) => entry.url === "/api/connections/diagnose")
    .map((entry) => JSON.parse(entry.options.body).service), ["azure", "azd", "github"]);
  const reloaded = await portal({ backendVersion: 55, sessionData });
  assert.match(reloaded.get("connection-azd-diagnostics").textContent, /Last diagnosis.*results may have changed/);
  assert.equal(reloaded.requests.some((entry) => entry.url.startsWith("/api/connections/")), false);
  await reloaded.connectionAction("azure", "chat");
  assert.equal(sessionData.has("fbcbuilder-connection-diagnostic-azure"), false);
  assert.equal(sessionData.has("fbcbuilder-connection-diagnostic-azd"), false);
  assert.equal(sessionData.has("fbcbuilder-connection-diagnostic-github"), true);
  assert.match(reloaded.get("connection-azd-diagnostics").textContent, /Diagnose again/);
});

test("Diagnostics failures are explicit and older backends do not offer diagnostics", async () => {
  const old = await portal({ backendVersion: 54 });
  assert.equal(old.get("connection-azure-diagnose").disabled, true);
  assert.match(old.get("connection-support").textContent, /Restart.*diagnostics/);
  await old.diagnoseConnection("azure");
  assert.equal(old.requests.some((entry) => entry.url === "/api/connections/diagnose"), false);

  const sessionData = new Map();
  const ui = await portal({ backendVersion: 55, sessionData, diagnosticFailure: true });
  sessionData.set("fbcbuilder-connection-diagnostic-github", "{}");
  await ui.diagnoseConnection("github");
  assert.match(ui.get("connection-github-diagnostics").textContent, /Diagnostics could not complete/);
  assert.equal(ui.get("connection-github-diagnose").disabled, false);
  assert.equal(sessionData.has("fbcbuilder-connection-diagnostic-github"), false);

  const invalid = await portal({ backendVersion: 55, diagnosticResult: {}, sessionData });
  await invalid.diagnoseConnection("github");
  assert.match(invalid.get("connection-github-diagnostics").textContent, /response was incomplete/);
});

test("Azure and azd account checks warn about mismatches and invalidate stale comparisons", async () => {
  const sessionData = new Map();
  const ui = await portal({ backendVersion: 54, azdAccount: "other@example.test", sessionData });
  assert.equal(ui.get("connection-azd-check").disabled, false);
  assert.equal(ui.requests.some((entry) => entry.url.startsWith("/api/connections/")), false);
  await ui.connectionAction("azure", "check");
  await ui.connectionAction("azd", "check");
  assert.match(ui.get("connection-azd-status").textContent, /other@example\.test/);
  assert.equal(ui.get("connection-azd-indicator").dataset.state, "connected");
  assert.equal(ui.get("connection-account-warning").hidden, false);
  assert.match(ui.get("connection-account-match").textContent, /Warning:.*account names differ/);
  assert.match(ui.get("connection-azd-status").textContent, /tenant: tenant-one/);
  const reloaded = await portal({ backendVersion: 54, sessionData });
  assert.equal(reloaded.get("connection-account-warning").hidden, false);
  await reloaded.connectionAction("azure", "chat");
  assert.equal(reloaded.get("connection-account-warning").hidden, true);
  assert.equal(reloaded.get("connection-azd-indicator").dataset.state, "unknown");
  assert.equal(sessionData.has("fbcbuilder-connection-azure"), false);
  assert.equal(sessionData.has("fbcbuilder-connection-azd"), false);

  const matching = await portal({ backendVersion: 54, azdAccount: "USER@example.test" });
  await matching.connectionAction("azure", "check");
  await matching.connectionAction("azd", "check");
  assert.equal(matching.get("connection-account-warning").hidden, true);
  assert.match(matching.get("connection-account-match").textContent, /accounts and observed tenants match/);
  await matching.connectionAction("azd", "chat");
  assert.equal(matching.get("connection-azure-indicator").dataset.state, "connected");
  assert.match(matching.get("connection-account-match").textContent, /Check Azure and azd/);

  const unsupported = await portal({ backendVersion: 53, omitTenant: true });
  assert.equal(unsupported.get("connection-azd-check").disabled, true);
  assert.match(unsupported.get("connection-support").textContent, /Restart.*azd/);
  await unsupported.connectionAction("azure", "check");
  assert.equal(unsupported.get("connection-azure-indicator").dataset.state, "connected");
});

test("Different tenants are warned about independently of matching account names", async () => {
  const ui = await portal({ backendVersion: 54, azureTenant: "tenant-one", azdTenant: "tenant-two" });
  await ui.connectionAction("azure", "check");
  await ui.connectionAction("azd", "check");
  assert.equal(ui.get("connection-account-warning").hidden, false);
  assert.match(ui.get("connection-account-match").textContent, /Warning:.*tenants differ/);
  assert.match(ui.get("connection-azure-status").textContent, /tenant: tenant-one/);
  assert.match(ui.get("connection-azd-status").textContent, /tenant: tenant-two/);
  const missing = await portal({ backendVersion: 54, omitTenant: true });
  await missing.connectionAction("azd", "check");
  assert.equal(missing.get("connection-azd-indicator").dataset.state, "failed");
  assert.match(missing.get("connection-azd-status").textContent, /valid account and tenant/);
  const olderResult = new Map([["fbcbuilder-connection-azure", JSON.stringify({
    state: "connected", checkedAt: new Date().toISOString(), account: "user@example.test",
    subscription: "Test subscription",
  })]]);
  const restored = await portal({ backendVersion: 54, sessionData: olderResult });
  assert.notEqual(restored.get("connection-azure-indicator").dataset.state, "connected");
  assert.match(restored.get("connection-azure-status").textContent, /invalid; check again/);
});

test("A failed azd check does not claim account compatibility", async () => {
  const ui = await portal({ backendVersion: 54, connectionFailure: "azd" });
  await ui.connectionAction("azure", "check");
  await ui.connectionAction("azd", "check");
  assert.equal(ui.get("connection-azd-indicator").dataset.state, "failed");
  assert.equal(ui.get("connection-account-warning").hidden, true);
  assert.match(ui.get("connection-account-match").textContent, /Check Azure and azd/);
});

test("A failed connection check remains visible without changing the other account", async () => {
  const ui = await portal({ connectionFailure: "azure" });
  await ui.connectionAction("github", "check");
  await ui.connectionAction("azure", "check");
  assert.match(ui.get("connection-azure-status").textContent, /Connection check failed: CLI unavailable/);
  assert.equal(ui.get("connection-azure-indicator").dataset.state, "failed");
  assert.equal(ui.get("connection-azure-indicator").textContent, "!");
  assert.equal(ui.get("connection-azure-indicator")["aria-label"], "Azure: last connection check failed");
  assert.match(ui.get("connection-github-status").textContent, /test-user/);
  assert.equal(ui.get("connection-github-indicator").dataset.state, "connected");
});

test("Connection observations survive reload only in the same tab and are invalidated by sign-in", async () => {
  const sessionData = new Map();
  const first = await portal({ sessionData, connectionFailure: "github" });
  await first.connectionAction("azure", "check");
  await first.connectionAction("github", "check");
  const saved = JSON.parse(sessionData.get("fbcbuilder-connection-azure"));
  assert.equal(saved.account, "user@example.test");
  assert.equal(saved.subscription, "Test subscription");
  assert.ok(saved.checkedAt);
  assert.deepEqual(Object.keys(JSON.parse(sessionData.get("fbcbuilder-connection-github"))).sort(),
    ["checkedAt", "state"]);
  const reloaded = await portal({ sessionData });
  assert.equal(reloaded.get("connection-azure-indicator").dataset.state, "connected");
  assert.match(reloaded.get("connection-azure-status").textContent, /Last checked.*may have changed/);
  assert.equal(reloaded.get("connection-github-indicator").dataset.state, "failed");
  assert.match(reloaded.get("connection-github-status").textContent, /Last connection check failed/);
  assert.equal(reloaded.requests.some((entry) => entry.url.startsWith("/api/connections/")), false);
  await reloaded.connectionAction("azure", "chat");
  assert.equal(sessionData.has("fbcbuilder-connection-azure"), false);
  const otherTab = await portal();
  assert.notEqual(otherTab.get("connection-azure-indicator").dataset.state, "connected");
});

test("Invalid or unavailable tab storage is reported without inventing a connection", async () => {
  const invalid = await portal({ sessionData: new Map([["fbcbuilder-connection-azure", "{"]]) });
  assert.match(invalid.get("connection-azure-status").textContent, /invalid; check again/);
  assert.notEqual(invalid.get("connection-azure-indicator").dataset.state, "connected");
  const blocked = await portal({ sessionError: { name: "SecurityError" } });
  await blocked.connectionAction("github", "check");
  assert.equal(blocked.get("connection-github-indicator").dataset.state, "connected");
  assert.match(blocked.get("connection-support").textContent, /cannot be saved/);
});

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
  assert.equal(ui.get("flow-summary").hidden, true);
  ui.navigate("hack");
  assert.equal(ui.get("scenarios-loading").hidden, false);
  assert.equal(ui.get("hack-empty").hidden, true);
  assert.equal(ui.get("flow-empty").hidden, true);

  releaseCatalog();
  await new Promise(setImmediate);
  assert.equal(ui.get("scenarios-loading").hidden, false);
  releaseScenarios();
  await new Promise(setImmediate);
  assert.equal(ui.get("scenarios-loading").hidden, true);
  assert.equal(ui.get("active-project").disabled, false);
  assert.equal(ui.get("hack-empty").hidden, false);
  ui.navigate("flow");
  assert.equal(ui.get("board").hidden, false);
  assert.equal(ui.get("flow-summary").hidden, false);
  assert.equal(ui.get("flow-empty").hidden, true);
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
  ui.get("import-zip").listeners.change();
  assert.equal(ui.get("import-name").value, "import-test");
  assert.equal(ui.get("import-identifier").textContent, "Identifier: import-test");
  await ui.importInputs();
  const imported = ui.requests.find((entry) => entry.url === "/api/import");
  assert.deepEqual(JSON.parse(imported.options.body), {
    kind: "zip", name: "import-test.zip", projectSlug: "import-test", content: "YWJj",
  });
  const handoff = ui.requests.find((entry) => entry.url === "/api/handoff");
  assert.deepEqual(JSON.parse(handoff.options.body), { projectSlug: "import-test", phase: "scenario" });
});

test("An import with metadata issues shows the warning without preventing handoff", async () => {
  const ui = await portal({ importWarnings: ["Review invalid intake metadata."] });
  ui.get("import-zip").files = [{ name: "import-test.zip", size: 3, content: "YWJj" }];
  ui.get("import-zip").listeners.change();
  await ui.importInputs();
  assert.match(ui.get("error").textContent, /Imported with metadata needing review.*Review invalid/);
  assert.equal(ui.get("error").hidden, false);
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/handoff").length, 1);
});

test("Import errors stay in Create and orphan cleanup requires a separate confirmation", async () => {
  const section = html.split('<section id="view-create"')[1].split('<section id="view-build"')[0];
  const form = section.split('<form id="import-form">')[1].split("</form>")[0];
  assert.match(form, /id="import-submit"[\s\S]*id="import-error"[\s\S]*id="import-status"/);
  assert.match(form, /id="import-orphan-review"/);
  const ui = await portal({ hash: "#create", importFailure: {
    error: "Unlinked workspace exists.",
    orphanWorkspace: { projectSlug: "import-test", path: "C:\\azd-projects\\import-test", identity: "1:2:3" },
  } });
  ui.get("import-zip").files = [{ name: "import-test.zip", size: 3, content: "YWJj" }];
  ui.get("import-zip").listeners.change();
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
    ui.get("import-name").value = "import-test";
    await ui.importInputs();
    assert.equal(ui.requests.filter((entry) => entry.url === "/api/import").length, 1);
  }
});

test("Folder imports still reject more than 1000 files", async () => {
  const ui = await portal();
  ui.get("import-folder").files = Array.from({ length: 1001 }, () => ({
    name: "file.txt", webkitRelativePath: "import-test/file.txt", size: 0, content: "",
  }));
  ui.get("import-name").value = "import-test";
  await assert.rejects(ui.importInputs(), /1000-file limit/);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/import"), false);
});

test("A file read failure clears the in-progress import status", async () => {
  const ui = await portal({ fileReadFailure: true });
  ui.get("import-zip").files = [{ name: "import-test.zip", size: 1 }];
  ui.get("import-name").value = "import-test";
  await assert.rejects(ui.importInputs(), /Cannot read import-test.zip/);
  assert.match(ui.get("import-status").textContent, /could not be confirmed/);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/import"), false);
});

test("The banner names the hack type, project and current stage", async () => {
  const item = { ...scenario("running"), hackType: { id: "fbc", name: "FBC - AI Apps (Azure)" } };
  item.progress.stage = "bicep";
  const ui = await portal({ items: [item] });
  assert.equal(ui.get("banner-project").textContent, "No project selected");
  await ui.choose();
  assert.equal(ui.get("banner-type").textContent, "FBC - AI Apps (Azure)");
  assert.equal(ui.get("banner-project").textContent, "Test scenario");
  assert.equal(ui.get("banner-stage").textContent, "Azure infrastructure - Running");
});

test("Folder import retains relative paths and requires a reviewed reuse source", async () => {
  const ui = await portal();
  ui.get("import-folder").files = [{
    name: "01-requirements.md", webkitRelativePath: "import-test/demo-deploy-intake/01-requirements.md",
    size: 3, content: "YWJj",
  }];
  ui.get("import-folder").listeners.change();
  ui.get("import-source").value = "source";
  await assert.rejects(ui.importInputs(), /Review the selected source/);
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/import").length, 0);
  ui.get("import-source").value = "";
  await ui.importInputs();
  assert.deepEqual(JSON.parse(ui.requests.find((entry) => entry.url === "/api/import").options.body), {
    kind: "folder", name: "import-test", projectSlug: "import-test", files: [{
      path: "import-test/demo-deploy-intake/01-requirements.md", content: "YWJj",
    }],
  });
});

test("Scenario names produce a visible identifier independently of the selected input name", async () => {
  const ui = await portal();
  ui.get("import-folder").files = [{
    name: "01-requirements.md", webkitRelativePath: "Output Folder/demo-deploy-intake/01-requirements.md",
    size: 3, content: "YWJj",
  }];
  ui.get("import-folder").listeners.change();
  assert.equal(ui.get("import-name").value, "");
  await assert.rejects(ui.importInputs(), /Enter a scenario name/);
  ui.get("import-name").value = "Retail  Assistant";
  ui.get("import-name").listeners.input();
  assert.equal(ui.get("import-identifier").textContent, "Identifier: retail-assistant");
  await ui.importInputs();
  const payload = JSON.parse(ui.requests.find((entry) => entry.url === "/api/import").options.body);
  assert.equal(payload.name, "Output Folder");
  assert.equal(payload.projectSlug, "retail-assistant");
  assert.equal(payload.files[0].path, "Output Folder/demo-deploy-intake/01-requirements.md");
});

test("Invalid and overlong scenario identifiers are rejected before import", async () => {
  const ui = await portal();
  ui.get("import-zip").files = [{ name: "Output.zip", size: 3, content: "YWJj" }];
  for (const name of ["bad/name", "bad--name", "a".repeat(41)]) {
    ui.get("import-name").value = name;
    ui.get("import-name").listeners.input();
    assert.match(ui.get("import-identifier").textContent, /Invalid identifier/);
    await assert.rejects(ui.importInputs(), /valid identifier/);
  }
  assert.equal(ui.requests.some((entry) => entry.url === "/api/import"), false);
});

test("Selecting a different input preserves a manually entered scenario name", async () => {
  const ui = await portal();
  ui.get("import-zip").files = [{ name: "first.zip" }];
  ui.get("import-zip").listeners.change();
  ui.get("import-name").value = "My Scenario";
  ui.get("import-name").listeners.input();
  ui.get("import-zip").files = [{ name: "second.zip" }];
  ui.get("import-zip").listeners.change();
  assert.equal(ui.get("import-name").value, "My Scenario");
  assert.equal(ui.get("import-identifier").textContent, "Identifier: my-scenario");
});

test("Replacing an automatically named input with an invalid name clears the old name", async () => {
  const ui = await portal();
  ui.get("import-zip").files = [{ name: "first.zip" }];
  ui.get("import-zip").listeners.change();
  ui.get("import-zip").files = [{ name: "Another Input.zip" }];
  ui.get("import-zip").listeners.change();
  assert.equal(ui.get("import-name").value, "");
  assert.match(ui.get("import-identifier").textContent, /enter a scenario name/i);
});

test("Older portal backends cannot accept a new import", async () => {
  const ui = await portal({ backendVersion: 49 });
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
    assert.match(card.children.at(-1).textContent, /Architecture must be completed before implementation/);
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

test("Before you begin includes sign-in, permission and model guidance alongside the existing reminder", () => {
  const before = html.match(/<details class="help-details"><summary>Before you begin<\/summary>([\s\S]*?)<\/details>/);
  const reminder = html.match(/<details id="editor-permissions"[\s\S]*?<\/details>/);
  assert.ok(before);
  assert.ok(reminder);
  assert.match(before[1], /sign in to <strong>Azure<\/strong>, <strong>azd<\/strong> and\s+<strong>GitHub<\/strong>/);
  assert.match(before[1], /<strong>high-performing model<\/strong>/);
  for (const section of [before[1], reminder[0]]) {
    assert.match(section, /Manual approvals|manual permissions/i);
    assert.match(section, /Allow all/);
    assert.match(section, /destructive actions/);
    assert.match(section, /not required/);
    assert.match(section, /high-performing model/);
  }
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
  assert.equal(ui.get("handoff-permissions").hidden, false);
  assert.match(html, /Tool approval may be pending.*cannot detect permission prompts/);
  assert.match(html, /Check VS Code permissions/);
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
  assert.equal(ui.get("handoff-permissions").hidden, true);
  assert.equal(ui.get("summary").textContent, "Reviewing the imported requirements.");
});

test("The first-report permissions action opens only the existing scenario chat", async () => {
  const ui = await portal({ items: [scenario("handed_off")] });
  ui.navigate("build");
  await ui.choose();
  await ui.get("handoff-permissions-open-chat").listeners.click();
  const opens = ui.requests.filter((entry) => entry.url === "/api/chat-open");
  assert.equal(opens.length, 1);
  assert.deepEqual(JSON.parse(opens[0].options.body), { projectSlug: "test-scenario", phase: "scenario" });
  assert.equal(ui.requests.some((entry) => ["/api/handoff", "/api/conversation/send"].includes(entry.url)), false);
});

test("Handoff notice preserves scoping-only wording and does not hide a pending brief decision", async () => {
  const item = scenario("handed_off");
  item.progress.summary = "Brief sent for AI scoping only; answer follow-up questions in the agent chat.";
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("summary-panel").dataset.handoff, "true");
  assert.equal(ui.get("handoff-permissions").hidden, false);
  assert.match(ui.get("summary").textContent, /scoping only/);
  item.scoping = { canRespond: true, available: true, responseCurrent: false, text: "# Scenario brief" };
  await ui.refresh();
  assert.equal(ui.get("summary-panel").dataset.handoff, "false");
  assert.equal(ui.get("handoff-guidance").hidden, true);
  assert.equal(ui.get("handoff-permissions").hidden, true);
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
  assert.equal(ui.get("handoff-permissions").hidden, false);
  ui.get("active-project").value = "blocked-scenario";
  await ui.get("active-project").listeners.change();
  assert.equal(ui.get("summary-panel").dataset.handoff, "false");
  assert.equal(ui.get("handoff-guidance").hidden, true);
  assert.equal(ui.get("handoff-permissions").hidden, true);
  assert.equal(ui.get("summary").textContent, "An explicit decision is needed.");
  ui.get("active-project").value = "test-scenario";
  await ui.get("active-project").listeners.change();
  assert.equal(ui.get("handoff-guidance").hidden, false);
  assert.equal(ui.get("handoff-permissions").hidden, false);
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

test("A two-minute-old signal stays advisory without changing Building to Needs attention", async () => {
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
  assert.equal(ui.get("scenario-status").textContent, "Building");
  assert.match(ui.get("recovery-help").textContent, /at least 2 minutes.*activity is unknown.*may still be working/);
  assert.match(elementText(ui.get("board").children[0].children[1]), /Activity unverified/);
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
    assert.equal(ui.get("scenario-status").textContent, "Building");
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

test("Workspace views preserve the upload and selection without triggering execution", async () => {
  const ui = await portal({ items: [scenario("running")] });
  assert.equal(ui.get("view-create").hidden, false);
  assert.equal(ui.get("view-build").hidden, true);
  assert.equal(ui.get("project-switch").hidden, true);
  ui.get("import-zip").files = [{ name: "target.zip", size: 3, content: "YWJj" }];
  ui.navigate("build");
  await ui.choose();
  const requestCount = ui.requests.length;
  for (const view of ["hack", "flow", "system", "create", "build"]) {
    ui.navigate(view);
    for (const name of ["flow", "create", "build", "hack", "system"]) {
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
    ["Application: failed - Build failed", "Creation review: not reported"]);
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

function multiAgentScenario() {
  const item = scenario("waiting_for_user");
  item.workflow = { schemaVersion: 1, initialized: true, limitations: ["Native activity is unknown."],
    tasks: [{ id: "application", agent: "az-06-application", skills: ["az-webapp-development"],
      status: "blocked", dependsOn: ["bicep"], blockedBy: ["bicep"], summary: "Awaiting infrastructure.",
      checks: [{ name: "build", status: "failed" }], artifacts: ["src\\App\\Program.cs"],
      updatedAtUtc: "2026-12-27T20:00:00Z", ready: false }],
    reviews: ["deployment", "suitability", "publication"].map((kind, index) => ({
      kind, title: "Current review", summary: "Review the full scope.",
      status: ["waiting_for_user", "approved", "stale"][index], fingerprint: String(index + 1).repeat(64),
      scopeFingerprint: "b".repeat(64), details: { warning: "<script>never execute</script>",
        limitations: ["Deployment scope not verified."],
        owner: "example", repository: "demo", branch: "main", visibility: "public", destination: "new" },
      artifacts: ["06-deployment-summary.md", "..\\secrets.json"],
    })) };
  return item;
}

function elementText(element) {
  return typeof element === "string" ? element
    : [element.textContent, ...(element.children || []).map(elementText)].join(" ");
}

test("Readiness lists missing mandatory checks and each blocker's owner and action", async () => {
  const item = multiAgentScenario();
  item.workflow.readiness = {
    deployment: { ready: true, missing: [] },
    completion: { ready: false, missing: ["live-validation"] },
    blockers: [{ check: "bicep", owner: "operator", userAction: "az bicep install",
      evidence: "No <b>compiler</b>" }],
  };
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  const host = ui.get("workflow-readiness");
  assert.equal(host.hidden, false);
  assert.equal(host.children[0].textContent, "Ready to deploy: Yes");
  assert.equal(host.children[1].textContent,
    "Reference complete: No - missing or failed: Test the deployed scenario");
  assert.equal(host.children[2].children[0].textContent,
    "Azure infrastructure - owner: operator. Action: az bicep install Evidence: No <b>compiler</b>");
});

test("A newer architecture restart removes old completion badges and invalidates completed dependents", async () => {
  const item = multiAgentScenario();
  const first = "2026-12-28T00:00:00Z";
  item.workflow.reviews = [];
  item.workflow.tasks = [
    { id: "requirements", status: "completed", updatedAtUtc: first },
    { id: "architecture", status: "completed", updatedAtUtc: first, dependsOn: ["requirements"] },
    { id: "diagrams", status: "completed", updatedAtUtc: first, dependsOn: ["architecture"] },
    { id: "bicep", status: "completed", updatedAtUtc: first, dependsOn: ["diagrams"] },
    { id: "application", status: "completed", updatedAtUtc: first, dependsOn: ["diagrams"] },
  ];
  item.progress = { stage: "architecture", status: "completed", updatedAtUtc: first, events: [
    { stage: "architecture", status: "completed", summary: "Initial design complete", updatedAtUtc: first },
  ] };
  item.reportedProgress = item.progress;
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  const statuses = () => ui.get("workflow-tasks").children.map((task) => task.dataset.status);
  assert.deepEqual(statuses(), ["completed", "completed", "completed", "completed", "completed"]);
  item.progress.steps = { architecture: { status: "running", summary: "Revising the architecture.",
    updatedAtUtc: "2026-12-28T01:00:00Z" } };
  item.progress.stage = "architecture";
  item.progress.status = "running";
  item.progress.updatedAtUtc = "2026-12-28T01:00:00Z";
  item.progress.summary = "Revising the architecture.";
  item.progress.events.push({ stage: "architecture", status: "running", summary: item.progress.summary,
    updatedAtUtc: item.progress.updatedAtUtc });
  const before = JSON.stringify(item);
  await ui.refresh();
  assert.deepEqual(statuses(), ["completed", "running", "stale", "stale", "stale"]);
  assert.match(elementText(ui.get("workflow-tasks").children[1]), /Restart reported:.*Revising the architecture/);
  assert.match(elementText(ui.get("workflow-tasks").children[2]), /upstream stage was restarted/);
  assert.doesNotMatch(elementText(ui.get("workflow-tasks").children[1]), /Create diagrams \(Completed\)/);
  await ui.refresh();
  assert.deepEqual(statuses(), ["completed", "running", "stale", "stale", "stale"]);
  assert.equal(JSON.stringify(item), before, "Display must not overwrite completion evidence");
  item.progress.status = "completed";
  item.progress.updatedAtUtc = "2026-12-28T01:27:52Z";
  item.progress.steps.architecture = { status: "completed", updatedAtUtc: item.progress.updatedAtUtc };
  item.progress.events.push({ stage: "architecture", status: "completed", summary: "Revised design complete",
    updatedAtUtc: item.progress.updatedAtUtc });
  item.workflow.tasks[1] = { ...item.workflow.tasks[1], status: "completed",
    updatedAtUtc: "2026-12-28T01:27:51Z" };
  for (const task of item.workflow.tasks.slice(2)) task.status = "pending";
  await ui.refresh();
  assert.deepEqual(statuses(), ["completed", "completed", "pending", "pending", "pending"]);
  assert.match(elementText(ui.get("workflow-tasks").children[1]), /Updated work completed:/);
  assert.equal(ui.requests.some((entry) => ["/api/workflow/decision", "/api/handoff",
    "/api/conversation/send"].includes(entry.url)), false);
});

test("Older progress and completion reports cannot overwrite task evidence", async () => {
  const item = multiAgentScenario();
  item.workflow.reviews = [];
  item.workflow.tasks = [{ id: "architecture", status: "completed", updatedAtUtc: "2026-12-28T01:27:51Z" }];
  item.progress = { stage: "architecture", status: "running", summary: "Old restart report",
    updatedAtUtc: "2026-12-28T01:17:45Z" };
  item.reportedProgress = item.progress;
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("workflow-tasks").children[0].dataset.status, "completed");
  assert.match(elementText(ui.get("workflow-tasks").children[0]), /Completed:/);
  item.workflow.tasks[0].status = "running";
  item.workflow.tasks[0].updatedAtUtc = "2026-12-28T01:30:00Z";
  item.progress.status = "completed";
  item.progress.updatedAtUtc = "2026-12-28T01:35:00Z";
  await ui.refresh();
  assert.equal(ui.get("workflow-tasks").children[0].dataset.status, "running",
    "A progress-only completion cannot complete the task");
});

test("Three reported running scenarios stay Building despite old signals and historical blockers", async () => {
  const now = Date.parse("2026-12-28T01:18:00Z");
  const items = ["contoso", "proseware", "harbor"].map((slug, index) => {
    const item = multiAgentScenario();
    item.projectSlug = slug;
    const stage = ["requirements", "deployment", "architecture"][index];
    item.progress = { stage, status: "running", summary: `${slug} current work`,
      updatedAtUtc: index === 1 ? "2026-12-27T23:18:03Z" : "2026-12-28T01:17:45Z" };
    item.reportedProgress = { ...item.progress };
    item.chatActivity = { status: "unknown" };
    item.workflow.tasks = [{ id: stage, status: "running", updatedAtUtc: "2026-12-28T01:17:45Z",
      summary: "Contract prepared; native task invocation is not yet proven." }];
    item.workflow.reviews = [];
    if (index === 2) {
      item.progress = { ...item.progress, stage: "bicep", status: "blocked", summary: "Old infrastructure blocker" };
      item.workflow.tasks.push({ id: "bicep", status: "pending" });
    }
    return item;
  });
  const before = JSON.stringify(items);
  const ui = await portal({ items });
  ui.setNow(now);
  ui.navigate("build");
  await ui.refresh();
  assert.deepEqual(ui.get("board").children.map((column) => column.children[0].textContent), ["In progress (3)"]);
  for (const item of items) {
    await ui.selectSlug(item.projectSlug);
    assert.equal(ui.get("workflow-status").textContent, "In progress");
    assert.equal(ui.get("scenario").hidden, true);
    assert.equal(ui.get("summary").textContent, item.reportedProgress.summary);
    assert.equal(ui.get("agent-next-action").hidden, true);
  }
  ui.setNow(now + 600000);
  await ui.refresh();
  assert.deepEqual(ui.get("board").children.map((column) => column.children[0].textContent), ["In progress (3)"]);
  assert.equal(JSON.stringify(items), before, "Display reconciliation must not rewrite source reports");
  assert.equal(ui.requests.some((entry) => ["/api/conversation/send", "/api/handoff",
    "/api/workflow/decision"].includes(entry.url)), false);
});

test("Current blockers, decisions and workflow errors remain visible alongside running tasks", async () => {
  const item = multiAgentScenario();
  item.progress = { stage: "architecture", status: "running", summary: "Architecture repair",
    updatedAtUtc: "2026-12-28T01:17:45Z" };
  item.reportedProgress = { ...item.progress };
  item.workflow.tasks = [{ id: "architecture", status: "running", updatedAtUtc: item.progress.updatedAtUtc }];
  item.workflow.reviews = [];
  const ui = await portal({ items: [item] });
  ui.setNow(Date.parse("2026-12-28T01:18:00Z"));
  ui.navigate("build");
  await ui.choose();
  item.workflow.tasks.push({ id: "application", status: "failed", summary: "Application tests failed",
    nextAction: "Application owner repairs the failing test" });
  await ui.refresh();
  assert.equal(ui.get("workflow-status").textContent, "In progress - updates needed");
  assert.match(elementText(ui.get("workflow-issues")), /Application and sample data: failed/);
  assert.match(ui.get("workflow-next").textContent, /Application owner/);
  item.workflow.tasks.pop();
  item.workflow.reviews = [{ kind: "deployment", status: "waiting_for_user", fingerprint: "c".repeat(64),
    summary: "Review the repaired deployment", details: {} }];
  await ui.refresh();
  assert.equal(ui.get("workflow-status").textContent, "Your approval needed");
  assert.match(ui.get("workflow-latest").textContent, /Review the repaired deployment/);
  item.workflow.reviews = [];
  item.reportedProgress = { ...item.reportedProgress, status: "blocked", summary: "New permission denial",
    updatedAtUtc: "2026-12-28T01:18:00Z" };
  item.progress = { ...item.reportedProgress };
  await ui.refresh();
  assert.equal(ui.get("scenario-status").textContent, "Needs attention");
  assert.match(ui.get("workflow-latest").textContent, /New permission denial/);
  item.workflow.error = "Unreadable workflow state";
  item.progress.status = "running";
  await ui.refresh();
  assert.equal(ui.get("workflow-status").textContent, "Status unavailable");
});

test("An old chat stop does not override a newer running task report", async () => {
  const item = multiAgentScenario();
  item.progress = { stage: "deployment", status: "running", updatedAtUtc: "2026-12-28T01:10:00Z" };
  item.reportedProgress = { ...item.progress };
  item.workflow.tasks = [{ id: "deployment", status: "running", updatedAtUtc: "2026-12-28T01:17:00Z" }];
  item.workflow.reviews = [];
  item.chatActivity = { lastSignal: "stop", observedAtUtc: "2026-12-28T01:15:00Z" };
  const ui = await portal({ items: [item] });
  ui.setNow(Date.parse("2026-12-28T01:18:00Z"));
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("workflow-status").textContent, "In progress");
  item.chatActivity.observedAtUtc = "2026-12-28T01:18:00Z";
  await ui.refresh();
  assert.equal(ui.get("workflow-status").textContent, "In progress");
  assert.equal(ui.requests.some((entry) => entry.url === "/api/conversation/send"), false);
});

test("Scenario reviews remain in the existing chat without appearing in hack creation", async () => {
  const item = multiAgentScenario();
  const ui = await portal({ items: [item], review: { available: true }, suitability: { available: true } });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("agent-workflow").hidden, false);
  assert.equal(ui.get("agent-workflow").parentNode, ui.get("workflow-build-slot"));
  assert.equal(ui.get("technical-steps").hidden, true);
  assert.equal(ui.get("reference-files").hidden, true);
  assert.equal(ui.get("scenario-milestones").hidden, true);
  assert.equal(ui.get("hack-milestones").hidden, true);
  const task = ui.get("workflow-tasks").children[0];
  assert.equal(task.children[0].children[0].textContent, "Application and sample data");
  assert.equal(task.children[0].children[1].textContent, "Agent action needed");
  assert.equal(task.dataset.status, "blocked");
  assert.equal(task.children[1].textContent, "Awaiting infrastructure.");
  assert.equal(task.children[2].children[0].textContent, "Stage details");
  assert.equal(task.children[2].children.some((child) => child.textContent === "Related files"), false);
  assert.equal(ui.get("workflow-reviews").children.length, 2);
  assert.equal(ui.get("workflow-approve-deployment").disabled, true);
  assert.equal(ui.get("workflow-approve-suitability").disabled, true);
  assert.equal(ui.get("deployment-review").hidden, true);
  assert.equal(ui.get("suitability-review").hidden, true);
  const review = ui.get("workflow-reviews").children[0];
  assert.match(elementText(review), /<script>never execute<\/script>/);
  assert.match(elementText(review), /Deployment scope not verified/);
  assert.doesNotMatch(elementText(review), /06-deployment-summary\.md|secrets\.json|fingerprints/);
  ui.navigate("hack");
  await new Promise(setImmediate);
  assert.equal(ui.get("agent-workflow").hidden, true);
  assert.equal(ui.get("active-project").children.length, 1);
  assert.equal(ui.get("hack-empty").hidden, false);
  assert.equal(ui.get("conversation").hidden, true);
  assert.equal(ui.get("open-composition").hidden, true);
  await ui.refresh();
  assert.equal(ui.requests.some((entry) => ["/api/workflow/decision", "/api/conversation/send",
    "/api/handoff", "/api/scoping-response"].includes(entry.url)), false);
});

test("Each walkthrough view shows its own stages and only current finished packages are selectable", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [
    { id: "requirements", status: "completed" },
    { id: "application", status: "completed" },
    { id: "hack-content", status: "completed" },
    { id: "hack-starter", status: "completed" },
    { id: "hack-coach", status: "completed" },
    { id: "hack-validation", status: "running" },
    { id: "publication", status: "pending" },
  ];
  item.composition = { status: "not_recorded" };
  item.workflow.reviews[2].status = "waiting_for_user";
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  const titles = () => ui.get("workflow-tasks").children.map((task) => task.children[0].children[0].textContent);
  assert.deepEqual(titles(), ["Scenario brief", "Application and sample data"]);
  assert.equal(ui.get("test-scenario").children.length, 1);
  ui.navigate("hack");
  assert.deepEqual(titles(), ["Hack challenges", "Learner starter", "Coach materials", "Validate hack package"]);
  assert.equal(ui.get("workflow-status").textContent, "In progress");
  const hackColumn = ui.get("board").children.find(column => column.children[0].textContent === "In progress (1)");
  assert.ok(hackColumn);
  assert.equal(hackColumn.children[1].children[1].textContent, "Create hack / Validate hack package: In progress");
  assert.match(ui.get("active-project").children.find(option => option.value === item.projectSlug).textContent,
    /In progress$/);
  assert.equal(ui.get("legacy-hack-heading").hidden, true);
  assert.equal(ui.get("hack-guidance").hidden, true);
  assert.equal(ui.get("workflow-review-section").hidden, true);
  item.workflow.tasks[5].status = "completed";
  item.composition = { status: "packages_validated" };
  await ui.refresh();
  assert.equal(ui.get("workflow-status").textContent, "Completed");
  assert.ok(ui.get("board").children.some(column => column.children[0].textContent === "Your approval needed (1)"));
  assert.deepEqual(ui.get("test-scenario").children.map((option) => option.value), ["", "test-scenario"]);
  ui.navigate("test");
  ui.get("test-kind").value = "scenario";
  ui.get("test-kind").listeners.change();
  ui.get("test-scenario").value = "test-scenario";
  ui.get("test-scenario").listeners.change();
  assert.equal(ui.get("agent-workflow").parentNode, ui.get("workflow-test-slot"));
  assert.equal(ui.get("workflow-status").textContent, "Your approval needed");
  assert.match(ui.get("active-project").children.find(option => option.value === item.projectSlug).textContent,
    /Your approval needed$/);
  assert.deepEqual(titles(), ["GitHub publication"]);
  assert.equal(ui.get("workflow-reviews").children.length, 0);
  assert.equal(ui.get("workflow-tasks").children[0].children.at(-1).className, "workflow-review");
  assert.equal(ui.get("workflow-review-section").hidden, true);
  assert.equal(ui.get("test-destination-form").hidden, true);
  assert.equal(ui.get("test-publish").disabled, true);
  const confirm = ui.get("workflow-confirm-publication");
  confirm.checked = true;
  confirm.listeners.change();
  assert.equal(ui.get("workflow-approve-publication").disabled, false);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/workflow/decision"), false);
  await ui.approveWorkflow("publication");
  const decisions = ui.requests.filter((entry) => entry.url === "/api/workflow/decision");
  assert.equal(decisions.length, 1);
  assert.equal(JSON.parse(decisions[0].options.body).kind, "publication");
  item.composition.status = "stale";
  await ui.refresh();
  assert.deepEqual(ui.get("test-scenario").children.map((option) => option.value), [""]);
  assert.equal(ui.get("test-scenario").value, "");
  assert.equal(ui.get("agent-workflow").hidden, true);
  assert.equal(ui.get("test-status").textContent, "Source changed. Preview the package again.");
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/workflow/decision").length, 1);
});

test("Deployment approval is shown inside the Azure deployment stage", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [
    { id: "requirements", status: "completed" },
    { id: "architecture", status: "completed" },
    { id: "diagrams", status: "completed" },
    { id: "bicep", status: "completed" },
    { id: "application", status: "completed" },
    { id: "local-validation", status: "completed" },
    { id: "deployment", status: "pending" },
    { id: "live-validation", status: "pending" },
  ];
  item.workflow.reviews = [
    { ...item.workflow.reviews[0], kind: "deployment", status: "waiting_for_user", title: "Deployment scope" },
    { ...item.workflow.reviews[1], kind: "suitability", status: "waiting_for_user", title: "Scenario suitability" },
  ];
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  const deploymentStage = ui.get("workflow-tasks").children.find((task) => task.dataset.taskId === "deployment");
  const suitabilityStage = ui.get("workflow-tasks").children.find((task) => task.dataset.taskId === "live-validation");
  assert.equal(deploymentStage.children.at(-1).className, "workflow-review");
  assert.match(deploymentStage.children.at(-1).children[0].textContent, /Deploy Azure/);
  assert.equal(suitabilityStage.children.at(-1).className, "workflow-review");
  assert.match(suitabilityStage.children.at(-1).children[0].textContent, /Scenario functional and suitable/);
  assert.equal(ui.get("workflow-reviews").children.length, 0);
  assert.equal(ui.get("workflow-review-section").hidden, true);
});

test("Deployment review shows target, resources, cost and full considerations instead of files or JSON", async () => {
  const item = multiAgentScenario();
  item.workflow.reviews = [{ ...item.workflow.reviews[0], details: {
    account: "Azure operator", tenantId: "test-tenant", subscriptionId: "test-subscription",
    subscriptionName: "Test subscription", resourceGroup: "rg-scenario", region: "westus3",
    resources: ["Microsoft Foundry", { name: "Application", type: "Microsoft.App/containerApps", sku: "Consumption" }],
    cost: "$20 estimated per month", operations: ["Create resources", "Assign scoped data access"],
    limitations: ["Quota remains unverified."], incrementalCost: "$5", securityImpact: "Private data access",
    checks: [{ name: "What-if", status: "pending" }],
  } }];
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  const review = ui.get("workflow-reviews").children[0];
  const text = elementText(review);
  for (const value of ["Resource group", "rg-scenario", "Test subscription", "Subscription ID", "test-subscription",
    "westus3", "Microsoft Foundry", "Application", "Consumption", "$20 estimated per month",
    "Assign scoped data access", "Quota remains unverified.", "$5", "Private data access", "What-if", "pending"]) {
    assert.ok(text.includes(value), value);
  }
  assert.doesNotMatch(text, /06-deployment-summary\.md|fingerprint|"resourceGroup"/);
  assert.equal(review.children[3].className, "workflow-review-summary");
});

test("Explicit workflow approval resolves the existing chat without requiring a saved canSend flag", async () => {
  const item = multiAgentScenario();
  const ui = await portal({ items: [item], conversation: { messages: [], canSend: false } });
  ui.navigate("build");
  await ui.choose();
  const checkbox = ui.get("workflow-confirm-deployment");
  assert.equal(checkbox.disabled, false);
  assert.equal(ui.requests.some((entry) => entry.url === "/api/workflow/decision"), false);
  assert.doesNotMatch(elementText(ui.get("workflow-reviews")), /Open the existing scenario conversation/);
  checkbox.checked = true;
  checkbox.listeners.change();
  assert.equal(ui.get("workflow-approve-deployment").disabled, false);
  await ui.approveWorkflow("deployment");
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/workflow/decision").length, 1);
  assert.equal(ui.get("workflow-approve-deployment").disabled, true);
});

test("Unavailable approval delivery is shown without claiming success or retrying automatically", async () => {
  const item = multiAgentScenario();
  const ui = await portal({ items: [item], conversation: { messages: [], canSend: false },
    workflowDecision: { status: "failed", error: "The existing scenario chat could not be found." } });
  ui.navigate("build");
  await ui.choose();
  const checkbox = ui.get("workflow-confirm-deployment");
  checkbox.checked = true;
  checkbox.listeners.change();
  await ui.approveWorkflow("deployment");
  assert.match(elementText(ui.get("workflow-reviews")), /Not delivered: The existing scenario chat could not be found/);
  assert.equal(ui.get("workflow-approve-deployment").disabled, false);
  await ui.refresh();
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/workflow/decision").length, 1);
});

test("Workflow stages show clear reported statuses without exposing implementation details", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [
    { id: "requirements", status: "running", summary: "Contract prepared; native task invocation is not yet proven.",
      agent: "az-02-requirements", skills: ["az-scenario-requirements"] },
    { id: "architecture", status: "pending", blockedBy: ["requirements"] },
    { id: "diagrams", status: "completed", summary: "Diagrams are ready." },
    { id: "bicep", status: "blocked", summary: "A required tool is unavailable.",
      nextAction: "Install the required tool.", limitations: ["The template has not been validated."] },
    { id: "application", status: "failed" },
    { id: "local-validation", status: "stale" },
    { id: "deployment", status: "waiting_for_user" },
    { id: "review", status: "unexpected" },
  ];
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  const tasks = ui.get("workflow-tasks").children;
  assert.deepEqual(tasks.map((task) => task.children[0].children[1].textContent),
    ["In progress", "Pending", "Completed", "Agent action needed", "Failed", "Needs update",
      "Your input needed", "Unknown"]);
  assert.equal(tasks[0].children[1].children[0].textContent, "Stage details");
  assert.match(tasks[0].children[1].children[1].textContent, /business goal/);
  assert.equal(tasks[0].children[1].children[2].textContent, "No further update has been reported yet.");
  assert.match(tasks[1].children[1].children[1].textContent, /services and components/);
  assert.equal(tasks[3].children[2].textContent, "Next action: Install the required tool.");
  assert.equal(tasks[3].children[3].children.some((child) => child.textContent === "Things to know"), false);
  assert.equal(tasks[5].children[1].children[3].textContent, "Earlier results need to be updated.");
  assert.match(html, /Statuses are reported updates, not a live activity indicator or proof of success/);
  assert.match(css, /\.workflow-tasks > \[data-status="running"\]/);
  assert.match(css, /\.workflow-tasks > \[data-status="completed"\] \.workflow-task-status/);
  assert.match(css, /\.workflow-tasks > \[data-status="blocked"\]/);
});

test("The completed scenario brief displays the reported overview without exposing file links", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [{ id: "requirements", status: "completed", summary: "Brief created.",
    artifacts: ["01-requirements.md"], limitations: [
      "No Azure or deployment evidence is claimed.",
      "Heldback and protected fixture answers were not reproduced in public artifacts.",
    ] }];
  const ui = await portal({ items: [item], fileText: "# Brief\n\n## Project Overview\n\n"
    + "| Field | Value |\n| --- | --- |\n| Business Outcome | Help customers |\n\n"
    + "### Personas and scope\n\nSynthetic data only.\n\n## Functional Requirements\n\nTechnical detail." });
  ui.navigate("build");
  await ui.choose();
  const detail = ui.get("workflow-tasks").children[0].children[1];
  assert.equal(ui.requests.some((request) => request.url.startsWith("/api/file?")), false);
  detail.open = true;
  detail.listeners.toggle();
  await new Promise(setImmediate);
  const brief = detail.children[2];
  assert.equal(brief.className, "brief-document workflow-brief");
  assert.equal(brief.children[1].textContent, "Scenario brief");
  assert.equal(brief.children[2].textContent, "The business goal, people, and scope for your scenario.");
  assert.equal(detail.children.some((child) => child.textContent === "Things to know"), false);
  const overview = brief.children[3];
  assert.equal(overview.children[0].tag, "table");
  assert.equal(overview.children[1].tag, "h3");
  assert.equal(overview.children[2].children[0], "Synthetic data only.");
  assert.equal(overview.children.length, 3);
  assert.equal(ui.requests.filter((request) => request.url.startsWith("/api/file?")).length, 1);
  assert.equal(brief.children.some((child) => child.tag === "a"), false);
  item.workflow.tasks[0].summary = "Brief updated.";
  await ui.refresh();
  const refreshed = ui.get("workflow-tasks").children[0].children[1];
  assert.equal(refreshed.open, true);
  await new Promise(setImmediate);
  assert.equal(refreshed.children[2].children[3].children[0].tag, "table");
});

test("A missing scenario overview is reported without fabricating brief details", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [{ id: "requirements", status: "completed", artifacts: ["01-requirements.md"] }];
  const ui = await portal({ items: [item], fileText: "# Brief\n\n## Other section\n\nText" });
  ui.navigate("build");
  await ui.choose();
  const detail = ui.get("workflow-tasks").children[0].children[1];
  detail.open = true;
  detail.listeners.toggle();
  await new Promise(setImmediate);
  assert.equal(detail.children[2].children[3].textContent,
    "The reported brief does not contain a project overview yet.");
});

test("A scenario overview load failure is visible and only retried explicitly", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [{ id: "requirements", status: "completed", artifacts: ["01-requirements.md"] }];
  const ui = await portal({ items: [item], filePreviewFailure: true });
  ui.navigate("build");
  await ui.choose();
  const detail = ui.get("workflow-tasks").children[0].children[1];
  detail.open = true;
  detail.listeners.toggle();
  await new Promise(setImmediate);
  assert.match(detail.children[2].children[3].textContent, /could not be loaded \(HTTP 404\).*retry/);
  await ui.refresh();
  assert.equal(ui.requests.filter((request) => request.url.startsWith("/api/file?")).length, 1);
  detail.open = false;
  detail.listeners.toggle();
  detail.open = true;
  detail.listeners.toggle();
  await new Promise(setImmediate);
  assert.equal(ui.requests.filter((request) => request.url.startsWith("/api/file?")).length, 2);
});

test("Architecture lists proposed services separately from the diagram stage", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [
    { id: "architecture", status: "completed", summary: "Technical architecture evidence.",
      artifacts: ["02-architecture-assessment.md"] },
    { id: "diagrams", status: "running", dependsOn: ["architecture"] },
  ];
  const ui = await portal({ items: [item], fileText: "# Design\n\n## Resource SKU Recommendations\n\n"
    + "| Service | Recommended SKU | Configuration |\n| --- | --- | --- |\n"
    + "| Microsoft Foundry | S0 | Project |\n| Storage account | Standard | Data |\n"
    + "| Teams | Existing | Approval |\n\n## Next\n\n| Service | Other |\n" });
  ui.navigate("build");
  await ui.choose();
  const [architecture, diagrams] = ui.get("workflow-tasks").children;
  assert.equal(architecture.children[1].textContent, "Next stages: Create diagrams (Running).");
  const details = architecture.children[2];
  assert.equal(details.children[2].textContent, "Proposed services and components");
  assert.equal(ui.requests.some((request) => request.url.startsWith("/api/file?")), false);
  details.open = true;
  details.listeners.toggle();
  await new Promise(setImmediate);
  assert.deepEqual(details.children[3].children[0].children.map((entry) => entry.textContent),
    ["Microsoft Foundry", "Storage account", "Teams"]);
  assert.equal(details.children.some((child) => child.textContent.includes("Technical architecture evidence")), false);
  assert.equal(diagrams.children[0].children[0].textContent, "Create diagrams");
  assert.match(diagrams.children[1].children[1].textContent, /Creates pictures/);
});

test("Missing or unavailable architecture service lists are reported without inventing resources", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [{ id: "architecture", status: "completed",
    artifacts: ["02-architecture-assessment.md"] }];
  for (const options of [{ fileText: "## Other\n\n| Service | SKU |\n| --- | --- |\n| Not selected | A |" },
    { filePreviewFailure: true }]) {
    const ui = await portal({ items: [item], ...options });
    ui.navigate("build");
    await ui.choose();
    const details = ui.get("workflow-tasks").children[0].children[1];
    details.open = true;
    details.listeners.toggle();
    await new Promise(setImmediate);
    assert.match(details.children[3].textContent, options.filePreviewFailure
      ? /could not be loaded \(HTTP 404\).*retry/ : /does not list proposed services/);
  }
});

test("Completed design diagrams appear within stage details without file names", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [{ id: "diagrams", status: "completed",
    artifacts: ["03-architect-diagram.png", "04-runtime-diagram.png"] }];
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  const details = ui.get("workflow-tasks").children[0].children[1];
  const figures = details.children.filter((child) => child.tag === "figure");
  assert.deepEqual(figures.map((figure) => figure.children[0].textContent),
    ["Solution architecture", "How the solution works"]);
  assert.match(figures[0].children[1].src, /^\/api\/file\?project=test-scenario&path=/);
  assert.equal(figures[0].children[1].alt, "Solution architecture");
  figures[0].children[1].listeners.error();
  assert.equal(figures[0].children[1].hidden, true);
  assert.equal(figures[0].children[2].hidden, false);
});

test("Deployment experience has one status, one latest update and a clear revalidation action", async () => {
  const item = multiAgentScenario();
  item.progress = { stage: "deployment", status: "running", summary: "Waiting for the Azure operation result.",
    updatedAtUtc: "2026-12-28T01:30:10Z" };
  item.reportedProgress = { ...item.progress, events: [{ ...item.progress }] };
  item.workflow.tasks = [
    { id: "bicep", status: "stale", summary: "Earlier infrastructure changed." },
    { id: "local-validation", status: "stale", summary: "Earlier checks need revalidation." },
    { id: "deployment", status: "running", summary: "Contract prepared; native task invocation is not yet proven.",
      updatedAtUtc: "2026-12-28T01:11:30Z" },
  ];
  item.workflow.reviews = [{ kind: "deployment", status: "stale", fingerprint: "a".repeat(64),
    details: {}, summary: "Old deployment scope." }];
  item.chatActivity = { source: "linked-chat", events: [{ summary: "Updating the solution",
    observedAtUtc: "2026-12-28T01:52:48Z" }] };
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("scenario").hidden, true);
  assert.equal(ui.get("workflow-status").textContent, "In progress - updates needed");
  assert.deepEqual(ui.get("board").children.map(column => column.children[0].textContent),
    ["In progress (1)"]);
  assert.equal(ui.get("board").children[0].children[1].dataset.attention, "updates");
  assert.equal(ui.get("workflow-current").textContent, "Current focus: Azure deployment");
  assert.match(ui.get("workflow-latest").textContent, /Waiting for the Azure operation result/);
  assert.match(ui.get("workflow-chat-update").textContent, /Latest observed action.*Updating the solution/);
  assert.match(ui.get("workflow-next").textContent, /Work is continuing.*repair or revalidate.*fresh review/);
  assert.match(elementText(ui.get("workflow-issues")), /Azure infrastructure.*needs revalidation.*Creation review/);
  const stage = ui.get("workflow-tasks").children.find(task => task.dataset.taskId === "deployment");
  assert.equal(stage.children[0].children[1].textContent, "In progress");
  assert.match(stage.children[0].children[2].textContent, /Last reported milestone/);
  assert.doesNotMatch(stage.children[0].children[2].textContent, /5:11:30/);
  assert.match(elementText(stage), /needs updating before another attempt/);
  assert.equal(stage.children.find(child => child.className === "workflow-review").children[0].textContent,
    "Deploy Azure / Previous review");
  const earlierScope = stage.children.find(child => child.className === "workflow-review")
    .children.find(child => child.tag === "details");
  assert.equal(earlierScope.children[0].textContent, "Earlier scope (no longer current)");
  assert.notEqual(earlierScope.open, true);
  assert.equal(stage.children.find(child => child.className === "workflow-task-details").open, false);
  assert.equal(ui.get("workflow-observed-activity").open, undefined);
  assert.equal(ui.get("workflow-approve-deployment").disabled, true);
  const before = JSON.stringify(item);
  item.chatActivity.events.push({ summary: "Reviewing solution information", observedAtUtc: "2026-12-28T01:53:00Z" });
  await ui.refresh();
  assert.match(ui.get("workflow-chat-update").textContent, /Reviewing solution information/);
  assert.equal(ui.get("workflow-status").textContent, "In progress - updates needed");
  for (const task of item.workflow.tasks.slice(0, 2)) task.status = "completed";
  item.workflow.reviews[0] = { ...item.workflow.reviews[0], status: "waiting_for_user",
    fingerprint: "b".repeat(64), summary: "Review the repaired deployment.", updatedAtUtc: "2026-12-28T01:54:00Z" };
  item.workflow.tasks[2].status = "pending";
  await ui.refresh();
  assert.equal(ui.get("workflow-status").textContent, "Your approval needed");
  assert.match(ui.get("workflow-next").textContent, /highlighted stage.*submit your decision/);
  assert.match(ui.get("workflow-latest").textContent, /Review the repaired deployment/);
  assert.equal(ui.get("workflow-confirm-deployment").checked, false);
  assert.equal(ui.get("workflow-approve-deployment").disabled, true);
  assert.notEqual(JSON.stringify(item), before, "Only deliberate test changes alter source evidence");
  assert.equal(ui.requests.some(entry => ["/api/workflow/decision", "/api/conversation/send"].includes(entry.url)), false);
});

test("Managed overview preserves conversation and management actions without duplicate legacy panels", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [{ id: "application", status: "running", summary: "Updating the sample application." },
    { id: "bicep", status: "blocked", summary: "Waiting for application wiring.",
      nextAction: "Application team updates the wiring, then infrastructure can continue." }];
  item.workflow.reviews = [];
  const legacy = scenario("running");
  legacy.projectSlug = "legacy";
  const ui = await portal({ items: [item, legacy] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("scenario").hidden, true);
  assert.equal(ui.get("conversation").hidden, false);
  assert.equal(ui.get("delete-scenario").parentNode, ui.get("workflow-management"));
  assert.equal(ui.get("workflow-status").textContent, "In progress - updates needed");
  assert.match(ui.get("workflow-next").textContent, /Application team/);
  ui.get("workflow-task-board").open = false;
  ui.get("workflow-current-stage").listeners.click();
  assert.equal(ui.get("workflow-task-board").open, true);
  assert.equal(ui.get("workflow-tasks").children[0].scrolled, true);
  await ui.selectSlug("legacy");
  assert.equal(ui.get("scenario").hidden, false);
  assert.equal(ui.get("agent-workflow").hidden, true);
  assert.equal(ui.get("delete-scenario").parentNode, ui.get("scenario-management"));
  assert.equal(ui.requests.some(entry => ["/api/conversation/send", "/api/workflow/decision",
    "/api/scenarios/delete"].includes(entry.url)), false);
});

test("Unfinished managed stages expose continuation beside the next step without a hidden action collection", async () => {
  for (const status of ["blocked", "pending"]) {
    const item = multiAgentScenario();
    item.progress = { stage: "bicep", status, summary: "Lifecycle verification remains incomplete." };
    item.workflow.tasks = [{ id: "bicep", status, summary: item.progress.summary,
      nextAction: "Infrastructure owner: verify first-run image interpolation." }];
    item.workflow.reviews = [];
    const ui = await portal({ items: [item] });
    ui.navigate("build");
    await ui.choose();
    assert.equal(ui.get("workflow-continuation").hidden, false);
    assert.equal(ui.get("recover-scenario").hidden, false);
    assert.equal(ui.get("recover-scenario").disabled, false);
    assert.equal(ui.get("recover-scenario").textContent, "Continue work");
    assert.equal(ui.get("recover-scenario").parentNode, ui.get("workflow-continuation"));
    assert.match(ui.get("workflow-next").textContent, /No workflow approval.*Select Continue work/);
    if (status === "blocked") assert.match(ui.get("workflow-next").textContent, /Infrastructure owner/);
    assert.doesNotMatch(html, /workflow-more-actions|<summary>More actions<\/summary>/);
    await ui.refresh();
    assert.equal(ui.requests.some(entry => entry.url === "/api/conversation/send"), false);
  }
});

test("Managed continuation preserves evidence and drafts, and prevents duplicate delivery across reloads", async () => {
  for (const messageStatus of ["dispatched", "unknown", "failed"]) {
    const item = multiAgentScenario();
    item.workflow.reviews = [];
    const conversation = { messages: [], canSend: true };
    const ui = await portal({ items: [item], conversation, messageStatus });
    ui.navigate("build");
    await ui.choose();
    const evidence = JSON.stringify(item);
    ui.get("conversation-input").value = "My unsent question";
    ui.get("conversation-input").listeners.input();
    await confirmRecovery(ui);
    assert.equal(ui.get("recovery-title").textContent, "Continue unfinished scenario work");
    const requests = () => ui.requests.filter(entry => entry.url === "/api/conversation/send")
      .map(entry => JSON.parse(entry.options.body));
    const body = requests()[0];
    assert.equal(body.phase, "scenario");
    assert.match(body.text, /repair and rerun acceptance until the phase passes/);
    assert.match(body.text, /Do not duplicate in-flight work/);
    assert.match(body.text, /grants no new Azure/);
    assert.equal(JSON.stringify(item), evidence);
    assert.equal(ui.get("conversation-input").value, "My unsent question");
    if (messageStatus === "failed") {
      assert.equal(ui.get("recover-scenario").textContent, "Retry continuation");
      await confirmRecovery(ui);
      assert.equal(requests()[1].requestId, body.requestId);
    } else {
      assert.equal(ui.get("recover-scenario").disabled, true);
      assert.equal(ui.get("recover-scenario").textContent,
        messageStatus === "dispatched" ? "Continuation requested" : "Check continuation delivery");
      await ui.recoverScenario();
      assert.equal(requests().length, 1);
      conversation.messages.push({ id: body.requestId, role: "user", text: body.text, status: messageStatus,
        updatedAtUtc: new Date().toISOString() });
      const reloaded = await portal({ items: [item], conversation });
      reloaded.navigate("build");
      await reloaded.choose();
      assert.equal(reloaded.get("recover-scenario").disabled, true);
      assert.match(reloaded.get("recovery-status").textContent, /Continuation was requested/);
      assert.equal(reloaded.requests.some(entry => entry.url === "/api/conversation/send"), false);
    }
  }
});

test("Continuation is not offered instead of a current decision or running work, and needs an existing chat", async () => {
  for (const kind of ["review", "input", "running", "completed", "no-chat"]) {
    const item = multiAgentScenario();
    item.workflow.reviews = [];
    if (kind === "review") item.workflow.reviews = [{ kind: "deployment", status: "waiting_for_user",
      fingerprint: "a".repeat(64), summary: "Review this scope.", details: {} }];
    if (["input", "running", "completed"].includes(kind)) {
      item.workflow.tasks = [{ id: "application", status: kind === "input" ? "waiting_for_user" : kind }];
    }
    const ui = await portal({ items: [item], conversation: { messages: [], canSend: kind !== "no-chat" } });
    ui.navigate("build");
    await ui.choose();
    if (kind === "no-chat") {
      assert.equal(ui.get("workflow-continuation").hidden, false);
      assert.equal(ui.get("recover-scenario").disabled, true);
    } else assert.equal(ui.get("workflow-continuation").hidden, true, kind);
    await ui.recoverScenario();
    assert.equal(ui.requests.some(entry => entry.url === "/api/conversation/send"), false);
  }
});

test("A changed workflow invalidates an open continuation even when the stage report is unchanged", async () => {
  for (const change of ["summary", "running"]) {
    const item = multiAgentScenario();
    item.workflow.reviews = [];
    const ui = await portal({ items: [item] });
    ui.navigate("build");
    await ui.choose();
    ui.get("recover-scenario").listeners.click();
    ui.get("recovery-confirmation").value = "test-scenario";
    ui.get("recovery-confirmation").listeners.input();
    assert.equal(ui.get("recovery-confirm").disabled, false);
    if (change === "summary") item.workflow.tasks[0].summary = "A different failure now needs investigation.";
    else item.workflow.tasks[0].status = "running";
    await ui.refresh();
    assert.equal(ui.get("recovery-confirm").disabled, true);
    if (change === "running") assert.equal(ui.get("workflow-continuation").hidden, true);
    await ui.recoverScenario();
    assert.equal(ui.requests.some(entry => entry.url === "/api/conversation/send"), false);
  }
});

test("A newer public chat update supplements the stage report without changing task status", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [{ id: "bicep", status: "running", summary: "Checking the infrastructure.",
    updatedAtUtc: "2026-12-28T01:00:00Z" }];
  item.workflow.reviews = [];
  item.reportedProgress = { stage: "bicep", status: "running", summary: "Checking the infrastructure.",
    updatedAtUtc: "2026-12-28T01:00:00Z" };
  item.chatActivity = { latestCommentary: { summary: "Rechecking the preview after a repair.",
    observedAtUtc: "2026-12-28T01:05:00Z" }, events: [
    { summary: "Processing a solution task", observedAtUtc: "2026-12-28T01:06:00Z" },
  ] };
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.match(ui.get("workflow-latest").textContent, /Checking the infrastructure/);
  assert.match(ui.get("workflow-chat-update").textContent, /Recent chat update.*Rechecking the preview/);
  assert.equal(ui.get("workflow-status").textContent, "In progress");
  assert.equal(ui.get("workflow-tasks").children[0].dataset.status, "running");
  item.chatActivity.latestCommentary = null;
  await ui.refresh();
  assert.match(ui.get("workflow-chat-update").textContent, /Latest observed action.*Processing a solution task/);
});

test("Reported deployment completion is visible without overriding a pending workflow receipt", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [
    { id: "deployment", status: "pending", updatedAtUtc: "2026-12-28T01:00:00Z",
      gateError: "The deployment review changed. Prepare and review its current scope." },
    { id: "live-validation", status: "pending", updatedAtUtc: "2026-12-28T01:00:00Z" },
  ];
  item.workflow.reviews = [{ kind: "deployment", status: "stale", fingerprint: "a".repeat(64), details: {} }];
  item.reportedProgress = { stage: "live-validation", status: "blocked", summary: "Foundry returned HTTP 403.",
    updatedAtUtc: "2026-12-28T01:03:00Z",
    nextAction: "Resolve the Foundry access failure.",
    steps: { deployment: { status: "completed", summary: "The app revision was deployed.",
      updatedAtUtc: "2026-12-28T01:02:00Z" } } };
  const original = JSON.stringify(item);
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  const deployment = ui.get("workflow-tasks").children.find(task => task.dataset.taskId === "deployment");
  assert.equal(ui.get("workflow-status").textContent, "Needs attention");
  assert.equal(deployment.dataset.status, "verification_pending");
  assert.equal(deployment.children[0].children[1].textContent, "Deployed (reported)");
  assert.equal(deployment.children[0].children[2].textContent,
    `Completion reported: ${new Date("2026-12-28T01:02:00Z").toLocaleString()}.`);
  assert.match(elementText(deployment), /Agent reported completion.*app revision was deployed.*needs verification/);
  assert.match(elementText(deployment), /Workflow verification: The deployment review changed/);
  assert.match(elementText(deployment), /Do not repeat a completed deployment/);
  assert.match(ui.get("workflow-latest").textContent, /Foundry returned HTTP 403/);
  assert.equal(ui.get("workflow-tasks").children[1].dataset.status, "blocked");
  assert.match(elementText(ui.get("workflow-issues")), /completion reported; current workflow needs verification/);
  assert.equal(ui.get("workflow-approve-deployment").disabled, true);
  assert.equal(JSON.stringify(item), original);
  item.reportedProgress.steps.deployment.updatedAtUtc = "2026-12-28T00:59:00Z";
  await ui.refresh();
  assert.doesNotMatch(elementText(ui.get("workflow-tasks").children[0]), /Agent reported completion/);
  assert.equal(ui.get("workflow-tasks").children[0].dataset.status, "pending");
  assert.equal(ui.get("workflow-tasks").children[0].children[0].children[1].textContent, "Pending");
  item.workflow.tasks[0].status = "completed";
  item.workflow.tasks[0].updatedAtUtc = "2026-12-28T01:04:00Z";
  delete item.workflow.tasks[0].gateError;
  item.workflow.reviews[0].status = "approved";
  await ui.refresh();
  assert.equal(ui.get("workflow-tasks").children[0].dataset.status, "completed");
  assert.equal(ui.get("workflow-tasks").children[0].children[0].children[1].textContent, "Completed");
  assert.equal(ui.get("workflow-tasks").children[1].dataset.status, "blocked");
  assert.equal(ui.requests.some(entry => ["/api/conversation/send", "/api/workflow/decision",
    "/api/handoff"].includes(entry.url)), false);
});

test("Non-deployment completion reports require verification without claiming an Azure deployment", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [{ id: "application", status: "pending", updatedAtUtc: "2026-12-28T01:00:00Z" }];
  item.workflow.reviews = [];
  item.progress = { stage: "application", status: "completed", summary: "The app build and tests passed.",
    updatedAtUtc: "2026-12-28T01:02:00Z" };
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  const task = ui.get("workflow-tasks").children[0];
  assert.equal(task.dataset.status, "verification_pending");
  assert.equal(task.children[0].children[1].textContent, "Completion reported");
  assert.doesNotMatch(elementText(task), /Deployed \(reported\)/);
  assert.equal(item.workflow.tasks[0].status, "pending");
});

test("Observed chat actions refresh independently without claiming stage progress or dispatching", async () => {
  const item = multiAgentScenario();
  item.chatActivity = { source: "linked-chat", lastSignal: "tool", observedAtUtc: "2026-12-28T01:42:00Z",
    events: [{ summary: "Updating the solution", observedAtUtc: "2026-12-28T01:42:00Z" }] };
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("workflow-observed-activity").hidden, false);
  assert.equal(ui.get("workflow-observed-activity").open, undefined);
  assert.match(elementText(ui.get("workflow-observed-list")), /Updating the solution/);
  const originalTasks = JSON.stringify(item.workflow.tasks);
  item.chatActivity.events.push({ summary: "Reviewing solution information", observedAtUtc: "2026-12-28T01:43:00Z" });
  await ui.refresh();
  assert.match(elementText(ui.get("workflow-observed-list")), /Reviewing solution information/);
  assert.match(elementText(ui.get("workflow-observed-list")), /not stage completion/);
  assert.equal(JSON.stringify(item.workflow.tasks), originalTasks);
  assert.equal(ui.requests.some(entry => ["/api/conversation/send", "/api/workflow/decision"].includes(entry.url)), false);
  item.chatActivity = { status: "unknown", error: "Linked chat activity is unavailable." };
  await ui.refresh();
  assert.match(elementText(ui.get("workflow-observed-list")), /could not be read/);
});

test("Running stages show recent reported progress and timestamped activity without leaking tool data", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [{ id: "requirements", status: "running",
    summary: "Contract prepared; native task invocation is not yet proven." }];
  item.workflow.reviews = [];
  item.progress = { stage: "requirements", status: "running", summary: "Reviewing the supplied data.",
    updatedAtUtc: "2026-12-28T01:17:00Z", events: [
      { stage: "requirements", status: "running", summary: "Reading the business brief.",
        updatedAtUtc: "2026-12-28T01:15:00Z" },
      { stage: "architecture", status: "running", summary: "Other stage.",
        updatedAtUtc: "2026-12-28T01:16:00Z" },
      { stage: "requirements", status: "running", summary: "Reviewing the supplied data.",
        updatedAtUtc: "2026-12-28T01:17:00Z" },
    ] };
  item.reportedProgress = item.progress;
  item.chatActivity = { lastSignal: "tool", observedAtUtc: "2026-12-28T01:18:00Z",
    toolInput: "private tool details" };
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  let task = ui.get("workflow-tasks").children[0];
  assert.match(elementText(task), /Earlier stage reports.*Reading the business brief/);
  assert.equal((elementText(task).match(/Reviewing the supplied data/g) || []).length, 1);
  assert.doesNotMatch(elementText(task), /Last observed activity:/);
  assert.equal(task.children.find(child => child.className === "workflow-task-details").open, false);
  assert.doesNotMatch(elementText(task), /Other stage|private tool details|No further update/);
  item.progress.events.push({ stage: "requirements", status: "running",
    summary: "Checking the required information.", updatedAtUtc: "2026-12-28T01:19:00Z" });
  item.chatActivity.observedAtUtc = "2026-12-28T01:20:00Z";
  await ui.refresh();
  task = ui.get("workflow-tasks").children[0];
  assert.match(elementText(task), /Checking the required information/);
  assert.equal(ui.requests.some((entry) => ["/api/conversation/send", "/api/handoff"].includes(entry.url)), false);
  item.chatActivity = { status: "unknown" };
  await ui.refresh();
  assert.doesNotMatch(elementText(ui.get("workflow-tasks").children[0]), /Last observed activity/);
});

test("Next-step highlights distinguish user actions from information and active agent repairs", async () => {
  const item = multiAgentScenario();
  item.progress = { stage: "application", status: "running", summary: "Implementing the application." };
  item.workflow.tasks = [{ id: "application", status: "running" }];
  item.workflow.reviews = [];
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  const next = ui.get("workflow-next");
  assert.equal(next.dataset.action, "informational");
  assert.match(next.textContent, /No action needed from you/);
  item.workflow.tasks.push({ id: "bicep", status: "blocked", summary: "Repairing infrastructure wiring." });
  await ui.refresh();
  assert.equal(next.dataset.action, "informational");
  assert.match(next.textContent, /Work is continuing/);
  for (const kind of ["deployment", "suitability"]) {
    item.workflow.reviews = [{ kind, status: "waiting_for_user", fingerprint: "a".repeat(64),
      summary: "Review the proposed scope.", details: {} }];
    await ui.refresh();
    assert.equal(next.dataset.action, "required");
    assert.match(next.textContent, /submit your decision/);
  }
  item.workflow.reviews = [{ kind: "publication", status: "waiting_for_user" }];
  await ui.refresh();
  assert.equal(next.dataset.action, "informational", "Another phase's review must not request user action here");
  item.workflow.reviews = [];
  item.workflow.tasks = [{ id: "application", status: "waiting_for_user", nextAction: "Confirm the supplied input." }];
  await ui.refresh();
  assert.equal(next.dataset.action, "required");
  assert.match(next.textContent, /Confirm the supplied input/);
  for (const status of ["pending", "blocked"]) {
    item.workflow.tasks[0].status = status;
    await ui.refresh();
    assert.equal(next.dataset.action, "required");
    assert.match(next.textContent, /Select Continue work/);
  }
  item.workflow.tasks[0].status = "completed";
  await ui.refresh();
  assert.equal(next.dataset.action, "informational");
  assert.match(next.textContent, /This phase is complete/);
  item.workflow.error = "Unable to read workflow state.";
  await ui.refresh();
  assert.equal(next.dataset.action, "required");
  assert.match(next.textContent, /Refresh the portal/);
  delete item.workflow.error;
  item.workflow.tasks[0].status = "running";
  await ui.refresh();
  assert.equal(next.dataset.action, "informational");
  assert.equal(ui.requests.some(entry => ["/api/conversation/send", "/api/workflow/decision",
    "/api/handoff"].includes(entry.url)), false);
});

test("A newer Proseware-style input report marks the focus as user action until the task receipt catches up", async () => {
  const item = multiAgentScenario();
  item.workflow.reviews = [];
  item.workflow.tasks = [
    { id: "live-validation", status: "completed", summary: "Earlier validation result.",
      updatedAtUtc: "2026-12-28T07:04:20Z" },
  ];
  item.reportedProgress = { stage: "live-validation", status: "waiting_for_user",
    summary: "The suitability decision has not been recorded.", nextAction: "Provide the requested attestation.",
    updatedAtUtc: "2026-12-28T07:42:16Z" };
  item.progress = { ...item.reportedProgress };
  const original = JSON.stringify(item);
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("workflow-status").textContent, "Your input needed");
  assert.equal(ui.get("workflow-current").textContent, "Current focus: Test the deployed scenario");
  assert.match(ui.get("workflow-latest").textContent, /The suitability decision has not been recorded/);
  assert.match(ui.get("workflow-next").textContent, /Provide the requested attestation/);
  assert.equal(ui.get("workflow-next").dataset.action, "required");
  assert.equal(JSON.stringify(item), original, "Reading a newer waiting report must not rewrite workflow evidence");

  item.progress = { ...item.reportedProgress, updatedAtUtc: "2026-12-28T07:03:00Z" };
  item.reportedProgress = { ...item.progress };
  await ui.refresh();
  assert.equal(ui.get("workflow-status").textContent, "Completed",
    "A stale wait report must not override the newer completed task receipt");
  assert.equal(ui.get("workflow-next").dataset.action, "informational");
  assert.equal(ui.requests.some(entry => ["/api/conversation/send", "/api/workflow/decision",
    "/api/handoff"].includes(entry.url)), false);
});

test("Stage updates show reported progress and next stages without inventing a handoff", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [
    { id: "requirements", status: "running" },
    { id: "architecture", status: "pending", dependsOn: ["requirements"] },
  ];
  item.progress = { stage: "requirements", status: "running", summary: "Reviewing the business goals." };
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  let task = ui.get("workflow-tasks").children[0];
  assert.equal(task.children[1].textContent, "Reviewing the business goals.");
  assert.equal(task.children.some((child) => child.textContent.startsWith("Next stages:")), false);
  item.workflow.tasks[0].status = "completed";
  item.progress = { stage: "architecture", status: "running", summary: "Designing the solution." };
  await ui.refresh();
  task = ui.get("workflow-tasks").children[0];
  assert.equal(task.children[0].children[1].textContent, "Completed");
  assert.equal(task.children[1].textContent, "Next stages: Architecture design (Pending).");
  assert.equal(ui.get("workflow-tasks").children[1].children.length, 2);
  item.workflow.tasks[1].status = "running";
  await ui.refresh();
  assert.equal(ui.get("workflow-tasks").children[0].children[1].textContent,
    "Next stages: Architecture design (Running).");
  assert.equal(ui.get("workflow-tasks").children[1].children[1].textContent,
    "Designing the solution.");
});

test("Workflow approval is explicit, survives read-only polls, and never retries unknown delivery", async () => {
  const item = multiAgentScenario();
  const ui = await portal({ items: [item], workflowDecision: { status: "unknown", error: "Check VS Code." } });
  ui.navigate("build");
  await ui.choose();
  const checkbox = ui.get("workflow-confirm-deployment");
  checkbox.checked = true;
  checkbox.listeners.change();
  assert.equal(ui.get("workflow-approve-deployment").disabled, false);
  await ui.refresh();
  assert.equal(ui.get("workflow-confirm-deployment"), checkbox);
  assert.equal(checkbox.checked, true);
  await ui.approveWorkflow("deployment");
  await ui.refresh();
  await ui.approveWorkflow("deployment");
  const sent = ui.requests.filter((entry) => entry.url === "/api/workflow/decision");
  assert.equal(sent.length, 1);
  assert.deepEqual(Object.keys(JSON.parse(sent[0].options.body)).sort(),
    ["confirmed", "fingerprint", "kind", "projectSlug", "requestId"]);
  assert.equal(ui.get("workflow-approve-deployment").disabled, true);
  assert.equal(ui.get("workflow-reviews").children[0].children.at(-1).textContent.includes("No automatic retry"), true);
});

test("Recorded approval replaces the sent label without cached delivery masking it", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [{ id: "deployment", status: "pending" }];
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  ui.get("workflow-confirm-deployment").checked = true;
  ui.get("workflow-confirm-deployment").listeners.change();
  await ui.approveWorkflow("deployment");
  assert.equal(ui.get("workflow-approve-deployment").textContent, "Approval sent");
  assert.equal(ui.get("workflow-approve-deployment").disabled, true);
  item.workflow.reviews[0].status = "approved";
  item.workflow.tasks[0].status = "running";
  await ui.refresh();
  assert.equal(ui.get("workflow-approve-deployment").textContent, "Deployment approved");
  assert.equal(ui.get("workflow-confirm-deployment").checked, true);
  const stage = ui.get("workflow-tasks").children[0];
  assert.match(elementText(stage), /Your approval has been recorded/);
  assert.doesNotMatch(elementText(stage), /approval recording are not confirmed/);
  item.workflow.tasks[0].status = "completed";
  await ui.refresh();
  assert.equal(ui.get("workflow-approve-deployment").textContent, "Deployment approved");
  item.workflow.reviews[0].status = "stale";
  await ui.refresh();
  assert.equal(ui.get("workflow-approve-deployment").textContent, "Updated review needed");
  assert.match(elementText(ui.get("workflow-tasks")), /This review is stale/);
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/workflow/decision").length, 1);
});

test("Deployment failure waits for a repaired review and a new explicit retry approval", async () => {
  const item = multiAgentScenario();
  item.workflow.tasks = [{ id: "deployment", status: "pending" }];
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  ui.get("workflow-confirm-deployment").checked = true;
  ui.get("workflow-confirm-deployment").listeners.change();
  await ui.approveWorkflow("deployment");
  item.workflow.reviews[0].status = "approved";
  item.workflow.tasks[0].status = "failed";
  await ui.refresh();
  assert.equal(ui.get("workflow-approve-deployment").textContent, "Deployment needs repair");
  assert.equal(ui.get("workflow-approve-deployment").disabled, true);
  assert.match(elementText(ui.get("workflow-tasks")), /Unchanged approved scope needs no new approval/);
  item.workflow.reviews[0] = { ...item.workflow.reviews[0],
    status: "waiting_for_user", fingerprint: "c".repeat(64), details: {
      ...item.workflow.reviews[0].details, retry: { failure: "Image publication failed.",
        repair: "Image wiring corrected.", validation: "Focused checks passed." },
    } };
  item.workflow.tasks[0].status = "pending";
  await ui.refresh();
  assert.equal(ui.get("workflow-confirm-deployment").checked, false);
  assert.equal(ui.get("workflow-approve-deployment").textContent, "Approve: Retry Azure deployment");
  assert.equal(ui.get("workflow-approve-deployment").disabled, true);
  assert.match(elementText(ui.get("workflow-tasks")), /What was fixed.*Image wiring corrected/);
  await ui.approveWorkflow("deployment");
  await ui.refresh();
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/workflow/decision").length, 1);
  ui.get("workflow-confirm-deployment").checked = true;
  ui.get("workflow-confirm-deployment").listeners.change();
  await ui.approveWorkflow("deployment");
  const sent = ui.requests.filter((entry) => entry.url === "/api/workflow/decision")
    .map((entry) => JSON.parse(entry.options.body));
  assert.equal(sent.length, 2);
  assert.equal(sent[1].fingerprint, "c".repeat(64));
  assert.notEqual(sent[0].requestId, sent[1].requestId);
});

test("Changed scope and selection clear workflow confirmation; failed delivery retries only explicitly", async () => {
  const item = multiAgentScenario(), workflowDecision = { status: "failed", error: "Not submitted." };
  const ui = await portal({ items: [item, { ...scenario("running"), projectSlug: "other-scenario" }], workflowDecision });
  ui.navigate("build");
  await ui.choose();
  let checkbox = ui.get("workflow-confirm-deployment");
  checkbox.checked = true;
  checkbox.listeners.change();
  item.workflow.reviews[0].details.owner = "changed-owner";
  await ui.refresh();
  assert.equal(ui.get("workflow-confirm-deployment").checked, false);
  checkbox = ui.get("workflow-confirm-deployment");
  checkbox.checked = true;
  checkbox.listeners.change();
  await ui.approveWorkflow("deployment");
  assert.equal(ui.get("workflow-approve-deployment").disabled, false,
    `Failed delivery enables explicit retry: checked=${ui.get("workflow-confirm-deployment").checked}; `
      + ui.get("workflow-reviews").children[0].children.at(-1).textContent);
  await ui.refresh();
  assert.equal(ui.get("workflow-approve-deployment").disabled, false, "Read-only polling preserves retry");
  workflowDecision.status = "dispatched";
  await ui.approveWorkflow("deployment");
  const sent = ui.requests.filter((entry) => entry.url === "/api/workflow/decision");
  assert.equal(sent.length, 2);
  assert.equal(JSON.parse(sent[0].options.body).requestId, JSON.parse(sent[1].options.body).requestId);
  await ui.selectSlug("other-scenario");
  assert.equal(ui.get("agent-workflow").hidden, true);
  checkbox.checked = true;
  checkbox.listeners.change();
  await ui.approveWorkflow("deployment");
  assert.equal(ui.requests.filter((entry) => entry.url === "/api/workflow/decision").length, 2);
});

test("Unreadable multi-agent state is an explicit error, not a legacy approval fallback", async () => {
  const item = multiAgentScenario();
  item.workflow = { initialized: null, error: "Cannot read multi-agent workflow: corrupt JSON",
    tasks: [], reviews: [], limitations: [] };
  const ui = await portal({ items: [item] });
  ui.navigate("build");
  await ui.choose();
  assert.equal(ui.get("workflow-error").hidden, false);
  assert.match(ui.get("workflow-error").textContent, /corrupt JSON/);
  assert.equal(ui.get("workflow-reviews").children.length, 0);
  assert.equal(ui.get("open-composition").hidden, true);
  assert.equal(ui.requests.some((entry) => ["/api/workflow/decision", "/api/conversation/send",
    "/api/handoff", "/api/scoping-response"].includes(entry.url)), false);
});

test("Overview groups reference and hack scenarios together by their current evidence", async () => {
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
  const ui = await portal({ items: [ready, building, completed, blocked, stale, unapproved], hash: "#flow" });
  const columns = () => ui.get("board").children;
  assert.deepEqual(columns().map((column) => column.children[0].textContent), [
    "Building (1)", "Pending (2)", "Ready for hack creation (1)",
    "Building hack (1)", "Completed hack creation (1)",
  ]);
  assert.ok(columns()[1].children.slice(1).every(card => card.dataset.attention === "updates"));
  assert.equal(ui.get("hack-empty").hidden, true);
  assert.equal(ui.get("hack-select").hidden, false);
  assert.equal(columns()[3].children[1].children[0].textContent, "Test scenario");
  assert.match(columns()[3].children[1].children[1].textContent, /Create hack \/ Learner starter: Building hack/);
  await columns()[4].children[1].listeners.click();
  assert.equal(ui.location.hash, "#hack");
  assert.equal(ui.get("active-project").value, "completed");
  assert.equal(ui.get("hack-status").textContent, "Completed hack creation");
  assert.equal(ui.get("hack-select").hidden, true);
  assert.equal(ui.get("hack-detail").hidden, false);
  assert.equal(ui.requests.some((request) => request.options.method === "POST"
    && ["/api/handoff", "/api/conversation/send"].includes(request.url)), false);
  completed.actions.canExport = false;
  completed.composition = { status: "packages_validated" };
  completed.progress.stage = "hack-validation";
  await ui.get("refresh").listeners.click();
  assert.ok(columns().some(column => column.children[0].textContent === "Building hack (2)"));
  assert.equal(columns().some(column => column.children[0].textContent === "Completed hack creation (0)"), false);
});

test("Overview merges running work and clears update highlights when issues are repaired", async () => {
  const items = ["normal", "updates"].map((slug) => {
    const item = multiAgentScenario();
    item.projectSlug = slug;
    item.title = slug;
    item.progress = { stage: "application", status: "running", summary: "Implementing sample data." };
    item.workflow.reviews = [];
    item.workflow.tasks = [
      { id: "bicep", status: slug === "updates" ? "stale" : "completed", summary: "Check infrastructure wiring." },
      { id: "application", status: "running", summary: "Implementing sample data." },
    ];
    return item;
  });
  const original = JSON.stringify(items);
  const ui = await portal({ items, hash: "#flow" });
  const columns = () => ui.get("board").children;
  assert.deepEqual(columns().map(column => column.children[0].textContent), ["In progress (2)"]);
  const [normal, updates] = columns()[0].children.slice(1);
  assert.equal(normal.dataset.attention, undefined);
  assert.equal(updates.dataset.attention, "updates");
  assert.equal(updates.children.find(child => child.className === "card-attention").textContent, "Updates needed");
  assert.match(updates.children[1].textContent, /Application and sample data: In progress$/);
  assert.equal(JSON.stringify(items), original);
  items[1].workflow.tasks[0].status = "completed";
  await ui.refresh();
  assert.deepEqual(columns().map(column => column.children[0].textContent), ["In progress (2)"]);
  const repaired = columns()[0].children[2];
  assert.notEqual(repaired, updates);
  assert.equal(repaired.dataset.attention, undefined);
  assert.equal(repaired.children.some(child => child.className === "card-attention"), false);
  assert.equal(ui.requests.some(entry => ["/api/handoff", "/api/conversation/send",
    "/api/workflow/decision"].includes(entry.url)), false);
});

test("Overview keeps non-running repairs in Pending without hiding approval, input or unreadable state", async () => {
  const items = ["pending", "blocked", "failed", "approval", "input", "unavailable"].map((slug) => {
    const item = multiAgentScenario();
    item.projectSlug = slug;
    item.title = slug;
    const status = slug === "input" ? "waiting_for_user"
      : ["blocked", "failed"].includes(slug) ? slug : "pending";
    item.progress = { stage: "application", status, summary: `${slug} stage report.` };
    item.workflow.reviews = [];
    item.workflow.tasks = [{ id: "application", status, summary: item.progress.summary }];
    return item;
  });
  items[3].workflow.reviews = [{ kind: "deployment", status: "waiting_for_user", fingerprint: "a".repeat(64),
    summary: "Review the proposed deployment scope.", details: {} }];
  items[5].workflow.error = "Unable to read workflow state.";
  items[5].workflow.tasks = [];
  const original = JSON.stringify(items);
  const ui = await portal({ items, hash: "#flow" });
  const columns = ui.get("board").children;
  assert.deepEqual(columns.map(column => column.children[0].textContent), [
    "Your approval needed (1)", "Your input needed (1)", "Pending (3)", "Status unavailable (1)",
  ]);
  const cards = new Map(columns.flatMap(column => column.children.slice(1))
    .map(card => [card.children[0].textContent, card]));
  assert.equal(cards.get("pending").dataset.attention, undefined);
  for (const slug of ["blocked", "failed"]) {
    assert.equal(cards.get(slug).dataset.attention, "updates");
    assert.match(cards.get(slug).children[1].textContent, /Application and sample data: Pending$/);
    assert.equal(cards.get(slug).children.find(child => child.className === "card-attention").textContent,
      "Updates needed");
  }
  assert.equal(cards.get("approval").dataset.attention, "approval");
  assert.equal(cards.get("approval").children.find(child => child.className === "card-attention").textContent,
    "Approval needed");
  assert.equal(cards.get("input").dataset.attention, "input");
  assert.equal(cards.get("input").children.find(child => child.className === "card-attention").textContent,
    "Input needed");
  assert.equal(cards.get("unavailable").dataset.attention, "unavailable");
  assert.match(elementText(cards.get("unavailable")), /Progress could not be read/);
  assert.equal(JSON.stringify(items), original);
  assert.equal(ui.requests.some(entry => ["/api/handoff", "/api/conversation/send",
    "/api/workflow/decision"].includes(entry.url)), false);
});

test("Overview preserves legacy hack input requests when regrouping attention cards", async () => {
  const item = scenario("waiting_for_user", { canCompose: true });
  item.progress.stage = "hack-coach";
  const ui = await portal({ items: [item], hash: "#flow" });
  assert.deepEqual(ui.get("board").children.map(column => column.children[0].textContent), ["Waiting for you (1)"]);
  const card = ui.get("board").children[0].children[1];
  assert.equal(card.dataset.attention, "input");
  assert.equal(card.children.find(child => child.className === "card-attention").textContent, "Input needed");
  assert.match(card.children[1].textContent, /Create hack \/ Coach materials: Waiting for you$/);
});

test("Overview preserves existing links with a single board, loading feedback and an empty state", async () => {
  const ui = await portal({ hash: "#flow" });
  assert.equal(ui.get("view-flow").hidden, false);
  assert.equal(ui.get("nav-flow")["aria-current"], "page");
  assert.equal(ui.get("project-switch").hidden, true);
  assert.equal(ui.get("conversation").hidden, true);
  assert.equal(ui.get("flow-empty").hidden, false);
  assert.equal(ui.get("flow-summary").textContent, "0 scenarios across all workspaces.");
  assert.equal((html.match(/id="board"/g) || []).length, 1);
  assert.doesNotMatch(html, /id="hack-board"|id="refresh-hack"|id="scenarios-title"/);
  const flow = html.slice(html.indexOf('id="view-flow"'), html.indexOf('id="editor-permissions"'));
  assert.match(flow, /id="board"/);
  ui.navigate("build");
  ui.navigate("flow");
  assert.equal(ui.get("overview-title").focused, true);
  assert.equal(ui.storage.get("fbcbuilder-active-view"), "flow");
  const restored = await portal({ savedView: "flow" });
  assert.equal(restored.get("view-flow").hidden, false);
  ui.location.hash = "#system";
  ui.listeners.hashchange();
  assert.equal(ui.get("view-flow").hidden, true);
  ui.location.hash = "#flow";
  ui.listeners.hashchange();
  assert.equal(ui.get("view-flow").hidden, false);
  assert.equal(ui.requests.some(entry => ["/api/handoff", "/api/conversation/send",
    "/api/workflow/decision"].includes(entry.url)), false);
});

test("Overview follows the current phase without advertising unstarted hack tasks as pending hacks", async () => {
  const item = multiAgentScenario();
  item.progress = { stage: "application", status: "running", summary: "Implementing sample data." };
  item.workflow.reviews = [];
  item.workflow.tasks = [
    ...["requirements", "architecture", "diagrams", "bicep", "application", "local-validation",
      "deployment", "live-validation"].map(id => ({ id, status: id === "application" ? "running" : "completed" })),
    ...["hack-content", "hack-starter", "hack-coach", "hack-validation", "publication"]
      .map(id => ({ id, status: "pending" })),
  ];
  const evidence = JSON.stringify(item);
  const ui = await portal({ items: [item], hash: "#flow" });
  const card = () => ui.get("board").children.flatMap(column => column.children.slice(1))[0];
  assert.equal(ui.get("flow-summary").textContent, "1 scenario across all workspaces.");
  assert.match(elementText(card()), /Build & validate \/ Application and sample data: In progress/);
  assert.equal(JSON.stringify(item), evidence);
  ui.navigate("hack");
  assert.equal(ui.get("active-project").children.length, 1);
  assert.equal(ui.get("hack-empty").hidden, false);
  assert.equal(ui.get("agent-workflow").hidden, true);
  ui.navigate("flow");
  await card().listeners.click();
  assert.equal(ui.location.hash, "#build");
  assert.equal(ui.get("active-project").value, item.projectSlug);
  item.workflow.tasks.find(task => task.id === "application").status = "completed";
  item.progress.status = "completed";
  await ui.refresh();
  assert.match(elementText(card()), /Build & validate \/ Test the deployed scenario: Pending/);
  item.approval = { approved: true };
  item.stages = ["requirements", "architecture", "diagrams", "bicep", "application", "local-validation",
    "deployment", "live-validation", "review"].map(id => ({ id, status: "completed" }));
  await ui.refresh();
  assert.match(elementText(card()), /Create hack \/ Hack challenges: Pending/);
  await card().listeners.click();
  assert.equal(ui.location.hash, "#hack");
  item.workflow.tasks.find(task => task.id === "hack-content").status = "running";
  await ui.refresh();
  assert.match(elementText(card()), /Create hack \/ Hack challenges: In progress/);
  for (const task of item.workflow.tasks) if (task.id.startsWith("hack-")) task.status = "completed";
  item.composition = { status: "packages_validated" };
  await ui.refresh();
  assert.match(elementText(card()), /Create hack \/ Validate hack package: Completed/);
  item.workflow.reviews = [{ kind: "publication", status: "waiting_for_user", summary: "Review publication.",
    fingerprint: "a".repeat(64), details: {} }];
  await ui.refresh();
  assert.match(elementText(card()), /GitHub publication \/ GitHub publication: Your approval needed/);
  await card().listeners.click();
  assert.equal(ui.location.hash, "#deploy");
  assert.equal(ui.get("test-kind").value, "scenario");
  assert.equal(ui.get("test-scenario").value, item.projectSlug);
  assert.equal(ui.get("agent-workflow").parentNode, ui.get("workflow-test-slot"));
  item.workflow.tasks.find(task => task.id === "publication").status = "completed";
  item.workflow.reviews[0].status = "approved";
  await ui.refresh();
  assert.match(elementText(card()), /GitHub publication \/ GitHub publication: Completed/);
  assert.equal(ui.requests.some(entry => ["/api/handoff", "/api/conversation/send",
    "/api/workflow/decision", "/api/test-preview", "/api/test-publication"].includes(entry.url)), false);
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
  assert.equal(ui.get("board").children.length, 1);
  assert.equal(ui.get("board").children[0].children[0].textContent, "Completed hack creation (1)");
  ui.navigate("hack");
  assert.equal(ui.get("active-project").children[1].value, "test-scenario");
  await ui.get("board").children[0].children[1].listeners.click();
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
    assert.equal(ui.get("board").children.length, 1);
    assert.doesNotMatch(ui.get("board").children[0].children[0].textContent, /Completed hack creation/);
  }
  item.stages[0].status = "available";
  item.approval.approved = false;
  await ui.refresh();
  assert.doesNotMatch(ui.get("board").children[0].children[0].textContent, /Completed hack creation/);
  item.approval.approved = true;
  item.composition.status = "stale";
  await ui.refresh();
  assert.doesNotMatch(ui.get("board").children[0].children[0].textContent, /Completed hack creation/);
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
  assert.equal(ui.get("board").children.length, 1);
  assert.equal(ui.get("board").children[0].children[0].textContent, "Ready for hack creation (1)");
  item.stages.find((stage) => stage.id === "live-validation").status = "blocked";
  await ui.refresh();
  assert.equal(ui.get("active-project").children.length, 1);
  assert.equal(ui.get("active-project").value, "");
  assert.equal(ui.get("hack-detail").hidden, true);
  assert.equal(ui.get("open-agent").hidden, true);
  assert.equal(ui.get("board").children.length, 1);
  assert.doesNotMatch(ui.get("board").children[0].children[0].textContent, /Ready for hack creation/);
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
