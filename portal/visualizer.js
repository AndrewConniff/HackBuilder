"use strict";
const $ = (id) => document.getElementById(id);
let selected = "";
let scenarios = [];
let scenarioLoadState = "loading";
let scenarioLoadError = "";
let busy = false;
let polling = false;
let scenarioGeneration = 0;
let fileSignature = "";
let diagramSignature = "";
let selectionVersion = 0;
let reviewContext = null;
let reviewSignature = "";
let readinessEvidenceSignature = "";
let preparationOutcomesSignature = "";
let scopingContentSignature = "";
let deploymentSummaryContext = null;
let deploymentSummarySignature = "";
let deploymentSummarySupported = false;
let readinessDecisionSupported = false;
let deploymentDecisionSupported = false;
let milestoneActionsSupported = false;
let milestonePrerequisitesSupported = false;
let suitabilityContext = null;
let suitabilitySupported = false;
const suitabilityRequests = new Map();
const milestoneRequests = new Map();
const expandedMilestoneActions = new Set();
const workflowRequests = new Map();
const openWorkflowTasks = new Set();
const workflowControls = new Map();
let workflowSignature = "";
let workflowTaskSignature = "";
let workflowSending = "";
let scopingDraftSlug = "";
let scopingPendingSlug = "";
let briefDisplayKey = "";
let systemBusy = false;
let systemReport = null;
let systemIdentity = null;
let azdConnectionsSupported = false;
let connectionDiagnosticsSupported = false;
const connectionObservations = new Map();
let projectSignature = "";
const boardSignatures = new Map();
const milestoneSignatures = new Map();
let viewVersion = 0;
let reuseDiscoveryEnabled = false;
let briefMatchContext = "";
let briefMatchMessage = "";
let importSource = null;
let importSupported = false;
let deleteSupported = false;
let recoverySupported = false;
let chatActivitySupported = false;
let reportDetailsSupported = false;
let deletionTarget = "";
let recoveryTarget = "";
let recoveryChatText = "";
let recoveryProgress = null;
let recoveryInvalidated = false;
let orphanWorkspace = null;
const conversations = new Map();
const conversationDrafts = new Map();
const recoveryRequests = new Map();
const recoveryText = "Please recover this scenario in this existing conversation. Inspect the saved brief, "
  + "progress, actual artifacts, validation evidence and the current blocker; identify the last verified work "
  + "without treating status reports or artifact presence as proof. Preserve existing work and user decisions, "
  + "diagnose and repair in-scope issues, and resume only as far as existing authorizations permit. "
  + "For changed reuse sources, require an explicit new source review and fresh brief confirmation; never "
  + "replace fingerprints or bypass source checks. Respect scoping-only boundaries and stop for missing "
  + "permissions, approvals or external blockers. This request grants no new Azure, deployment, suitability, "
  + "composition or publication approval. Report the findings, next action and actual progress to the portal.";
const recoveryConfirmedText = (slug) => `${recoveryText} `
  + `The user typed the exact scenario name ${slug} in the portal recovery confirmation dialog.`;
const continuationText = (slug) => `${recoveryConfirmedText(slug)} `
  + "Continue the unfinished agent-owned work: diagnose, repair and rerun acceptance until the phase passes. "
  + "Coordinate fixes with the responsible specialists and resume dependent work after revalidation. "
  + "Do not stop after a partial repair or ask the user to debug ordinary technical failures. "
  + "Change strategy instead of repeating an unchanged failure. Do not duplicate in-flight work. "
  + "If an external dependency, permission, policy or approval genuinely blocks progress, report the exact "
  + "missing action and its owner in the portal. Existing authorization and all review guards still apply.";
let conversationKey = "";
let conversationSignature = "";
let conversationSending = "";
const views = ["flow", "create", "build", "hack", "test", "system"];
const initialFragment = location.hash.slice(1);
const explicitStartView = views.includes(["deploy", "test"].includes(initialFragment) ? "test" : initialFragment);
const referenceStages = ["requirements", "architecture", "diagrams", "bicep", "application",
  "local-validation", "deployment", "live-validation", "review"];

function showView(view, focus = false) {
  viewVersion++;
  if (!views.includes(view)) view = "create";
  for (const name of views) {
    $(`view-${name}`).hidden = name !== view;
    $(`nav-${name}`).setAttribute("aria-current", name === view ? "page" : "false");
  }
  $("project-switch").hidden = !["build", "hack"].includes(view);
  $("preview").hidden = true;
  drawBoard();
  updateSelectionVisibility();
  if (focus) {
    const title = { flow: "overview-title", create: "intake-title", build: "build-title", hack: "hack-title-heading",
      test: "test-title", system: "system-title" }[view];
    $(title).focus();
  }
}
function navigate(view) {
  location.hash = view === "test" ? "#deploy" : `#${view}`;
  writeActiveStorage(activeViewKey, view);
  showView(view, true);
}
function viewFromHash() {
  const fragment = location.hash.slice(1);
  if (fragment === "test") history.replaceState(history.state, "", "#deploy");
  return ["test", "deploy"].includes(fragment) ? "test" : fragment;
}
function initializeNavigation() {
  showView(viewFromHash());
  for (const view of views) {
    $(`nav-${view}`).addEventListener("click", (event) => {
      event.preventDefault();
      navigate(view);
    });
    if (view !== "flow") $(`flow-${view}`).addEventListener("click", (event) => {
      event.preventDefault();
      if (view === "create") $("import-heading").focus();
      else navigate(view);
    });
  }
  addEventListener("hashchange", () => {
    const view = viewFromHash();
    writeActiveStorage(activeViewKey, view);
    showView(view, true);
  });
}

function initializeAppearance() {
  const key = "fbcbuilder-theme";
  const system = matchMedia("(prefers-color-scheme: dark)");
  const selector = $("theme");
  const notice = $("theme-notice");
  const storageError = (value) => {
    if (!["SecurityError", "QuotaExceededError"].includes(value.name)) throw value;
    console.warn("Appearance preference could not be stored by this browser.", value);
    notice.textContent = "Appearance applies to this tab only because browser storage is unavailable.";
    notice.hidden = false;
  };
  const apply = () => {
    document.documentElement.dataset.theme = selector.value === "system"
      ? (system.matches ? "dark" : "light") : selector.value;
  };
  const read = () => {
    selector.value = "system";
    try {
      const saved = localStorage.getItem(key);
      if (saved === "light" || saved === "dark") selector.value = saved;
      else if (saved !== null) console.warn("Ignoring an invalid saved appearance preference; using the system theme.");
    } catch (value) { storageError(value); }
    apply();
  };
  read();
  selector.addEventListener("change", () => {
    apply();
    try {
      if (selector.value === "system") localStorage.removeItem(key);
      else localStorage.setItem(key, selector.value);
      notice.hidden = true;
    } catch (value) { storageError(value); }
  });
  system.addEventListener("change", () => { if (selector.value === "system") apply(); });
  addEventListener("storage", (event) => {
    if (event.key === key || event.key === null) read();
  });
}

function listenForPortalRefresh() {
  const notice = $("portal-refresh-request");
  $("portal-refresh-confirm").addEventListener("click", () => location.reload());
  $("portal-refresh-dismiss").addEventListener("click", () => { notice.hidden = true; });
  const events = new EventSource("/api/portal-tab/events");
  events.addEventListener("refresh-request", async (event) => {
    notice.hidden = false;
    notice.scrollIntoView({ block: "nearest" });
    try {
      const result = await api("/api/portal-tab/acknowledge", { requestId: event.data });
      if (!result.accepted) notice.hidden = true;
    } catch (value) { error(value); }
  });
}

async function api(url, body) {
  let response;
  try {
    response = await fetch(url, body === undefined ? {} : {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
  } catch (value) {
    if (value.name !== "TypeError") throw value;
    throw new Error("Cannot reach the local portal. Check that the FBC Builder runtime is running. "
      + "Your last action was not acknowledged; check its status before retrying.");
  }
  const value = await response.json();
  if (!response.ok) {
    const failure = new Error(value.error || `Request failed (${response.status}).`);
    failure.httpStatus = response.status;
    failure.orphanWorkspace = value.orphanWorkspace;
    throw failure;
  }
  return value;
}
function error(value, id = "error") { $(id).textContent = value.message; $(id).hidden = false; }
function displayScenario(item) {
  if (!multiAgent(item) || item.workflow.error) return item;
  const progress = item.reportedProgress || item.progress;
  const reports = [...Object.entries(progress?.steps || {}).map(([stage, report]) => ({ ...report, stage })),
    ...(Array.isArray(progress?.events) ? progress.events : []), progress]
    .filter((report) => report && Number.isFinite(Date.parse(report.updatedAtUtc)));
  const restarted = new Set();
  const tasksWithReports = (item.workflow.tasks || []).map((task) => {
    const latest = reports.filter((report) => report.stage === task.id)
      .sort((left, right) => Date.parse(right.updatedAtUtc) - Date.parse(left.updatedAtUtc))[0];
    if (!latest || !["running", "pending", "blocked", "failed", "waiting_for_user"].includes(latest.status)
        || !Number.isFinite(Date.parse(task.updatedAtUtc))
        || Date.parse(latest.updatedAtUtc) <= Date.parse(task.updatedAtUtc)) return task;
    if (["completed", "stale"].includes(task.status)) restarted.add(task.id);
    return { ...task, status: latest.status, summary: latest.summary, nextAction: latest.nextAction,
      updatedAtUtc: latest.updatedAtUtc, ready: false,
      restartReported: ["completed", "stale"].includes(task.status) };
  });
  let affected = true;
  while (affected) {
    affected = false;
    for (const task of tasksWithReports) {
      if (!restarted.has(task.id) && task.dependsOn?.some((id) => restarted.has(id))) {
        restarted.add(task.id);
        affected = true;
      }
    }
  }
  item = { ...item, workflow: { ...item.workflow, tasks: tasksWithReports.map((task) =>
    task.status === "completed" && restarted.has(task.id) ? { ...task, status: "stale", ready: false,
      summary: "Earlier results need to be checked again after an upstream stage was restarted." } : task) } };
  const tasks = item.workflow.tasks || [];
  const running = tasks.filter((task) => task.status === "running")
    .sort((left, right) => (Date.parse(right.updatedAtUtc) || 0) - (Date.parse(left.updatedAtUtc) || 0));
  if (!running.length) return item;
  const reported = item.reportedProgress || item.progress;
  const attention = tasks.find((task) => ["failed", "blocked", "stale", "waiting_for_user"].includes(task.status));
  const review = item.workflow.reviews?.find((entry) => entry.status === "waiting_for_user");
  if (!attention && !review && ["failed", "blocked", "waiting_for_user"].includes(reported.status)
      && (!reported.updatedAtUtc || !running[0].updatedAtUtc
        || Date.parse(reported.updatedAtUtc) >= Date.parse(running[0].updatedAtUtc))) return item;
  const reviewStage = review && {
    deployment: "deployment", suitability: "live-validation", publication: "publication",
  }[review.kind];
  const task = attention || (review && (tasks.find((entry) => entry.id === reviewStage) || { id: reviewStage }))
    || running[0];
  const status = attention ? task.status === "stale" ? "blocked" : task.status
    : review ? "waiting_for_user" : "running";
  const matchingReport = reported.stage === task.id && reported.status === status;
  const summary = review && !attention ? review.summary
    : matchingReport ? reported.summary
    : task.summary && task.summary !== "Contract prepared; native task invocation is not yet proven."
      ? task.summary : `${workflowTaskTitles[task.id] || task.id}: ${workflowTaskStatuses[status] || status}.`;
  return { ...item, reportedProgress: reported, progress: {
    ...item.progress, stage: task.id, status, summary,
    updatedAtUtc: review && !attention ? review.updatedAtUtc : task.updatedAtUtc || reported.updatedAtUtc,
    nextAction: matchingReport ? reported.nextAction : task.nextAction,
    decision: matchingReport ? reported.decision : undefined,
    independentWork: matchingReport ? reported.independentWork : undefined,
  } };
}
function latestStageReport(progress, stage) {
  return [...(Array.isArray(progress?.events) ? progress.events : []),
    ...(progress?.steps?.[stage] ? [{ ...progress.steps[stage], stage }] : []),
    ...(progress?.stage === stage ? [progress] : [])]
    .filter((entry) => entry?.stage === stage && Number.isFinite(Date.parse(entry.updatedAtUtc)))
    .sort((left, right) => Date.parse(right.updatedAtUtc) - Date.parse(left.updatedAtUtc))[0];
}
function pendingCompletionReport(progress, task) {
  const report = latestStageReport(progress, task.id);
  return task.status === "pending" && report?.status === "completed"
    && typeof report.summary === "string" && report.summary.trim()
    && Date.parse(report.updatedAtUtc) > Date.parse(task.updatedAtUtc) ? report : null;
}
function workflowExperience(item, view = "build") {
  const progress = item.reportedProgress || item.progress || {};
  const source = item.workflow?.tasks || [];
  const stages = source.filter((task) => view === "build" ? referenceStages.includes(task.id)
    : view === "hack" ? task.id.startsWith("hack-") : task.id === "publication").map((task) => {
    const reports = [...(Array.isArray(progress.events) ? progress.events : []),
      ...(progress.steps?.[task.id] ? [{ ...progress.steps[task.id], stage: task.id }] : []),
      ...(progress.stage === task.id ? [progress] : [])]
      .filter((entry) => entry?.stage === task.id && entry.status === task.status
        && typeof entry.summary === "string" && entry.summary.trim())
      .sort((left, right) => (Date.parse(right.updatedAtUtc) || 0) - (Date.parse(left.updatedAtUtc) || 0));
    const latest = reports[0];
    const useReport = latest && (!task.updatedAtUtc
      || Date.parse(latest.updatedAtUtc) >= Date.parse(task.updatedAtUtc)
      || task.summary === "Contract prepared; native task invocation is not yet proven.");
    return { ...task, summary: useReport ? latest.summary : task.summary,
      nextAction: useReport ? latest.nextAction || task.nextAction : task.nextAction,
      updatedAtUtc: useReport ? latest.updatedAtUtc : task.updatedAtUtc };
  });
  const kinds = view === "build" ? ["deployment", "suitability"] : view === "test" ? ["publication"] : [];
  const reviews = (item.workflow?.reviews || []).filter((review) => kinds.includes(review.kind));
  const review = reviews.find((entry) => entry.status === "waiting_for_user");
  const running = stages.filter((task) => task.status === "running");
  const issues = stages.filter((task) => ["blocked", "failed", "stale"].includes(task.status));
  const reportedCompletions = stages.map((task) => ({ task, report: pendingCompletionReport(progress, task) }))
    .filter(({ report }) => report);
  const staleReviews = reviews.filter((entry) => entry.status === "stale");
  const waiting = stages.find((task) => task.status === "waiting_for_user") || (() => {
    if (progress.status !== "waiting_for_user" || !Number.isFinite(Date.parse(progress.updatedAtUtc))) return null;
    const task = stages.find((entry) => entry.id === progress.stage);
    if (!task || (Number.isFinite(Date.parse(task.updatedAtUtc))
        && Date.parse(progress.updatedAtUtc) <= Date.parse(task.updatedAtUtc))) return null;
    return { ...task, summary: progress.summary, nextAction: progress.nextAction,
      updatedAtUtc: progress.updatedAtUtc };
  })();
  const reviewStage = review && { deployment: "deployment", suitability: "live-validation",
    publication: "publication" }[review.kind];
  const current = (review && (stages.find((task) => task.id === reviewStage) || { id: reviewStage })) || waiting
    || running.find((task) => task.id === progress.stage) || running[0] || issues[0]
    || stages.find((task) => task.status === "pending")
    || [...stages].reverse().find((task) => task.status === "completed");
  const hasIssues = issues.length > 0 || staleReviews.length > 0 || reportedCompletions.length > 0;
  const status = item.workflow?.error ? "Status unavailable"
    : review ? "Your approval needed" : waiting ? "Your input needed"
      : running.length ? hasIssues ? "In progress - updates needed" : "In progress"
        : hasIssues ? "Needs attention"
          : stages.length && stages.every((task) => task.status === "completed") ? "Completed" : "Pending";
  const observed = [...(item.chatActivity?.events || [])]
    .filter((entry) => typeof entry?.summary === "string" && Number.isFinite(Date.parse(entry.observedAtUtc)))
    .sort((left, right) => Date.parse(right.observedAtUtc) - Date.parse(left.observedAtUtc));
  const action = observed[0];
  const activityIsNewer = action && running.length && !review && !waiting
    && (!current?.updatedAtUtc || Date.parse(action.observedAtUtc) > Date.parse(current.updatedAtUtc));
  const summary = item.workflow?.error ? "Progress could not be read. Previous reports cannot establish the current state."
    : review ? review.summary : waiting ? waiting.summary || progress.summary
      : current?.summary && current.summary !== "Contract prepared; native task invocation is not yet proven."
        ? current.summary : current ? workflowTaskDescriptions[current.id] || "Work is being prepared."
          : "No stage updates have arrived yet.";
  const commentary = item.chatActivity?.latestCommentary;
  const chatUpdate = commentary && typeof commentary.summary === "string" && commentary.summary.trim()
    && Number.isFinite(Date.parse(commentary.observedAtUtc)) && running.length && !review && !waiting
    && (!current?.updatedAtUtc || Date.parse(commentary.observedAtUtc) > Date.parse(current.updatedAtUtc))
    ? commentary : activityIsNewer ? action : null;
  const issueText = [...issues.map((task) => `${workflowTaskTitles[task.id] || task.id}: ${
    task.status === "stale" ? "needs revalidation" : task.status === "failed" ? "failed" : "blocked; agent action needed"}`),
  ...reportedCompletions.map(({ task }) =>
    `${workflowTaskTitles[task.id] || task.id}: completion reported; current workflow needs verification`),
  ...staleReviews.map((entry) => `${workflowTitles[entry.kind]} review: needs updating`)];
  let nextAction = item.workflow?.error ? "Refresh the portal. If the error remains, inspect the existing scenario chat."
    : review ? "Review the request in the highlighted stage below and submit your decision there."
      : waiting ? waiting.nextAction || "Read the question in this stage and reply in the scenario conversation."
        : hasIssues ? `${running.length ? "Work is continuing. " : ""}${issues.find((task) => task.nextAction)?.nextAction
          || "The agent must repair or revalidate the items listed below before dependent work continues."}${
          staleReviews.length ? " A changed deployment or publication scope needs a fresh review before another attempt." : ""}`
          : running.length ? "No action needed from you. The agent is working; new reports appear here automatically."
            : status === "Completed" ? "This phase is complete. Continue to the next available phase."
              : "Waiting for the agent to start the next stage. No approval is implied.";
  let needsUserAction = Boolean(item.workflow?.error || review || waiting);
  if (!item.workflow?.error && !review && !waiting && !running.length && status !== "Completed") {
    nextAction = `No workflow approval is currently requested. ${hasIssues ? nextAction
      : "The next stage has not been reported started."} Select Continue work to ask the existing agent to `
      + "check current activity and resume within existing approvals, or explain the exact external action needed.";
    needsUserAction = true;
  }
  return { stages, status, current, running, issues: issueText, summary, nextAction, needsUserAction, observed, review, chatUpdate,
    updatedAtUtc: review?.updatedAtUtc || current?.updatedAtUtc, updateLabel: "Latest stage report",
    chatUpdateLabel: chatUpdate === commentary ? "Recent chat update" : "Latest observed action" };
}
function stopObserved(item) {
  const observation = item.chatActivity;
  const stopped = Date.parse(observation?.observedAtUtc);
  const reports = [item.reportedProgress?.updatedAtUtc, item.progress.updatedAtUtc]
    .map((value) => Date.parse(value)).filter(Number.isFinite);
  const reportedAt = reports.length ? Math.max(...reports) : NaN;
  return ["running", "in_progress"].includes(item.progress.status)
    && observation?.lastSignal === "stop" && Number.isFinite(stopped) && Number.isFinite(reportedAt)
    && stopped >= reportedAt;
}
function activityConcern(item) {
  if (!["running", "in_progress"].includes(item.progress.status)
      || (item.progress.stage || "").startsWith("hack-")) return null;
  if (item.scoping?.canRespond && item.scoping.responseCurrent
      && (["failed", "dispatched"].includes(item.scoping.response?.continuation?.status)
        || briefConfirmed(item))) return null;
  if (stopObserved(item)) return "stop";
  const times = [item.progress.updatedAtUtc, item.reportedProgress?.updatedAtUtc, item.chatActivity?.observedAtUtc,
    ...(item.workflow?.tasks || []).filter((task) => task.status === "running").map((task) => task.updatedAtUtc)]
    .map((value) => Date.parse(value)).filter(Number.isFinite);
  if (!times.length) return item.chatLinks?.scenario ? "missing" : null;
  return Date.now() - Math.max(...times) >= 120000 ? "stale" : null;
}
function group(item, view = "build") {
  if (workflowManaged(item)) return workflowExperience(item, view).status;
  if (item.workflow?.error) return "Needs attention";
  if (item.scoping?.canRespond && item.scoping.responseCurrent
      && item.scoping.response?.continuation?.status === "failed") return "Needs attention";
  if (item.scoping?.canRespond && item.scoping.responseCurrent
      && item.scoping.response?.continuation?.status === "dispatched") return "Starting";
  if (briefConfirmed(item)) return "Ready to start";
  if (activityConcern(item) === "stop") return "Needs attention";
  if (item.progress.status === "handed_off" && item.progress.stage) return "Work pending";
  return { running: "Building", in_progress: "Building", pending: "Work pending", handed_off: "Starting",
    waiting_for_user: "Waiting for you", blocked: "Needs attention", failed: "Needs attention",
    completed: "Ready to export", approved: "Scenario approved", saved: "Ready to start" }[item.progress.status]
    || "Status unavailable";
}
function recoveryAvailable(item) {
  const category = group(item);
  if (multiAgent(item)) return ["Needs attention", "Status unavailable", "Pending"].includes(category);
  return category === "Needs attention" || category === "Building";
}
function hackGroup(item) {
  if (workflowManaged(item)) return workflowExperience(item, "hack").status;
  if (item.actions?.canExport) return "Completed hack creation";
  if (["blocked", "failed", "waiting_for_user"].includes(item.progress.status)) return "Needs attention";
  const hackStages = (item.stages || []).filter((stage) => stage.id.startsWith("hack-"));
  const started = hackStages.some((stage) =>
    ["running", "pending", "completed", "handed_off", "blocked", "failed", "waiting_for_user"].includes(stage.status));
  if ((item.progress.stage || "").startsWith("hack-") || started) {
    if (item.composition?.status === "stale"
        && !["running", "in_progress", "pending", "handed_off"].includes(item.progress.status)) return "Needs attention";
    return "Building hack";
  }
  if (item.composition?.status === "stale") return "Needs attention";
  return item.actions?.canCompose ? "Ready for hack creation" : "Status unavailable";
}
function briefConfirmed(item) {
  return Boolean(item.scoping?.canRespond && item.scoping.responseCurrent
    && item.scoping.canConfirm !== false && item.scoping.response?.decision === "confirmed");
}
function renderScopingResponse(item) {
  const canRespond = !workflowManaged(item) && item.scoping?.canRespond;
  if (workflowManaged(item)) $("scoping-response").hidden = true;
  const confirmed = briefConfirmed(item);
  const editing = !$("scoping-editor").hidden;
  const draft = $("scoping-changes").value.trim();
  const response = item.scoping?.response;
  const reusePending = item.scoping?.reuseSelection && item.scoping.canConfirm === false;
  const dispatched = Boolean(item.scoping?.responseCurrent && response?.continuation?.status === "dispatched");
  const confirmationSent = confirmed && dispatched && !draft;
  const needsReview = Boolean(canRespond && !dispatched);
  const confirmedForDisplay = Boolean(item.scoping?.responseCurrent && response?.decision === "confirmed"
    && dispatched && item.scoping?.canConfirm !== false);
  const displayKey = JSON.stringify([item.projectSlug, item.scoping?.fingerprint, confirmedForDisplay]);
  if (displayKey !== briefDisplayKey) {
    briefDisplayKey = displayKey;
    $("scoping-notes").open = !confirmedForDisplay || editing || Boolean(draft);
  }
  $("scoping-notes").dataset.attention = String(needsReview);
  $("brief-review-cue").textContent = !canRespond ? "Saved brief / reference copy"
    : scopingPendingSlug === selected ? "Sending your brief response..."
    : reusePending ? "Reuse assessment pending / fresh brief confirmation required"
    : dispatched ? confirmed ? "Brief confirmed / waiting for the agent's next update"
      : "Changes sent / waiting for a revised brief"
    : item.scoping?.responseCurrent && response?.continuation?.status === "failed"
      ? "Action needed: review the brief below, then retry using its confirmation or change controls."
      : "Ready for your review: read the brief below, then choose Modify brief or Confirm brief.";
  for (const id of ["scoping-request-changes", "scoping-open-chat", "scoping-cancel"]) $(id).disabled = busy || !canRespond;
  $("scoping-modify").disabled = busy || !canRespond || editing;
  $("scoping-modify").setAttribute("aria-expanded", String(editing));
  $("scoping-confirm").disabled = busy || !canRespond || item.scoping?.canConfirm === false || editing || confirmationSent;
  $("scoping-confirm").textContent = confirmationSent ? "Brief confirmed" : "Confirm brief";
  $("scoping-open-chat").textContent = "Open scenario chat";
  const changesSaved = canRespond && item.scoping.responseCurrent && response?.decision === "changes_requested";
  const responseText = !response ? ""
    : !item.scoping.responseCurrent ? "The brief changed after your response. Review it again before confirming."
    : response.decision === "confirmed"
      ? dispatched ? "Brief confirmed. Continuation requested in the existing scenario agent; waiting for its next progress report."
        : response.continuation?.status === "failed"
          ? "Brief confirmation was saved, but continuation was not acknowledged. Select Confirm brief to retry."
          : "Brief confirmed. Select Confirm brief to continue the normal workflow without writing a prompt."
      : `Changes requested: ${response.changes}\n${dispatched
        ? "Revision requested in the existing scenario agent. Waiting for the updated brief."
        : "The revision has not been acknowledged. Select Modify brief, then Save changes to retry."}`;
  $("scoping-response-status").textContent = scopingPendingSlug === selected ? "Saving your brief response..." : responseText;
  const context = `${item.projectSlug}:${item.scoping?.fingerprint}`;
  if (briefMatchContext !== context) {
    $("brief-reuse-cards").replaceChildren();
    briefMatchContext = context;
    briefMatchMessage = "";
  }
  const canSelectReuse = item.scoping?.canSelectReuse ?? Boolean(canRespond && !dispatched);
  const reuseBlocked = dispatched && !item.scoping?.blockedReuseRecovery;
  $("brief-reuse-compare").disabled = busy || !canSelectReuse || reuseBlocked || !reuseDiscoveryEnabled;
  const activeSource = item.scoping?.reuseSelection ? item.scoping.reuseSelection.source : item.reuseSource;
  $("brief-reuse-clear").hidden = !activeSource;
  $("brief-reuse-clear").disabled = busy || !canSelectReuse || reuseBlocked;
  $("brief-reuse-status").textContent = reusePending
    ? "Source decision saved. The agent must assess it and revise this brief before you can confirm. "
      + "If delivery failed, review the saved changes below and use Save changes to retry."
    : briefMatchMessage || (item.scoping?.reuseSelection ? "Source decision assessed. Review the revised brief before fresh confirmation."
      : item.scoping?.blockedReuseRecovery ? "The previous source selection is blocked. Review the current source "
        + "or choose to build fresh; the agent must reassess the brief before a new confirmation."
      : activeSource ? `This brief starts from ${activeSource.scenarioId}. Review the fit, choose another source or build fresh.`
      : "Keep building fresh, or explicitly select a source. Your original request stays unchanged.");
  if (canRespond) {
    $("summary").textContent = confirmed ? responseText
      : changesSaved ? responseText
      : item.progress.summary;
    $("next-action").textContent = confirmed
      ? dispatched ? "The normal scenario workflow has been requested. Progress appears when the existing agent reports it."
        : "Select Confirm brief to continue the normal workflow in the existing scenario agent. No prompt writing is needed."
      : changesSaved ? responseText
      : "Review Your scenario brief in the document box above, then choose Modify brief or Confirm brief.";
  }
  const stages = (item.stages || []).filter((stage) => !stage.id.startsWith("hack-")).map((stage) => {
    if (stage.id !== "requirements" || stage.status !== "waiting_for_user" || (!confirmed && !changesSaved)) {
      return stage;
    }
    return { ...stage, status: confirmed ? "brief_confirmed" : "changes_requested",
      summary: confirmed
        ? responseText
        : "Requested changes saved. The existing scenario agent will revise the brief after the continuation is dispatched.",
      updatedAtUtc: response.recordedAtUtc };
  });
  renderMilestones(stages, "stage-history", "stage-count", item);
}
function hackEligible(item) {
  if (item.approval?.approved !== true) return false;
  const stages = (item.stages || []).filter((stage) => referenceStages.includes(stage.id));
  if (referenceStages.every((id) => stages.some((stage) => stage.id === id && stage.status === "completed"))) {
    return true;
  }
  return item.composition?.status === "packages_validated"
    && stages.every((stage) => ["completed", "available", "not_reported"].includes(stage.status));
}
function multiAgent(item) { return item?.workflow?.initialized === true; }
function workflowManaged(item) { return multiAgent(item) || Boolean(item?.workflow?.error); }
function hackVisible(item) {
  return Boolean(item && (hackEligible(item) || (multiAgent(item) && item.workflow.tasks?.some((task) =>
    task.id.startsWith("hack-") && ["running", "completed", "blocked", "failed", "stale", "waiting_for_user"]
      .includes(task.status)))));
}
function packageReady(item) {
  return item.composition?.status === "packages_validated" && (!workflowManaged(item) || (multiAgent(item)
    && item.workflow.tasks?.some((task) => task.id === "hack-validation" && task.status === "completed")));
}
function updateSelectionVisibility() {
  const item = scenarios.find((entry) => entry.projectSlug === selected);
  const eligible = Boolean(item && hackEligible(item));
  const visible = Boolean(item && ($("view-hack").hidden || hackVisible(item))
    && ($("view-build").hidden || !eligible || workflowManaged(item)));
  $("scenario").hidden = !visible || workflowManaged(item);
  const hasHackItems = scenarios.some(hackVisible);
  $("hack-empty").hidden = scenarioLoadState !== "ready" || hasHackItems;
  $("hack-select").hidden = scenarioLoadState !== "ready" || !hasHackItems || hackVisible(item);
  $("hack-detail").hidden = workflowManaged(item) ? !hackVisible(item) || !item.actions?.canExport : !eligible;
  $("legacy-hack-heading").hidden = workflowManaged(item);
  $("hack-guidance").hidden = workflowManaged(item);
  $("open-agent").hidden = !visible || workflowManaged(item);
  $("scenario-chat-link-status").hidden = !visible || workflowManaged(item);
  renderConversation();
  renderWorkflow(item);
}

function conversationScope() {
  const item = scenarios.find((entry) => entry.projectSlug === selected);
  const packageView = !$("view-test").hidden && $("test-kind").value === "scenario"
    && $("test-scenario").value === selected && workflowManaged(item);
  if (!item || (!$("view-hack").hidden && !hackVisible(item))
      || (!$("view-build").hidden && hackEligible(item) && !workflowManaged(item))
      || ($("view-build").hidden && $("view-hack").hidden && !packageView)) return null;
  const phase = $("view-hack").hidden || workflowManaged(item) ? "scenario" : "composition";
  return { slug: selected, phase, key: `${selected}:${phase}` };
}
const workflowTitles = { deployment: "Deploy Azure", suitability: "Scenario functional and suitable",
  publication: "Push to GitHub" };
const workflowTaskTitles = {
  requirements: "Scenario brief", architecture: "Architecture design", diagrams: "Create diagrams",
  bicep: "Azure infrastructure", application: "Application and sample data", "local-validation": "Creation review",
  deployment: "Azure deployment", "live-validation": "Test the deployed scenario", "hack-content": "Hack challenges",
  "hack-starter": "Learner starter", "hack-coach": "Coach materials", "hack-validation": "Validate hack package",
  publication: "GitHub publication",
};
const workflowTaskStatuses = {
  pending: "Pending", running: "Running", completed: "Completed", blocked: "Blocked", failed: "Failed",
  stale: "Needs update", waiting_for_user: "Waiting for your input", verification_pending: "Verification needed",
};
const workflowTaskDescriptions = {
  requirements: "Defines the business goal, people involved, and what the scenario covers.",
  architecture: "Selects the services and components needed for your scenario.",
  diagrams: "Creates pictures showing the planned services and how the solution works.",
  bicep: "Prepares the Azure resources needed for the solution.",
  application: "Builds the application and adapts it to the supplied sample data.",
  "local-validation": "Reviews schema, architecture, policy and deployment wiring; runtime checks follow deployment.",
  deployment: "Deploys the reviewed solution to Azure after your approval.",
  "live-validation": "Tests the deployed solution and its expected behavior.",
  "hack-content": "Creates challenges based on the approved working scenario.",
  "hack-starter": "Prepares the starting materials for participants.",
  "hack-coach": "Prepares the materials and guidance for coaches.",
  "hack-validation": "Checks the hack materials before publication.",
  publication: "Publishes the reviewed package to the approved GitHub destination.",
};
async function loadScenarioOverview(slug, target) {
  if (target.dataset.loading === "true" || target.dataset.loaded === "true") return;
  target.dataset.loading = "true";
  target.textContent = "Loading the scenario overview...";
  try {
    const url = `/api/file?project=${encodeURIComponent(slug)}&path=${encodeURIComponent("01-requirements.md")}`;
    const response = await fetch(url);
    if (!response.ok) throw new Error(`The scenario overview could not be loaded (HTTP ${response.status}).`);
    const text = (await response.text()).replace(/\r\n?/g, "\n");
    const overview = /^##[ \t]+Project Overview[ \t]*\n([\s\S]*?)(?=^##[ \t]+|(?![\s\S]))/im.exec(text);
    if (!overview || !overview[1].trim()) {
      target.textContent = "The reported brief does not contain a project overview yet.";
    } else {
      renderMarkdown(target, overview[1].trim());
    }
    target.dataset.loaded = "true";
  } catch (value) {
    target.textContent = `${value.message} Close and reopen this section to retry.`;
  } finally {
    target.dataset.loading = "false";
  }
}
async function loadArchitectureServices(slug, target) {
  if (target.dataset.loading === "true" || target.dataset.loaded === "true") return;
  target.dataset.loading = "true";
  target.textContent = "Loading the proposed services...";
  try {
    const url = `/api/file?project=${encodeURIComponent(slug)}&path=${encodeURIComponent("02-architecture-assessment.md")}`;
    const response = await fetch(url);
    if (!response.ok) throw new Error(`The proposed services could not be loaded (HTTP ${response.status}).`);
    const text = (await response.text()).replace(/\r\n?/g, "\n");
    const section = /^##[ \t]+Resource SKU Recommendations[ \t]*\n([\s\S]*?)(?=^##[ \t]+|(?![\s\S]))/im.exec(text);
    const lines = section?.[1].split("\n") || [];
    const header = lines.findIndex((line, index) => /^\s*\|\s*(?:azure\s+)?service\s*\|/i.test(line)
      && /^\s*\|\s*:?-{3,}/.test(lines[index + 1] || ""));
    const services = [];
    if (header >= 0) {
      for (const line of lines.slice(header + 2)) {
        const cell = /^\s*\|\s*((?:\\.|[^|])*)\|/.exec(line);
        if (!cell) break;
        const name = cell[1].replace(/\\\|/g, "|").replace(/[`*]/g, "").trim();
        if (name) services.push(name);
      }
    }
    if (!services.length) {
      target.textContent = "The reported design does not list proposed services in the expected section yet.";
    } else {
      const list = document.createElement("ul");
      for (const service of services) {
        const entry = document.createElement("li");
        entry.textContent = service;
        list.append(entry);
      }
      target.replaceChildren(list);
    }
    target.dataset.loaded = "true";
  } catch (value) {
    target.textContent = `${value.message} Close and reopen this section to retry.`;
  } finally {
    target.dataset.loading = "false";
  }
}
function workflowText(value) {
  return typeof value === "string" ? value : JSON.stringify(value ?? null, null, 2);
}
function workflowParagraph(text, className = "") {
  const p = document.createElement("p");
  p.textContent = text;
  p.className = className;
  return p;
}
const workflowReviewLabels = {
  account: "Azure account", tenantId: "Directory (tenant)", subscriptionName: "Subscription",
  subscriptionId: "Subscription ID", resourceGroup: "Resource group", region: "Azure region",
  resources: "Resources to deploy", cost: "Estimated cost", operations: "Access and changes included",
  retry: "Deployment retry", failure: "What went wrong", repair: "What was fixed",
  limitations: "Important considerations", owner: "GitHub owner", repository: "Repository", branch: "Branch",
  visibility: "Visibility", destination: "New or existing repository", scope: "Publication scope",
  replacements: "Files replaced or deleted", checks: "Validation results", applicationUrl: "Application address",
};
function workflowReviewValue(value) {
  const element = document.createElement(Array.isArray(value) ? "ul" : value && typeof value === "object" ? "dl" : "span");
  if (Array.isArray(value)) {
    if (!value.length) {
      const li = document.createElement("li");
      li.textContent = "None reported.";
      element.append(li);
    }
    for (const entry of value) {
      const li = document.createElement("li");
      li.append(workflowReviewValue(entry));
      element.append(li);
    }
  } else if (value && typeof value === "object") {
    for (const [key, entry] of Object.entries(value)) {
      const label = document.createElement("dt");
      label.textContent = workflowReviewLabels[key] || key.replace(/([a-z])([A-Z])/g, "$1 $2").replaceAll("_", " ");
      const description = document.createElement("dd");
      description.append(workflowReviewValue(entry));
      element.append(label, description);
    }
  } else {
    element.textContent = value === null || value === undefined || value === ""
      ? "Not supplied in this review." : typeof value === "boolean" ? value ? "Yes" : "No" : String(value);
  }
  return element;
}
function workflowReviewSummary(review) {
  const section = document.createElement("section");
  section.className = "workflow-review-summary";
  const title = document.createElement("h4");
  title.textContent = { deployment: "What will be deployed", suitability: "Working scenario review",
    publication: "What will be published" }[review.kind];
  const fields = review.kind === "deployment"
    ? ["resourceGroup", "subscriptionName", "subscriptionId", "region", "resources", "cost", "account", "tenantId"]
    : review.kind === "publication" ? ["owner", "repository", "branch", "visibility", "destination", "scope", "replacements"]
      : [];
  const details = review.details || {};
  const ordered = {};
  for (const key of fields) {
    if (key === "subscriptionName" && !(key in details)) continue;
    ordered[key] = details[key];
  }
  for (const [key, value] of Object.entries(details)) if (!(key in ordered)) ordered[key] = value;
  section.append(title, workflowReviewValue(ordered));
  return section;
}
function workflowKey(slug, review) { return `${slug}:${review.kind}:${review.fingerprint}`; }
function workflowRequest(slug, review) {
  const key = workflowKey(slug, review);
  if (!workflowRequests.has(key)) {
    const saved = [...(conversations.get(`${slug}:scenario`)?.messages || [])].reverse().find((message) =>
      message.role === "user" && message.workflowReviewKind === review.kind
      && message.workflowReviewFingerprint === review.fingerprint);
    if (saved) workflowRequests.set(key, { requestId: saved.id, status: saved.status, error: saved.error });
  }
  return workflowRequests.get(key);
}
function updateWorkflowControls() {
  const scope = conversationScope();
  const item = scenarios.find((entry) => entry.projectSlug === selected);
  for (const control of workflowControls.values()) {
    const { slug, review, checkbox, button, status, version, signature } = control;
    const current = item?.workflow?.reviews?.find((value) => value.kind === review.kind);
    const request = workflowRequest(slug, review);
    const changed = selected !== slug || version !== selectionVersion
      || JSON.stringify(current) !== signature || Boolean(item?.workflow?.error);
    const unavailable = busy || Boolean(conversationSending) || Boolean(workflowSending) || changed
      || !scope || scope.slug !== slug || scope.phase !== "scenario"
      || review.status !== "waiting_for_user";
    checkbox.disabled = unavailable || Boolean(request && request.status !== "failed");
    button.disabled = checkbox.disabled || !checkbox.checked;
    const deploymentFailed = review.kind === "deployment"
      && ["failed", "blocked"].includes(item?.workflow?.tasks?.find((task) => task.id === "deployment")?.status);
    if (review.status === "approved") {
      checkbox.checked = true;
      button.textContent = deploymentFailed ? "Deployment needs repair"
        : { deployment: "Deployment approved", suitability: "Scenario approved",
          publication: "Publication approved" }[review.kind];
    } else if (review.status === "stale") {
      button.textContent = "Updated review needed";
    } else if (request && request.status !== "failed") {
      button.textContent = request.status === "dispatched" ? "Approval sent"
        : request.status === "dispatching" ? "Sending approval..." : "Approval delivery unconfirmed";
    } else {
      const title = review.kind === "deployment" && review.details?.retry
        ? "Retry Azure deployment" : workflowTitles[review.kind];
      button.textContent = `${request?.status === "failed" ? "Retry approval: " : "Approve: "}${title}`;
    }
    status.textContent = review.status === "approved"
      ? deploymentFailed
        ? "The agent must repair the deployment. Unchanged approved scope needs no new approval; changed scope does."
        : "Your approval has been recorded. Follow the stage progress above."
      : review.status === "stale"
      ? "This review is stale. The agent must report the updated scope before approval."
      : request?.status === "failed"
      ? `Not delivered: ${request.error || "Editor delivery failed."} You may explicitly retry the same request.`
      : request?.status === "dispatched"
      ? "Delivered to the existing scenario chat. Agent execution and approval recording are not confirmed."
      : request ? `Delivery ${request.status === "rejected" ? "rejected" : "unconfirmed"}. `
        + `${request.error || "Check the existing VS Code chat."} No automatic retry will occur.`
      : "Review the details above, then select the confirmation box and approve. "
        + "The portal sends your decision to the agent working on this scenario.";
  }
}
// One evidence view: a missing mandatory check overrides any "completed" report above it.
function renderReadiness(readiness, visible) {
  const host = $("workflow-readiness");
  host.hidden = !visible || !readiness;
  if (host.hidden) return;
  const labels = workflowTaskTitles;
  const lines = [["deployment", "Ready to deploy"], ["completion", "Reference complete"]].map(([key, title]) => {
    const gate = readiness[key] || { ready: false, missing: [] };
    const line = document.createElement("p");
    line.dataset.ready = String(gate.ready);
    line.textContent = gate.ready ? `${title}: Yes`
      : `${title}: No - missing or failed: ${gate.missing.map((name) => labels[name] || name).join(", ")}`;
    return line;
  });
  const blockers = document.createElement("ul");
  for (const blocker of readiness.blockers || []) {
    const item = document.createElement("li");
    item.textContent = `${labels[blocker.check] || blocker.check} - owner: ${blocker.owner}. `
      + `Action: ${blocker.userAction} Evidence: ${blocker.evidence}`;
    blockers.append(item);
  }
  blockers.hidden = !(readiness.blockers || []).length;
  host.replaceChildren(...lines, blockers);
}
function renderWorkflow(item) {
  const panel = $("agent-workflow");
  const view = !$("view-build").hidden ? "build" : !$("view-hack").hidden ? "hack"
    : !$("view-test").hidden && $("test-kind").value === "scenario"
      && $("test-scenario").value === item?.projectSlug ? "test" : "";
  const visible = workflowManaged(item) && Boolean(view) && (view !== "hack" || hackVisible(item));
  panel.hidden = !visible;
  if (!visible) {
    for (const id of ["recover-scenario", "delete-scenario", "recovery-help", "recovery-status"]) {
      $("scenario-management").append($(id));
    }
    return;
  }
  $(`workflow-${view}-slot`).append(panel);
  $("agent-workflow-title").textContent = { build: "Scenario progress", hack: "Hack creation progress",
    test: "Publication progress" }[view];
  $("workflow-description").textContent = "Follow the current status and next step below. "
    + "Approval requests stay inside their related stage; completed work requires a verified result.";
  const workflow = item.workflow;
  const experience = workflowExperience(item, view);
  renderReadiness(workflow.readiness, view === "build");
  const tasks = experience.stages;
  $("workflow-current-stage").disabled = !tasks.some(task => task.id === experience.current?.id);
  $("workflow-current-stage").dataset.stageId = experience.current?.id || "";
  $("workflow-current").textContent = experience.current
    ? `Current focus: ${workflowTaskTitles[experience.current.id] || experience.current.id}` : "Current phase";
  $("workflow-status").textContent = experience.status;
  $("workflow-latest").textContent = `${experience.updateLabel}${experience.updatedAtUtc
    ? ` (${new Date(experience.updatedAtUtc).toLocaleString()})` : ""}: ${experience.summary}`;
  $("workflow-chat-update").hidden = !experience.chatUpdate;
  $("workflow-chat-update").textContent = experience.chatUpdate
    ? `${experience.chatUpdateLabel} (${new Date(experience.chatUpdate.observedAtUtc).toLocaleString()}): `
      + experience.chatUpdate.summary : "";
  $("workflow-next").textContent = `Next step: ${experience.nextAction}`;
  $("workflow-next").dataset.action = experience.needsUserAction ? "required" : "informational";
  $("workflow-issues").hidden = !experience.issues.length;
  $("workflow-issues").replaceChildren(...experience.issues.map((text) => {
    const li = document.createElement("li");
    li.textContent = text;
    return li;
  }));
  $("workflow-continuation").hidden = !recoveryAvailable(item);
  for (const id of ["recover-scenario", "recovery-help", "recovery-status"]) {
    $("workflow-continuation").append($(id));
  }
  $("workflow-management").append($("delete-scenario"));
  const kinds = view === "build" ? ["deployment", "suitability"] : view === "test" ? ["publication"] : [];
  $("workflow-error").hidden = !workflow.error;
  $("workflow-error").textContent = workflow.error || "";
  $("workflow-updated").textContent = "The portal refreshes automatically. Activity is observational; it does not confirm success.";
  const observedPanel = $("workflow-observed-activity");
  const observed = experience.observed.slice(0, 5);
  const observedList = $("workflow-observed-list");
  observedPanel.hidden = !observed.length && !item.chatActivity?.error;
  observedList.replaceChildren();
  if (observed.length) {
    const list = document.createElement("ul");
    for (const entry of observed) {
      const li = document.createElement("li");
      li.textContent = `${new Date(entry.observedAtUtc).toLocaleTimeString()} — ${entry.summary}`;
      list.append(li);
    }
    observedList.append(workflowParagraph(
      "Observed actions from the scenario conversation; not stage completion.", "muted"), list);
  } else if (item.chatActivity?.error) {
    observedList.append(workflowParagraph("Scenario activity could not be read. Stage reports remain available."));
  }
  const taskSignature = JSON.stringify([view, item.projectSlug, workflow.tasks, workflow.reviews,
    workflow.limitations, item.reportedProgress, item.progress, item.chatActivity]);
  const tasksChanged = taskSignature !== workflowTaskSignature;
  if (tasksChanged) {
    $("workflow-tasks").replaceChildren(...tasks.map((task) => {
      const progress = item.reportedProgress || item.progress;
      const completionReport = pendingCompletionReport(progress, task);
      const li = document.createElement("li");
      li.dataset.taskId = task.id;
      li.dataset.status = completionReport ? "verification_pending"
        : Object.hasOwn(workflowTaskStatuses, task.status) ? task.status : "unknown";
      const heading = document.createElement("div");
      heading.className = "workflow-task-heading";
      const title = document.createElement("strong");
      title.textContent = workflowTaskTitles[task.id] || task.id;
      const status = document.createElement("span");
      status.className = "tag workflow-task-status";
      status.textContent = completionReport ? task.id === "deployment" ? "Deployed (reported)" : "Completion reported"
        : { running: "In progress", blocked: "Agent action needed", failed: "Failed",
          waiting_for_user: "Your input needed" }[li.dataset.status]
          || workflowTaskStatuses[li.dataset.status] || "Unknown";
      heading.append(title, status);
      const displayTime = completionReport?.updatedAtUtc || task.updatedAtUtc;
      if (Number.isFinite(Date.parse(displayTime))) {
        const timestamp = document.createElement("small");
        timestamp.className = "muted workflow-task-time";
        const events = (item.reportedProgress || item.progress)?.events;
        const ordered = (Array.isArray(events) ? events : []).filter((entry) =>
          entry?.stage === task.id && Number.isFinite(Date.parse(entry.updatedAtUtc)))
          .sort((left, right) => Date.parse(left.updatedAtUtc) - Date.parse(right.updatedAtUtc));
        const firstCompletion = ordered.find((entry) => entry.status === "completed");
        const updatedWork = firstCompletion && ordered.some((entry) => entry.status === "running"
          && Date.parse(entry.updatedAtUtc) > Date.parse(firstCompletion.updatedAtUtc)
          && Date.parse(entry.updatedAtUtc) <= Date.parse(task.updatedAtUtc));
        const label = completionReport ? "Completion reported"
          : task.status === "completed" ? updatedWork ? "Updated work completed" : "Completed"
            : task.restartReported ? "Restart reported" : task.status === "stale" ? "Earlier result" : "Last reported milestone";
        timestamp.textContent = `${label}: ${new Date(displayTime).toLocaleString()}.`;
        heading.append(timestamp);
      }
      li.append(heading);
      const reports = (Array.isArray(progress?.events) ? progress.events : [])
        .filter((entry) => entry?.stage === task.id && typeof entry.summary === "string"
          && entry.summary.trim() && Number.isFinite(Date.parse(entry.updatedAtUtc))
          && !(entry.summary === task.summary && entry.updatedAtUtc === task.updatedAtUtc))
        .slice(-5).reverse();
      const hasSummary = task.summary && task.summary !== "Contract prepared; native task invocation is not yet proven.";
      if (hasSummary && !["completed", "pending"].includes(task.status)) li.append(workflowParagraph(
        task.status === "stale" ? `Earlier result (needs revalidation): ${task.summary}` : task.summary));
      if (completionReport) {
        li.append(workflowParagraph(`Agent reported completion (${new Date(completionReport.updatedAtUtc).toLocaleString()}): `
          + `${completionReport.summary} Current workflow completion still needs verification.`));
        if (task.gateError) li.append(workflowParagraph(`Workflow verification: ${task.gateError}`));
        li.append(workflowParagraph("The agent must reconcile this report with the current workflow and approval scope. "
          + (task.id === "deployment" ? "Do not repeat a completed deployment just to update portal status." : "")));
      }
      const staleReview = (workflow.reviews || []).find((review) => review.status === "stale" && {
        deployment: "deployment", suitability: "live-validation", publication: "publication",
      }[review.kind] === task.id);
      if (staleReview) li.append(workflowParagraph(
        "The review for this stage needs updating before another attempt. The agent must prepare a fresh review."));
      const history = document.createElement("section");
      history.className = "workflow-activity";
      if (reports.length) {
        const heading = document.createElement("strong");
        heading.textContent = "Earlier stage reports";
        const list = document.createElement("ul");
        for (const report of reports) {
          const entry = document.createElement("li");
          entry.textContent = `${new Date(report.updatedAtUtc).toLocaleTimeString()} — ${report.summary}`;
          list.append(entry);
        }
        history.append(heading, list);
      }
      if (task.status === "completed") {
        const next = tasks.filter((entry) => entry.dependsOn?.includes(task.id));
        if (next.length) {
          li.append(workflowParagraph(`Next stages: ${next.map((entry) =>
            `${workflowTaskTitles[entry.id] || entry.id} (${workflowTaskStatuses[entry.status] || "Unknown"})`
          ).join("; ")}.`));
        }
      }
      const details = document.createElement("details");
      details.className = "workflow-task-details";
      let briefContent = null;
      let architectureContent = null;
      const detailTitle = document.createElement("summary");
      detailTitle.textContent = "Stage details";
      details.append(detailTitle, workflowParagraph(workflowTaskDescriptions[task.id]
        || "Follow the reported status and any action needed for this stage."));
      const needsAttention = ["blocked", "failed", "waiting_for_user"].includes(task.status);
      const hasBrief = task.id === "requirements" && task.status === "completed"
        && task.artifacts?.includes("01-requirements.md");
      const hasArchitecture = task.id === "architecture" && task.status === "completed"
        && task.artifacts?.includes("02-architecture-assessment.md");
      if (!hasBrief && !hasArchitecture) {
        if (hasSummary && ["completed", "pending"].includes(task.status)) {
          details.append(workflowParagraph(task.summary));
        } else if (!hasSummary && !reports.length) {
          details.append(workflowParagraph("No further update has been reported yet."));
        }
      }
      if (reports.length) details.append(history);
      if (task.status === "stale") details.append(workflowParagraph("Earlier results need to be updated."));
      if (task.nextAction) (needsAttention ? li : details).append(workflowParagraph(`Next action: ${task.nextAction}`));
      if (hasBrief) {
        const brief = document.createElement("section");
        brief.className = "brief-document workflow-brief";
        const label = document.createElement("span");
        label.className = "brief-document-label";
        label.textContent = "Your scenario";
        const briefTitle = document.createElement("strong");
        briefTitle.className = "brief-document-title";
        briefTitle.textContent = "Scenario brief";
        const note = workflowParagraph("The business goal, people, and scope for your scenario.", "muted");
        briefContent = document.createElement("div");
        briefContent.className = "markdown";
        brief.append(label, briefTitle, note, briefContent);
        details.append(brief);
      }
      if (hasArchitecture) {
        const heading = document.createElement("strong");
        heading.textContent = "Proposed services and components";
        architectureContent = document.createElement("div");
        details.append(heading, architectureContent);
      }
      if (task.id === "diagrams" && task.status === "completed") {
        const diagrams = [
          ["03-architect-diagram.png", "Solution architecture"],
          ["04-runtime-diagram.png", "How the solution works"],
        ];
        for (const [path, label] of diagrams) {
          if (!task.artifacts?.includes(path)) continue;
          const figure = document.createElement("figure");
          const caption = document.createElement("figcaption");
          caption.textContent = label;
          const image = document.createElement("img");
          image.alt = label;
          image.loading = "lazy";
          image.src = `/api/file?project=${encodeURIComponent(item.projectSlug)}&path=${encodeURIComponent(path)}`;
          const notice = workflowParagraph("This diagram could not be displayed.");
          notice.hidden = true;
          notice.setAttribute("role", "status");
          image.addEventListener("error", () => { image.hidden = true; notice.hidden = false; });
          figure.append(caption, image, notice);
          details.append(figure);
        }
      }
      if (task.publication?.url) {
        const publication = workflowParagraph(`Published to ${task.publication.url}`);
        details.append(publication);
      }
      const detailKey = `${item.projectSlug}:${task.id}`;
      details.open = openWorkflowTasks.has(detailKey);
      if (details.open && briefContent) void loadScenarioOverview(item.projectSlug, briefContent);
      if (details.open && architectureContent) void loadArchitectureServices(item.projectSlug, architectureContent);
      details.addEventListener("toggle", () => {
        if (details.open) {
          openWorkflowTasks.add(detailKey);
          if (briefContent) void loadScenarioOverview(item.projectSlug, briefContent);
          if (architectureContent) void loadArchitectureServices(item.projectSlug, architectureContent);
        }
        else openWorkflowTasks.delete(detailKey);
      });
      li.append(details);
      return li;
    }));
    if (!tasks.length) $("workflow-tasks").append(workflowParagraph("No stage updates available."));
    workflowTaskSignature = taskSignature;
  }
  const signature = JSON.stringify([view, item.projectSlug, workflow.reviews, workflow.error]);
  if (signature !== workflowSignature || tasksChanged) {
    const previous = new Map(workflowControls);
    workflowControls.clear();
    $("workflow-reviews").replaceChildren(...(workflow.reviews || [])
      .filter((review) => kinds.includes(review.kind)).map((review) => {
      const kind = review.kind;
      const article = document.createElement("section");
      article.className = "workflow-review";
      article.dataset.status = review.status || "not_reported";
      article.dataset.reviewKind = kind;
      const title = document.createElement("h4");
      title.textContent = review.status === "stale" ? `${workflowTitles[kind]} / Previous review`
        : `${workflowTitles[kind]}${review.title ? ` / ${review.title}` : ""}`;
      article.append(title);
      article.append(workflowParagraph(review.status === "waiting_for_user" ? "Your approval is needed."
        : review.status === "approved" ? "Your approval has been recorded."
          : "This review needs to be updated before you can approve."));
      if (review.status === "stale") {
        const history = document.createElement("details");
        const summary = document.createElement("summary");
        summary.textContent = "Earlier scope (no longer current)";
        history.append(summary, workflowParagraph(workflowText(review.summary)), workflowReviewSummary(review));
        article.append(history);
      } else {
        article.append(workflowParagraph(workflowText(review.summary)), workflowReviewSummary(review));
      }
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.id = `workflow-confirm-${kind}`;
      const label = document.createElement("label");
      label.append(checkbox, "I reviewed the proposed changes and important considerations above.");
      const button = document.createElement("button");
      button.type = "button";
      button.id = `workflow-approve-${kind}`;
      const status = document.createElement("p");
      status.setAttribute("role", "status");
      const key = workflowKey(item.projectSlug, review);
      const reviewSignature = JSON.stringify(review);
      const prior = previous.get(key);
      checkbox.checked = Boolean(prior?.checkbox.checked && prior.signature === reviewSignature
        && prior.version === selectionVersion);
      workflowControls.set(key, { slug: item.projectSlug, review, checkbox, button, status,
        version: selectionVersion, signature: reviewSignature });
      checkbox.addEventListener("change", updateWorkflowControls);
      button.addEventListener("click", () => { void approveWorkflow(key); });
      article.append(label, button, status);
      return article;
    }));
    const reviewStages = { deployment: "deployment", suitability: "live-validation", publication: "publication" };
    for (const article of [...$("workflow-reviews").children]) {
      const stage = tasks.find((task) => task.id === reviewStages[article.dataset.reviewKind]);
      const stageCard = stage && Array.from($("workflow-tasks").children)
        .find((element) => element.dataset.taskId === stage.id);
      if (stageCard) stageCard.append(article);
    }
    $("workflow-review-section").hidden = $("workflow-reviews").children.length === 0;
    workflowSignature = signature;
  }
  updateWorkflowControls();
}
async function approveWorkflow(key) {
  updateWorkflowControls();
  const control = workflowControls.get(key);
  if (!control || control.button.disabled) return;
  const { slug, review } = control;
  const previous = workflowRequest(slug, review);
  if (previous && previous.status !== "failed") return;
  const request = previous || { requestId: crypto.randomUUID().replaceAll("-", "") };
  request.status = "dispatching";
  request.error = "";
  workflowRequests.set(key, request);
  workflowSending = key;
  conversationSending = `${slug}:scenario`;
  renderConversation();
  try {
    const result = await api("/api/workflow/decision", {
      projectSlug: slug, kind: review.kind, fingerprint: review.fingerprint,
      requestId: request.requestId, confirmed: true,
    });
    request.status = ["dispatched", "failed", "unknown"].includes(result.status) ? result.status : "unknown";
    request.error = result.error;
  } catch (value) {
    request.status = value.httpStatus === 400 ? "rejected" : "unknown";
    request.error = value.message;
  } finally {
    workflowSending = "";
    conversationSending = "";
    updateWorkflowControls();
    if (selected === slug) {
      try { await loadConversation(); } catch (value) { error(value, "conversation-error"); }
      renderConversation();
    }
  }
}
function newScenarioWithoutMilestones(item) {
  const stages = item.stages;
  return Array.isArray(stages)
    && referenceStages.every((id) => stages.some((stage) => stage.id === id))
    && stages.every((stage) => stage.status === "not_reported")
    && !stages.some((stage) => stage.id === item.progress?.stage);
}
function renderConversation() {
  const scope = conversationScope();
  $("workflow-open-chat").disabled = !scope || busy || Boolean(conversationSending);
  $("conversation").hidden = !scope;
  $("editor-permissions").hidden = !scope;
  if (!scope) {
    if ($("recovery-dialog").open) updateRecoveryConfirmation();
    return;
  }
  const current = conversations.get(scope.key);
  const draft = conversationDrafts.get(scope.key);
  if (conversationKey !== scope.key) {
    const item = scenarios.find((entry) => entry.projectSlug === scope.slug);
    $("editor-permissions").open = scope.phase === "scenario" && newScenarioWithoutMilestones(item);
    $("conversation-input").value = draft?.text || "";
    $("conversation-error").hidden = true;
    conversationKey = scope.key;
  }
  $("conversation-context").textContent = `${scope.slug} / ${scope.phase === "scenario" ? "Scenario" : "Hack composition"}`;
  const signature = JSON.stringify([scope.key, current?.messages]);
  if (signature !== conversationSignature) {
    const history = $("conversation-messages");
    const nearBottom = history.scrollHeight - history.scrollTop - history.clientHeight < 48;
    const firstRender = !conversationSignature || JSON.parse(conversationSignature)[0] !== scope.key;
    $("conversation-messages").replaceChildren(...(current?.messages || []).map((message) => {
      const li = document.createElement("li");
      li.dataset.role = message.role;
      const author = document.createElement("strong");
      author.textContent = message.role === "user" ? "You" : `Agent report / ${message.stage}`;
      const text = document.createElement("p");
      text.textContent = message.text;
      const status = document.createElement("small");
      const labels = { dispatched: "Sent to editor; agent response not yet confirmed",
        dispatching: "Delivery unconfirmed; check agent chat before sending again",
        unknown: "Delivery uncertain; check agent chat before sending again",
        failed: "Not sent; explicit retry is available", pending: "Not yet sent" };
      status.textContent = `${labels[message.status] || message.status.replaceAll("_", " ")}`
        + (message.updatedAtUtc ? ` / ${new Date(message.updatedAtUtc).toLocaleString()}` : "")
        + (message.error ? ` / ${message.error}` : "");
      li.append(author, text, status);
      return li;
    }));
    if (nearBottom || firstRender) history.scrollTop = history.scrollHeight;
    conversationSignature = signature;
  }
  $("conversation-status").textContent = conversationSending === scope.key
    ? "Sending to the existing agent conversation..."
    : current?.canSend ? "Replies go to this phase's existing conversation. Dispatch is not proof of agent execution."
      : "Open or start this phase's conversation using the existing workflow controls before sending a message.";
  $("conversation-input").disabled = conversationSending === scope.key;
  const deleting = isDeleteRequest($("conversation-input").value);
  $("conversation-send").disabled = busy || Boolean(conversationSending) || (!current?.canSend && !deleting)
    || !$("conversation-input").value.trim();
  $("conversation-open").disabled = busy || Boolean(conversationSending);
  $("permissions-open-chat").disabled = busy || Boolean(conversationSending);
  renderRecovery(scope, current);
  updateWorkflowControls();
  if ($("recovery-dialog").open) updateRecoveryConfirmation();
}
function recoveryState(scope, current) {
  const saved = [...(current?.messages || [])].reverse().find((entry) => entry.role === "user"
    && [recoveryText, recoveryConfirmedText(scope.slug), continuationText(scope.slug)].includes(entry.text));
  const request = recoveryRequests.get(scope.slug) || (saved && {
    requestId: saved.id, status: saved.status, createdAtUtc: saved.updatedAtUtc, text: saved.text, error: saved.error,
  });
  if (!request) return null;
  const progress = scenarios.find((entry) => entry.projectSlug === scope.slug)?.progress?.updatedAtUtc;
  if (progress && request.createdAtUtc && Date.parse(progress) > Date.parse(request.createdAtUtc)) {
    recoveryRequests.delete(scope.slug);
    return null;
  }
  return request;
}
function renderRecovery(scope, current) {
  if (scope.phase !== "scenario") return;
  const managed = workflowManaged(scenarios.find((entry) => entry.projectSlug === scope.slug));
  const label = managed ? "Continuation" : "Recovery";
  const request = recoveryState(scope, current);
  const waiting = request && request.status !== "failed";
  if (managed) $("recover-scenario").textContent = request?.status === "dispatched" ? "Continuation requested"
    : waiting ? "Check continuation delivery" : request?.status === "failed" ? "Retry continuation" : "Continue work";
  $("recover-scenario").disabled = !recoverySupported || !current?.canSend || busy
    || Boolean(conversationSending) || Boolean(waiting);
  $("recovery-status").textContent = !recoverySupported
    ? "Restart the portal and refresh to enable recovery."
    : !current?.canSend ? "Open the existing scenario chat before requesting recovery."
    : waiting ? `${request.error ? `${request.error} ` : ""}${label} was requested or delivery is uncertain. `
      + "Check the existing chat; dispatch is not proof of execution. A new agent report unlocks another request."
    : request?.status === "failed" ? `${label} was not dispatched: ${request.error || "check the existing chat"}. `
      + "You can retry explicitly."
    : `${label} uses the existing chat and does not reset milestones or grant new permissions.`;
}
function openRecoveryDialog(fromChat = false) {
  const scope = conversationScope();
  if (!scope || scope.phase !== "scenario" || $("recover-scenario").disabled || $("recover-scenario").hidden) return;
  recoveryTarget = scope.slug;
  recoveryChatText = fromChat ? $("conversation-input").value : "";
  const item = scenarios.find((entry) => entry.projectSlug === scope.slug);
  const progress = item.progress;
  recoveryProgress = { status: progress.status, stage: progress.stage, updatedAtUtc: progress.updatedAtUtc,
    reported: JSON.stringify(item.reportedProgress || null), activity: JSON.stringify(item.chatActivity || null),
    workflow: JSON.stringify(item.workflow || null) };
  recoveryInvalidated = false;
  const managed = workflowManaged(item);
  $("recovery-title").textContent = managed ? "Continue unfinished scenario work" : "Confirm scenario recovery";
  $("recovery-confirm").textContent = managed ? "Continue work in existing chat" : "Confirm recovery";
  $("recovery-name").textContent = recoveryTarget;
  $("recovery-confirmation").value = "";
  $("recovery-confirm-error").hidden = true;
  $("recovery-dialog").showModal();
  updateRecoveryConfirmation();
  $("recovery-confirmation").focus();
}
function updateRecoveryConfirmation() {
  const scope = conversationScope();
  const item = scenarios.find((entry) => entry.projectSlug === recoveryTarget);
  const changed = !scope || scope.phase !== "scenario" || scope.slug !== recoveryTarget
    || !item || !recoveryAvailable(item)
    || item.progress.status !== recoveryProgress.status || item.progress.stage !== recoveryProgress.stage
    || item.progress.updatedAtUtc !== recoveryProgress.updatedAtUtc
    || JSON.stringify(item.reportedProgress || null) !== recoveryProgress.reported
    || JSON.stringify(item.workflow || null) !== recoveryProgress.workflow
    || JSON.stringify(item.chatActivity || null) !== recoveryProgress.activity;
  const chatUnavailable = !scope || !conversations.get(scope.key)?.canSend;
  recoveryInvalidated ||= changed || chatUnavailable;
  const unavailable = $("recover-scenario").disabled || busy || Boolean(conversationSending);
  $("recovery-confirm").disabled = recoveryInvalidated || unavailable || $("recovery-confirmation").value !== recoveryTarget;
  $("recovery-confirm-error").hidden = !recoveryInvalidated && !unavailable;
  if (recoveryInvalidated) $("recovery-confirm-error").textContent = "The scenario, its status or chat availability changed. Close and review it again.";
  else if (unavailable) $("recovery-confirm-error").textContent = "Recovery is no longer available. Close and review it again.";
}
async function recoverScenario() {
  const scope = conversationScope();
  if (!$("recovery-dialog").open) return;
  updateRecoveryConfirmation();
  if ($("recovery-confirm").disabled || !scope || scope.slug !== recoveryTarget
      || $("recovery-confirmation").value !== recoveryTarget
      || scope.phase !== "scenario" || !recoverySupported || busy || conversationSending) return;
  const item = scenarios.find((entry) => entry.projectSlug === scope.slug);
  if (!item || !recoveryAvailable(item)) return;
  const current = conversations.get(scope.key);
  const previous = recoveryState(scope, current);
  if (!current?.canSend || (previous && previous.status !== "failed")) return;
  $("recovery-dialog").close();
  const text = workflowManaged(item) ? continuationText(scope.slug) : recoveryConfirmedText(scope.slug);
  const request = previous?.text === text ? previous : {
    requestId: crypto.randomUUID().replaceAll("-", ""), createdAtUtc: new Date().toISOString(),
    text,
  };
  request.status = "dispatching";
  recoveryRequests.set(scope.slug, request);
  conversationSending = scope.key;
  $("conversation-error").hidden = true;
  renderConversation();
  try {
    const result = await api("/api/conversation/send", {
      projectSlug: scope.slug, phase: "scenario", text: request.text, requestId: request.requestId,
    });
    request.status = result.status;
    request.createdAtUtc = result.createdAtUtc || request.createdAtUtc;
    request.error = result.error;
    if (!["dispatched", "failed", "unknown", "dispatching", "pending"].includes(request.status)) {
      request.status = "unknown";
      request.error = "The editor returned an unrecognized delivery status.";
    }
    if (request.status === "dispatched" && recoveryChatText
        && conversationScope()?.key === scope.key && $("conversation-input").value === recoveryChatText) {
      conversationDrafts.delete(scope.key);
      $("conversation-input").value = "";
    }
  } catch (value) {
    request.status = "unknown";
    request.error = value.message;
    if (conversationScope()?.key === scope.key) {
      $("conversation-error").textContent = `${value.message} Check the existing chat before retrying.`;
      $("conversation-error").hidden = false;
    }
  } finally {
    conversationSending = "";
    await loadConversation();
    renderConversation();
  }
}
async function loadConversation() {
  const scope = conversationScope();
  if (!scope) return;
  try {
    const value = await api(`/api/conversation?project=${encodeURIComponent(scope.slug)}&phase=${scope.phase}`);
    conversations.set(scope.key, value);
    if (conversationScope()?.key === scope.key) renderConversation();
  } catch (value) {
    conversations.delete(scope.key);
    if (conversationScope()?.key === scope.key) {
      renderConversation();
      $("conversation-error").textContent = `Conversation unavailable: ${value.message}`;
      $("conversation-error").hidden = false;
    }
  }
}
async function sendConversationMessage() {
  const scope = conversationScope();
  if (!scope || busy || conversationSending) return;
  const text = $("conversation-input").value.trim();
  if (!text) return;
  if (isDeleteRequest(text)) {
    openDeleteDialog();
    return;
  }
  if (isRecoveryRequest(text) && scope.phase === "scenario" && !$("recover-scenario").hidden) {
    if ($("recover-scenario").disabled) {
      $("conversation-error").textContent = $("recovery-status").textContent;
      $("conversation-error").hidden = false;
    } else openRecoveryDialog(true);
    return;
  }
  if (!conversations.get(scope.key)?.canSend) return;
  const previous = conversationDrafts.get(scope.key);
  const draft = previous?.text.trim() === text && previous.requestId ? previous
    : { ...previous, text, requestId: crypto.randomUUID().replaceAll("-", "") };
  conversationDrafts.set(scope.key, draft);
  conversationSending = scope.key;
  $("conversation-error").hidden = true;
  renderConversation();
  try {
    if (draft.deploymentReview) {
      const current = await api(`/api/review?project=${encodeURIComponent(scope.slug)}`);
      if (!current.available || current.canApprove === false || current.fingerprint !== draft.deploymentReview) {
        throw new Error("The deployment review or status changed. Clear this draft and review the current plan before approving.");
      }
      if (conversationScope()?.key !== scope.key) {
        throw new Error("Scenario selection changed. Review the approval before sending it.");
      }
    }
    if (draft.deploymentSummary) {
      const current = await api(`/api/deployment-summary?project=${encodeURIComponent(scope.slug)}`);
      if (!current.available || !current.canRespond || current.fingerprint !== draft.deploymentSummary) {
        throw new Error("The deployment summary or pending decision changed. Clear the draft and review it again.");
      }
      if (conversationScope()?.key !== scope.key) {
        throw new Error("Scenario selection changed. Review the approval before sending it.");
      }
    }
    const value = await api("/api/conversation/send", {
      projectSlug: scope.slug, phase: scope.phase, text, requestId: draft.requestId,
      ...(draft.deploymentReview ? { deploymentReviewFingerprint: draft.deploymentReview } : {}),
      ...(draft.deploymentSummary ? { deploymentSummaryFingerprint: draft.deploymentSummary } : {}),
    });
    if (value.status === "dispatched") {
      conversationDrafts.delete(scope.key);
      if (conversationScope()?.key === scope.key) {
        $("conversation-input").value = "";
        if (draft.deploymentReview) {
          $("deployment-approval-status").textContent = "Message sent to the editor; agent response is not yet confirmed.";
        }
        if (draft.deploymentSummary) {
          $("deployment-summary-status").textContent = "Message sent to the editor; agent response is not yet confirmed.";
        }
      }
    } else {
      throw new Error(value.error || "Delivery is unconfirmed. Check the existing agent chat; no automatic retry occurred.");
    }
  } catch (value) {
    if (conversationScope()?.key === scope.key) {
      $("conversation-error").textContent = value.message;
      $("conversation-error").hidden = false;
      if (draft.deploymentReview) {
        $("deployment-approval-status").textContent = "Approval not confirmed. Check the conversation and review before retrying.";
      }
      if (draft.deploymentSummary) {
        $("deployment-summary-status").textContent = "Response not confirmed. Check the conversation before retrying.";
      }
    }
  } finally {
    conversationSending = "";
    await loadConversation();
    renderConversation();
  }
}
function isDeleteRequest(text) {
  return /^(?:please\s+)?(?:delete|remove)\s+(?:(?:the\s+)?(?:selected|current)\s+|(?:this|the)\s+)?scenario(?:\s+please)?[.!]?$/i.test(text.trim());
}
function isRecoveryRequest(text) {
  return /^(?:please\s+)?(?:recover|restart|resume)\s+(?:(?:the\s+)?(?:selected|current)\s+|(?:this|the)\s+)?scenario(?:\s+please)?[.!]?$/i.test(text.trim());
}
function openDeleteDialog() {
  if (!selected || busy) return;
  if (!deleteSupported) {
    error(new Error("Restart the portal and refresh before deleting a scenario."));
    return;
  }
  deletionTarget = selected;
  $("delete-name").textContent = deletionTarget;
  $("delete-confirmation").value = "";
  $("delete-stopped").checked = false;
  $("delete-error").hidden = true;
  $("delete-confirm").disabled = true;
  $("delete-dialog").showModal();
  $("delete-confirmation").focus();
}
function updateDeleteConfirmation() {
  $("delete-confirm").disabled = busy || selected !== deletionTarget
    || $("delete-confirmation").value !== deletionTarget || !$("delete-stopped").checked;
}
async function deleteScenario() {
  if (busy || selected !== deletionTarget || $("delete-confirmation").value !== deletionTarget
      || !$("delete-stopped").checked) return;
  busy = true;
  updateDeleteConfirmation();
  $("delete-error").hidden = true;
  try {
    await api("/api/scenarios/delete", {
      projectSlug: deletionTarget, confirmation: $("delete-confirmation").value, workStopped: true,
    });
    scenarioGeneration++;
    conversations.delete(`${deletionTarget}:scenario`);
    conversations.delete(`${deletionTarget}:composition`);
    conversationDrafts.delete(`${deletionTarget}:scenario`);
    conversationDrafts.delete(`${deletionTarget}:composition`);
    scenarios = scenarios.filter((item) => item.projectSlug !== deletionTarget);
    $("delete-dialog").close();
    await select("");
    await refresh();
  } catch (value) {
    $("delete-error").textContent = value.message;
    $("delete-error").hidden = false;
  } finally {
    busy = false;
    updateDeleteConfirmation();
    renderConversation();
  }
}
const bannerStatuses = {
  handed_off: "Sent to agent", approved: "Approved", saved: "Saved", in_progress: "In progress", unknown: "Unknown",
};
let hackTypes = [];
function renderBanner() {
  const item = scenarios.find((entry) => entry.projectSlug === selected);
  const chosen = hackTypes.find((type) => type.id === $("hack-type").value);
  $("banner-type").textContent = item?.hackType?.name || (!item && chosen?.name) || "FBC - AI Apps (Azure)";
  $("banner-project").textContent = item ? item.title || item.projectSlug : "No project selected";
  const stage = item?.progress?.stage;
  const status = item?.progress?.status;
  const label = stage === "review" ? "Working scenario review" : workflowTaskTitles[stage] || stage;
  const statusLabel = bannerStatuses[status] || workflowTaskStatuses[status] || status;
  $("banner-stage").textContent = !item ? "Not started"
    : [label || (status === "saved" ? "Not started" : "Waiting for first report"), statusLabel]
      .filter(Boolean).join(" - ");
}
function drawBoard() {
  renderBanner();
  const hackItems = scenarios.filter(hackVisible);
  const referenceItems = scenarios.filter((item) => !hackEligible(item) || workflowManaged(item));
  const items = !$("view-hack").hidden ? hackItems
    : !$("view-build").hidden ? referenceItems : scenarios;
  const options = items.map((item) => [item.projectSlug,
    `${item.title} - ${!$("view-hack").hidden ? hackGroup(item)
      : group(item, !$("view-test").hidden ? "test" : "build")}`]);
  const signature = JSON.stringify(options);
  if (signature !== projectSignature) {
    $("active-project").replaceChildren(new Option("Choose a scenario", ""),
      ...options.map(([slug, title]) => new Option(title, slug)));
    projectSignature = signature;
  }
  $("active-project").value = items.some((item) => item.projectSlug === selected) ? selected : "";
  const testSelect = $("test-scenario");
  const packageItems = scenarios.filter(packageReady);
  const testOptions = JSON.stringify(packageItems.map((item) => [item.projectSlug, item.title]));
  if (testSelect.dataset.signature !== testOptions) {
    const previous = testSelect.value;
    testSelect.replaceChildren(new Option("Choose a scenario", ""),
      ...packageItems.map((item) => new Option(item.title, item.projectSlug)));
    testSelect.value = packageItems.some((item) => item.projectSlug === previous) ? previous : "";
    testSelect.dataset.signature = testOptions;
    if (previous && !testSelect.value) invalidateTestPreview();
  }
  drawScenarioBoard();
}
function flowPresentation(item) {
  const tasks = item.workflow?.tasks || [];
  const referenceOpen = tasks.some((task) => referenceStages.includes(task.id) && task.status !== "completed");
  let view = hackVisible(item) && !referenceOpen ? "hack" : "build";
  if (view === "hack" && packageReady(item) && (tasks.some((task) =>
    task.id === "publication" && task.status !== "pending") || item.workflow?.reviews?.some((review) =>
    review.kind === "publication" && ["waiting_for_user", "approved"].includes(review.status)))) view = "test";
  if (item.workflow?.error) view = "build";
  const experience = workflowManaged(item) ? workflowExperience(item, view) : null;
  let status = experience?.status || (view === "hack" ? hackGroup(item) : group(item));
  if (view === "build" && status === "Completed") status = "Pending";
  if (status === "Needs attention" && !workflowManaged(item) && item.progress.status === "waiting_for_user") {
    status = "Waiting for you";
  }
  const attention = ["Needs attention", "In progress - updates needed"].includes(status) ? "updates"
    : ["Your approval needed", "Waiting for scenario approval"].includes(status) ? "approval"
      : ["Your input needed", "Waiting for you"].includes(status) ? "input"
        : status === "Status unavailable" ? "unavailable" : "";
  return { view, status: { "In progress - updates needed": "In progress", "Needs attention": "Pending" }[status] || status,
    attention,
    stage: experience?.current?.id || item.progress.stage,
    summary: experience?.summary || item.progress.summary,
    updatedAtUtc: experience?.updatedAtUtc || item.progress.updatedAtUtc };
}
async function openFlowScenario(item, view) {
  if (view === "test") {
    $("test-kind").value = "scenario";
    $("test-scenario").value = item.projectSlug;
    invalidateTestPreview();
  }
  navigate(view);
  await select(item.projectSlug);
}
function drawScenarioBoard() {
  const entries = scenarios.map((item) => ({ item, ...flowPresentation(item) }));
  const signature = JSON.stringify([selected, entries.map(({ item, ...presentation }) =>
    [item.projectSlug, item.title, presentation, activityConcern(item)])]);
  if (boardSignatures.get("board") === signature) return;
  boardSignatures.set("board", signature);
  const names = ["Your approval needed", "Your input needed", "Waiting for you",
    "In progress", "Building", "Starting", "Pending", "Work pending",
    "Ready to start", "Ready for hack creation", "Building hack", "Completed hack creation", "Completed",
    "Scenario approved", "Ready to export", "Waiting for scenario approval", "Status unavailable"];
  $("flow-summary").textContent = `${scenarios.length} scenario${scenarios.length === 1 ? "" : "s"} across all workspaces.`;
  $("flow-empty").hidden = scenarioLoadState !== "ready" || scenarios.length > 0;
  $("board").replaceChildren(...names
    .filter((name) => entries.some((entry) => entry.status === name)).map((name) => {
    const section = document.createElement("section");
    section.className = "column";
    const grouped = entries.filter((entry) => entry.status === name);
    const title = document.createElement("h3");
    title.textContent = `${name} (${grouped.length})`;
    section.append(title);
    for (const { item, view, attention, stage: currentStage, summary, updatedAtUtc } of grouped) {
      const button = document.createElement("button");
      button.className = "card";
      button.type = "button";
      button.setAttribute("aria-pressed", String(selected === item.projectSlug));
      const heading = document.createElement("strong");
      heading.textContent = item.title || item.projectSlug;
      const stage = document.createElement("small");
      stage.textContent = `${{ build: "Build & validate", hack: "Create hack", test: "GitHub publication" }[view]}`
        + `${currentStage ? ` / ${workflowTaskTitles[currentStage] || currentStage.replaceAll("-", " ")}` : ""}: ${name}`;
      button.append(heading, stage);
      if (attention) {
        button.dataset.attention = attention;
        const badge = document.createElement("small");
        badge.className = "card-attention";
        badge.textContent = { updates: "Updates needed", approval: "Approval needed", input: "Input needed",
          unavailable: "Status unavailable" }[attention];
        button.append(badge);
      }
      if (summary) {
        const latest = document.createElement("small");
        latest.className = "card-summary";
        latest.textContent = summary;
        button.append(latest);
      }
      if (Number.isFinite(Date.parse(updatedAtUtc))) {
        const timestamp = document.createElement("small");
        timestamp.textContent = `Last report: ${new Date(updatedAtUtc).toLocaleString()}`;
        button.append(timestamp);
      }
      if (!workflowManaged(item) && activityConcern(item)) {
        const notice = document.createElement("small");
        notice.textContent = "Activity unverified; check the existing chat.";
        button.append(notice);
      }
      button.addEventListener("click", () => openFlowScenario(item, view).catch(error));
      section.append(button);
    }
    return section;
  }));
}
function setScenarioLoadState(state) {
  scenarioLoadState = state;
  $("scenarios-loading").hidden = state !== "loading";
  $("scenarios-unavailable").hidden = state !== "failed";
  $("active-project").disabled = state !== "ready";
  $("board").hidden = state !== "ready";
  $("flow-summary").hidden = state !== "ready";
  $("flow-empty").hidden = state !== "ready" || scenarios.length > 0;
  if (state !== "ready") {
    $("hack-empty").hidden = true;
    $("hack-select").hidden = true;
  }
}
async function refresh() {
  if (polling) return;
  polling = true;
  const generation = scenarioGeneration;
  const initialLoad = scenarioLoadState !== "ready";
  if (initialLoad) setScenarioLoadState("loading");
  try {
    const updated = await api("/api/scenarios");
    if (generation !== scenarioGeneration) return;
    scenarios = updated.map(displayScenario);
    drawBoard();
    if (initialLoad) {
      setScenarioLoadState("ready");
      if (scenarioLoadError && $("error").textContent === scenarioLoadError) $("error").hidden = true;
      scenarioLoadError = "";
    }
    if (selected) await detail();
    else updateSelectionVisibility();
  } catch (value) {
    if (scenarioLoadState !== "ready") {
      scenarioLoadError = value.message;
      setScenarioLoadState("failed");
    }
    throw value;
  } finally { polling = false; }
}
async function select(slug) {
  selectionVersion++;
  selected = slug;
  workflowSignature = "";
  workflowTaskSignature = "";
  for (const control of workflowControls.values()) control.checkbox.checked = false;
  workflowControls.clear();
  $("agent-workflow").hidden = true;
  milestoneSignatures.clear();
  writeActiveStorage(activeScenarioKey, slug);
  fileSignature = "";
  diagramSignature = "";
  $("diagram-panel").hidden = true;
  $("diagram-panel").open = false;
  $("diagram-files").textContent = "Checking generated diagram files...";
  reviewContext = null;
  reviewSignature = "";
  readinessEvidenceSignature = "";
  preparationOutcomesSignature = "";
  scopingContentSignature = "";
  deploymentSummaryContext = null;
  deploymentSummarySignature = "";
  $("deployment-summary").hidden = true;
  $("deployment-summary-status").textContent = "";
  suitabilityContext = null;
  $("suitability-review").hidden = true;
  $("suitability-unavailable").hidden = true;
  $("suitability-confirm").checked = false;
  $("suitability-status").textContent = "";
  $("deployment-review").hidden = true;
  $("deployment-approval-status").textContent = "";
  $("scenario-handoff-status").textContent = "";
  $("hack-handoff-status").textContent = "";
  $("preview").hidden = true;
  $("files").replaceChildren();
  $("package-folder-status").textContent = "";
  drawBoard();
  await detail();
}
function prepareScenarioDraft(scope, text) {
  const error = $("conversation-error");
  if (!conversations.get(scope.key)?.canSend) {
    error.textContent = "Open the existing VS Code scenario chat before sending from the portal conversation.";
    error.hidden = false;
    return;
  }
  if ($("conversation-input").value.trim()) {
    error.textContent = "Send or clear your existing portal conversation draft before choosing another response.";
    error.hidden = false;
    return;
  }
  conversationDrafts.set(scope.key, { text });
  $("conversation-input").value = text;
  error.hidden = true;
  renderConversation();
  $("conversation-input").focus();
  $("conversation-input").scrollIntoView({ block: "nearest" });
}
function prepareReviewReply(kind, stageId, status) {
  const scope = conversationScope();
  const item = scenarios.find((entry) => entry.projectSlug === selected);
  if (!scope || scope.phase !== "scenario" || item?.progress.status !== "waiting_for_user"
      || item.progress.stage !== stageId) return;
  const messages = {
    details: item.progress.decision === "readiness-authorization"
      ? "Please reconcile my prior responses for this scenario and reuse matching read-only authorization. "
        + "If authority is still missing, describe the exact target and remaining checks in a portal status report. "
        + "Do not perform operations outside my existing authorization."
      : "Please describe the pending decision and its options in a portal status report. If this is an "
      + "architecture/deployment decision, save the full proposed scope in deployment-review.md and report "
      + "architecture as waiting for my review. Do not deploy or make cloud changes while I review it.",
    revise: "Please revise the proposal described in your pending request; do not deploy or make cloud changes. "
      + "My requested changes: ",
    stop: "Please stop work on this scenario. Do not deploy, make further cloud changes, start hack composition "
      + "or publish. Confirm when you have stopped.",
  };
  const text = messages[kind];
  if (!text) return;
  if (kind !== "revise" && milestoneActionsSupported && item.pendingFingerprint) {
    void sendMilestoneDecision(kind, stageId, status);
    return;
  }
  prepareScenarioDraft(scope, text);
}
function renderDiagrams(files, item) {
  const stage = item.stages?.find((entry) => entry.id === "diagrams");
  if (stage?.status !== "completed") return;
  const diagrams = [
    ["03-architect-diagram.png", "Architecture diagram"],
    ["04-runtime-diagram.png", "Runtime diagram"],
  ];
  const listed = diagrams.map(([path]) => files.find((file) => file.audience === "reference" && file.path === path));
  const signature = JSON.stringify([item.projectSlug, stage.updatedAtUtc, listed]);
  if (signature === diagramSignature) return;
  diagramSignature = signature;
  $("diagram-files").replaceChildren(...diagrams.map(([path, label], index) => {
    const figure = document.createElement("figure");
    const caption = document.createElement("figcaption");
    caption.textContent = label;
    figure.append(caption);
    const file = listed[index];
    if (!file || file.size > 5 * 1024 * 1024) {
      const notice = document.createElement("p");
      notice.textContent = !file ? `${path} is not available in the scenario's reference files.`
        : `${path} exceeds the 5 MiB preview limit. Open it in the scenario workspace in VS Code.`;
      figure.append(notice);
      return figure;
    }
    const url = `/api/file?project=${encodeURIComponent(item.projectSlug)}&path=${encodeURIComponent(path)}`;
    const link = document.createElement("a");
    link.href = url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.setAttribute("aria-label", `Open ${label.toLowerCase()} at full size`);
    const image = document.createElement("img");
    image.alt = label;
    image.loading = "lazy";
    image.src = url;
    const notice = document.createElement("p");
    notice.hidden = true;
    notice.setAttribute("role", "status");
    notice.textContent = `Unable to load ${path}. Check the scenario file in VS Code.`;
    image.addEventListener("error", () => { image.hidden = true; notice.hidden = false; });
    link.append(image);
    figure.append(link, notice);
    return figure;
  }));
}
function renderMilestones(stages, listId, countId, item = null) {
  const statuses = { completed: "Completed", running: "Running", pending: "Work pending",
    waiting_for_user: "Waiting for your input",
    blocked: "Blocked", failed: "Failed", handed_off: "Work pending; handoff does not prove completion",
    available: "Artifacts available",
    unconfirmed: "Status unconfirmed",
    brief_confirmed: "Brief confirmed", changes_requested: "Changes saved - revision pending",
    not_reported: "Pending" };
  const reviewStage = stages.some((stage) => stage.id === "deployment") ? "deployment" : item?.progress.stage;
  const deploymentReview = $("deployment-review");
  const deploymentSummary = $("deployment-summary");
  const readinessApproval = $("readiness-approval-action");
  const deploymentApproval = $("deployment-approval-action");
  const summaryAction = $("deployment-summary-action");
  $(countId).textContent = stages.length
    ? `${stages.filter((stage) =>
      stage.status === "completed" && !stage.prerequisiteConflicts?.length).length} of ${stages.length} milestones completed`
    : "No stage history available";
  if (stages.length && !milestonePrerequisitesSupported) {
    $(countId).textContent += " — milestone consistency unavailable; restart the portal when active work is safe.";
  }
  const signature = JSON.stringify([
    stages, item?.projectSlug, item?.progress, item?.pendingFingerprint,
    item?.workflow?.initialized, item?.workflow?.error,
    item?.scoping?.available, item?.scoping?.canRespond, reviewContext, suitabilityContext,
    deploymentSummaryContext, deploymentReview.hidden, deploymentSummary.hidden,
    readinessApproval.hidden, deploymentApproval.hidden, summaryAction.hidden,
    $("suitability-review").hidden, $("suitability-unavailable").hidden,
    milestoneActionsSupported, [...milestoneRequests], conversations.get(`${item?.projectSlug}:scenario`)?.messages,
  ]);
  if (milestoneSignatures.get(listId) === signature) return;
  milestoneSignatures.set(listId, signature);
  if (listId === "stage-history") {
    for (const id of ["brief-panel", "diagram-panel", "deployment-review", "deployment-summary", "suitability-review",
      "suitability-unavailable"]) $("milestone-panels").append($(id));
    $("diagram-panel").hidden = !stages.some((stage) => stage.id === "diagrams" && stage.status === "completed");
  }
  $(listId).replaceChildren(...stages.map((stage) => {
    const li = document.createElement("li");
    const conflicts = stage.prerequisiteConflicts || [];
    li.dataset.status = conflicts.length ? "unconfirmed" : stage.status;
    const icon = document.createElement("span");
    icon.className = "milestone-icon";
    icon.setAttribute("aria-hidden", "true");
    icon.textContent = { blocked: "!", failed: "!", waiting_for_user: "?", handed_off: "..." }[stage.status] || "";
    const heading = document.createElement("strong");
    heading.textContent = stage.label;
    const status = document.createElement("span");
    status.className = "tag milestone-status";
    const waiting = item?.progress.status === "waiting_for_user"
      ? stages.find((entry) => entry.id === item.progress.stage && entry.status === "waiting_for_user") : null;
    const earlierRunning = stage.status === "running" && waiting?.updatedAtUtc && stage.updatedAtUtc
      && Date.parse(stage.updatedAtUtc) <= Date.parse(waiting.updatedAtUtc);
    if (earlierRunning) li.dataset.earlier = "true";
    status.textContent = conflicts.length ? "Needs reconciliation"
      : earlierRunning ? "Earlier report: running" : statuses[stage.status] || stage.status;
    if (earlierRunning && !conflicts.length) status.title = "Reported before the current decision; current activity is unknown.";
    if (stage.status === "not_reported") status.title = "Not started / unreported";
    const summary = document.createElement("p");
    summary.textContent = stage.summary;
    li.append(icon, heading, status, summary);
    if (conflicts.length) {
      const notice = document.createElement("p");
      notice.className = "milestone-prerequisite";
      const missing = conflicts.map((entry) => `${entry.label} (${statuses[entry.status] || entry.status})`).join(", ");
      notice.textContent = `Agent reported ${statuses[stage.status] || stage.status}; earlier required milestones `
        + `need verification: ${missing}. Activity is not proof that they passed.`;
      li.append(notice);
    }
    if (stage.updatedAtUtc) {
      const time = document.createElement("small");
      time.className = "muted";
      time.textContent = `Reported: ${new Date(stage.updatedAtUtc).toLocaleString()}`;
      li.append(time);
    }
    if (listId === "stage-history" && ["bicep", "application"].includes(stage.id) && stage.status === "running"
        && stages.find((entry) => entry.id === "architecture")?.status !== "completed") {
      const notice = document.createElement("p");
      notice.className = "milestone-prerequisite";
      notice.textContent = "Architecture must be completed before implementation continues.";
      li.append(notice);
    }
    const currentStage = listId === "stage-history" && item?.progress.stage === stage.id;
    const reviewedAuthorization = currentStage && !deploymentReview.hidden
      && (!readinessApproval.hidden || !deploymentApproval.hidden);
    const deploymentReviewPending = currentStage && !deploymentReview.hidden && !suitabilityContext;
    const summaryResponse = currentStage && stage.id === "deployment" && !deploymentSummary.hidden
      && !summaryAction.hidden;
    if (listId === "stage-history" && stage.id === reviewStage && !deploymentReview.hidden) {
      li.append(deploymentReview);
    }
    if (summaryResponse) li.append(deploymentSummary);
    if (stage.status === "waiting_for_user") {
      if (currentStage && stage.id !== reviewStage && !deploymentReview.hidden) {
        const notice = document.createElement("p");
        const link = document.createElement("a");
        link.href = "#deployment-review";
        link.textContent = "Review the Azure deployment request";
        link.addEventListener("click", (event) => {
          event.preventDefault();
          deploymentReview.scrollIntoView({ behavior: "smooth", block: "start" });
          $("deployment-review-title").focus({ preventScroll: true });
        });
        notice.append(link, " under Azure deployment. This milestone remains as reported by the agent.");
        li.append(notice);
      }
      if (!workflowManaged(item) && item?.progress.stage === stage.id && item.pendingFingerprint && milestoneActionsSupported
          && !reviewedAuthorization && !deploymentReviewPending && !summaryResponse
          && item.progress.decision !== "readiness-authorization") {
        const resume = document.createElement("button");
        const result = document.createElement("p");
        result.setAttribute("role", "status");
        resume.type = "button";
        resume.className = "secondary milestone-action";
        resume.textContent = "Continue within existing approvals";
        resume.addEventListener("click", () => { void sendMilestoneDecision("continue", stage.id, result, resume); });
        const previous = milestoneRequest("continue", item, stage.id);
        if (previous && previous.status !== "failed") {
          resume.disabled = true;
          result.textContent = decisionStatus(previous.status);
        }
        li.append(resume, result);
        const explanation = document.createElement("p");
        explanation.textContent = "This requests progress only where already authorized; it does not grant new permissions.";
        li.append(explanation);
      }
      const button = document.createElement("button");
      button.type = "button";
      button.className = "secondary milestone-action";
      button.textContent = "Open VS Code chat";
      button.setAttribute("aria-label", `Open VS Code chat to respond to ${stage.label}`);
      button.addEventListener("click", () => action(async () => {
        await reopenChat(stage.id.startsWith("hack-") && !workflowManaged(item) ? "composition" : "scenario");
      }));
      li.append(button);
      if (!workflowManaged(item) && item?.progress.stage === stage.id && !stage.id.startsWith("hack-")
          && ["architecture", "local-validation", "deployment", "review"].includes(stage.id)) {
        const actions = document.createElement("div");
        actions.className = "actions milestone-actions";
        const deploymentReady = reviewContext?.slug === item.projectSlug
          && reviewContext.canApprove === true
          && ["architecture", "local-validation", "deployment"].includes(stage.id);
        const readinessReady = reviewContext?.slug === item.projectSlug && reviewContext.canAuthorizeReadiness;
        const suitabilityReady = stage.id === "review" && suitabilityContext?.slug === item.projectSlug;
        const summaryReady = stage.id === "deployment" && deploymentSummaryContext?.slug === item.projectSlug
          && deploymentSummaryContext.canRespond;
        const replyStatus = document.createElement("p");
        replyStatus.setAttribute("role", "status");
        for (const [kind, label] of [
          ...(!deploymentReady && !readinessReady && !suitabilityReady && !summaryReady
            ? [["details", "Request review details"]] : []),
          ["revise", "Request changes"], ["stop", "Request stop"],
        ]) {
          const choice = document.createElement("button");
          choice.type = "button";
          choice.className = "secondary";
          choice.textContent = label;
          choice.addEventListener("click", () => prepareReviewReply(kind, stage.id, replyStatus));
          actions.append(choice);
        }
        const help = document.createElement("p");
        help.textContent = "Request details or a stop directly. Request changes opens a draft for your edits. "
          + (item.progress.decision === "readiness-authorization"
            ? stage.id === reviewStage
              ? "Review the read-only request in this milestone; ask for details if the scope is incomplete."
              : "Review the read-only request under Azure deployment; ask for details if the scope is incomplete."
            : !deploymentReady && !suitabilityReady && !summaryReady
            ? "Approval requires the full current review. The portal cannot see all options in VS Code chat."
            : "Review the document and its limitations before responding.")
          + " A stop request does not interrupt a running tool.";
        if (deploymentReviewPending) {
          const otherActions = document.createElement("details");
          otherActions.className = "milestone-other-actions";
          const actionsKey = `${item.projectSlug}:${stage.id}`;
          otherActions.open = expandedMilestoneActions.has(actionsKey);
          otherActions.addEventListener("toggle", () => {
            if (otherActions.open) expandedMilestoneActions.add(actionsKey);
            else expandedMilestoneActions.delete(actionsKey);
          });
          const otherActionsSummary = document.createElement("summary");
          otherActionsSummary.textContent = "Other actions";
          otherActions.append(otherActionsSummary, actions, replyStatus, help);
          li.append(otherActions);
        } else {
          li.append(actions, replyStatus, help);
        }
      }
    }
    if (listId === "stage-history") {
      if (stage.id === "requirements" && (item?.scoping?.available || item?.scoping?.canRespond)) {
        li.append($("brief-panel"));
      }
      if (stage.id === "diagrams" && stage.status === "completed") li.append($("diagram-panel"));
      if (stage.id === "deployment" && !deploymentSummary.hidden && !summaryResponse) {
        li.append(deploymentSummary);
      }
      if (stage.id === "review") {
        if (!$("suitability-unavailable").hidden) li.append($("suitability-unavailable"));
        if (!$("suitability-review").hidden) li.append($("suitability-review"));
      }
    }
    return li;
  }));
}
async function detail() {
  const item = scenarios.find((entry) => entry.projectSlug === selected);
  updateSelectionVisibility();
  if (!item) return;
  const managed = workflowManaged(item);
  $("scenario").hidden = managed;
  $("scenario-milestones").hidden = workflowManaged(item);
  $("hack-milestones").hidden = workflowManaged(item);
  $("technical-steps").hidden = workflowManaged(item);
  $("reference-files").hidden = workflowManaged(item);
  $("scenario-title").textContent = item.title;
  $("scenario-status").textContent = group(item);
  const awaitingFirstReport = item.progress.status === "handed_off" && !item.progress.stage
    && !item.progress.updatedAtUtc && !item.scoping?.canRespond;
  $("summary-panel").dataset.handoff = String(awaitingFirstReport);
  $("handoff-heading").hidden = !awaitingFirstReport;
  $("handoff-guidance").hidden = !awaitingFirstReport;
  $("handoff-permissions").hidden = !awaitingFirstReport;
  $("summary").textContent = item.progress.summary;
  const needsAction = ["blocked", "failed", "waiting_for_user", "pending"].includes(item.progress.status)
    || (item.progress.status === "handed_off" && Boolean(item.progress.stage));
  $("agent-next-action").hidden = !needsAction;
  $("agent-next-action").textContent = !reportDetailsSupported && needsAction
    ? "Restart the portal when safe and reload to view agent-reported next actions."
    : item.progress.nextAction
    ? `Agent-reported next action: ${item.progress.nextAction}`
    : "No next action was recorded. Open the existing chat to clarify the blocker and who can resolve it.";
  $("independent-work").hidden = !needsAction || !item.progress.independentWork;
  $("independent-work").textContent = item.progress.independentWork
    ? `Agent-reported independent work: ${item.progress.independentWork}` : "";
  const work = item.workTracking;
  $("work-tracking").hidden = !work || (!work.error && !work.items.length);
  $("work-tracking-error").hidden = !work?.error;
  $("work-tracking-error").textContent = work?.error ? `Work tracking unavailable: ${work.error}` : "";
  $("work-summary").hidden = !work || (!work.error && !work.items.length);
  $("work-summary").textContent = work?.error ? `Work tracking unavailable: ${work.error}` : work?.summary
    ? `Agent-reported queue: ${work.summary.completed} completed; ${work.summary.remaining} remaining; `
      + `${work.summary.readyLocal} local candidates; ${work.summary.blocked} blocked or dependency-waiting. `
      + "Verify evidence and authority in the existing chat; this is not live execution status."
    : "Work totals unavailable; the reports below may be stale. Restart the portal when safe and reload.";
  const workPriority = (entry) => entry.reportedReady && entry.scope === "local" ? 0
    : entry.state === "in_progress" ? 1 : entry.state === "blocked" || entry.blockedBy?.length ? 2
    : entry.state === "pending" ? 3 : entry.state === "completed" ? 4 : 5;
  $("work-items").replaceChildren(...[...(work?.items || [])]
    .sort((left, right) => workPriority(left) - workPriority(right)).map((entry) => {
    const li = document.createElement("li");
    const ready = entry.reportedReady ? " (reported dependencies complete)" : "";
    const dependencies = entry.dependsOn?.length ? ` Dependencies: ${entry.dependsOn.join(", ")}.` : "";
    const blocked = entry.blockedBy?.length ? ` Unresolved prerequisites: ${entry.blockedBy.join(", ")}.` : "";
    const reopened = entry.state === "completed" && entry.reportedCompleted === false
      ? " Completion needs reconciliation." : "";
    const next = entry.nextAction ? ` Next: ${entry.nextAction}` : "";
    const evidence = entry.evidence ? ` Evidence: ${entry.evidence}` : "";
    li.textContent = `${entry.id}: ${entry.summary} — ${entry.state}, ${entry.scope}${ready}.`
      + `${dependencies}${blocked}${reopened}${next}${evidence} Updated: ${entry.updatedAtUtc || "unknown"}.`;
    return li;
  }));
  $("check-chat-status").disabled = busy || (item.progress.status === "saved" && !item.chatLinks?.scenario);
  const concern = activityConcern(item);
  const recoveryNeeded = recoveryAvailable(item);
  const running = ["running", "in_progress"].includes(item.progress.status) && group(item) === "Building";
  $("recover-scenario").textContent = managed ? "Continue work"
    : concern || running ? "Check / resume in existing chat" : "Recover scenario";
  $("recovery-help").textContent = managed
    ? "Ask the existing agent to check activity, complete in-scope repairs and validation, or explain the exact "
      + "external action needed. Confirm the scenario name before sending. This grants no new permissions or approvals."
    : concern
    ? `${concern === "stop" ? "A stop was requested after the last report."
      : concern === "missing" ? "No dated progress report or linked chat signal is available."
      : "No progress report or linked chat signal has been available to this portal for at least 2 minutes."} `
      + "Current activity is unknown; the agent may still be working or waiting. Check the existing chat and "
      + "background work first; only request a resume if it is safe. This grants no new permissions or approvals."
    : running
    ? "Current activity is unknown. Check the existing chat and background work first; only request a resume "
      + "if it is safe. This grants no new permissions or approvals."
    : "Ask the existing scenario agent to inspect the blocker and resume from verified work. Check that it is not "
      + "already working. Recovery does not grant deployment or suitability approval.";
  for (const id of ["recover-scenario", "recovery-help", "recovery-status"]) $(id).hidden = !recoveryNeeded;
  const reported = item.reportedProgress || item.progress;
  $("updated").textContent = reported.updatedAtUtc
    ? `Last reported stage: ${reported.stage || "unknown"} (${reported.status}), ${new Date(reported.updatedAtUtc).toLocaleString()}.`
    : "No agent progress report yet. Existing files and old portal worker errors do not establish current agent state.";
  const activity = item.chatActivity;
  const signal = { prompt: "prompt submitted", tool: "tool activity observed", stop: "turn stop requested",
    "stop-blocked": "turn stop blocked by a progress reminder" }[activity?.lastSignal];
  $("chat-activity").textContent = !chatActivitySupported
    ? "Chat activity: unknown. When it is safe to stop active work, restart the portal and reload to enable chat signals."
    : signal
    ? `Chat activity: current state unknown. Last signal: ${signal} at ${new Date(activity.observedAtUtc).toLocaleString()}. `
      + "Check the existing chat before resuming; background work is not monitored."
    : "Chat activity: unknown. No linked chat signal is available; check the existing chat.";
  const stages = item.stages || [];
  $("scoping-notes").hidden = !item.scoping?.available;
  const scopingSignature = JSON.stringify([item.projectSlug, item.scoping?.available, item.scoping?.text]);
  if (scopingContentSignature !== scopingSignature) {
    if (item.scoping?.available) renderMarkdown($("scoping-content"), item.scoping.text);
    else $("scoping-content").replaceChildren();
    scopingContentSignature = scopingSignature;
  }
  if (scopingDraftSlug !== selected) {
    $("scoping-changes").value = "";
    $("scoping-editor").hidden = true;
    $("scoping-response-error").hidden = true;
    $("scoping-response-error").textContent = "";
    $("scoping-chat-status").textContent = "";
    scopingDraftSlug = selected;
  }
  $("scoping-response").hidden = workflowManaged(item) || !item.scoping?.canRespond;
  renderMilestones(stages.filter((stage) => stage.id.startsWith("hack-")), "hack-stage-history", "hack-stage-count", item);
  $("steps").replaceChildren(...Object.entries(item.progress.steps || {})
    .filter(([stage]) => !stage.startsWith("hack-"))
    .sort(([left], [right]) => {
      const leftIndex = referenceStages.indexOf(left);
      const rightIndex = referenceStages.indexOf(right);
      return (leftIndex === -1 ? referenceStages.length : leftIndex)
        - (rightIndex === -1 ? referenceStages.length : rightIndex);
    })
    .map(([stage, value]) => {
    const li = document.createElement("li");
    li.textContent = `${stage.replaceAll("-", " ")}: ${value.status} - ${value.summary}`;
    return li;
  }));
  const actions = item.actions || {};
  if (!actions.canExport) {
    for (const id of ["export-actions", "export-help", "learner-zip", "coach-zip"]) $(id).hidden = true;
  }
  $("open-agent").textContent = item.progress.status === "saved" ? "Start scenario chat" : "Open scenario chat";
  $("scenario-chat-link-status").textContent = item.progress.status === "saved"
    ? "Starts this scenario's conversation and records its handoff trace."
    : "Automatically finds and reopens this scenario's existing conversation. No copying or new chat is needed.";
  $("package-folder-actions").hidden = !item.packageFolder;
  $("package-folder-path").textContent = item.packageFolder || "";
  $("open-package-folder").disabled = busy;
  $("open-composition").textContent = "Create hack materials";
  $("open-composition").hidden = workflowManaged(item) || !actions.canCompose;
  $("composition-help").hidden = workflowManaged(item) || !actions.canCompose;
  $("open-hack").hidden = !workflowManaged(item) && !actions.canCompose && !actions.canExport;
  $("scenario-actions").hidden = !workflowManaged(item) && !actions.canCompose && !actions.canExport;
  $("hack-project-title").textContent = item.title;
  $("hack-status").textContent = hackGroup(item);
  $("hack-guidance").textContent = workflowManaged(item)
    ? item.composition?.status === "packages_validated"
      ? "The hack package is ready to preview in Skillable Deploy."
      : "Hack creation starts after you approve the working scenario in Build & validate. "
        + "When the package is validated, it becomes available in Skillable Deploy."
    : actions.canCompose
    ? "The working scenario is approved. Create and validate the learner and private coach materials below."
    : actions.canExport ? "Hack materials are validated and ready to export. Event deployment remains a separate request."
    : item.progress.status === "pending"
      ? "Work remains pending. Hack creation and exports stay unavailable until approval "
        + "and validation requirements are met."
    : ["running", "in_progress", "handed_off"].includes(item.progress.status)
      ? "Work was reported in progress. Hack creation and exports remain unavailable until approval and validation requirements are met."
      : `Hack creation and exports depend on scenario approval and package validation. ${
        item.approval?.reason || "Follow the next action in Build & validate."}`;
  $("next-action").textContent = workflowManaged(item)
    ? workflowExperience(item).nextAction
    : actions.canCompose
    ? "Scenario approved. Open Create hack to compose the learner and private coach materials."
    : actions.canExport ? "Hack materials are validated. Open Create hack to export them. No event deployment is implied."
    : {
      running: "Building was reported in progress. Check VS Code for pending tool approvals if updates pause.",
      in_progress: "The latest step is complete, but the scenario is still being built. Check VS Code if updates pause.",
      pending: "Unfinished work is pending. Follow the agent-reported next action in the existing chat; "
        + "no new task dispatch or authority is implied.",
      handed_off: item.progress.stage
        ? "Partial-stage work remains pending. Follow the next action in the existing chat; "
          + "a handoff report does not prove completion."
        : "Your brief was sent. Check VS Code for pending tool approvals while waiting for the first report.",
      waiting_for_user: "Your response is needed. Review the highlighted milestone and its available actions.",
      saved: "Your brief is saved but building has not started. Select Start scenario chat to begin.",
      unknown: "No current progress is available. Check the existing agent chat before opening another one.",
      blocked: "Building needs attention. Review the issue above in the existing agent chat.",
      failed: "Building reported a failure. Review the issue above in the existing agent chat.",
    }[item.progress.status] || "Check the existing agent chat for the next step.";
  if (stopObserved(item)) {
    $("next-action").textContent = "A chat stop was requested after the last report. Check the existing chat and "
      + "background work; if no work is active, use Check / resume in existing chat.";
  }
  if (!actions.canCompose && item.approval?.reason && item.progress.status === "waiting_for_user") {
    $("next-action").textContent += ` Hack materials are not available: ${item.approval.reason}`;
  }
  renderScopingResponse(item);
  $("open-agent").disabled = busy;
  $("open-composition").disabled = busy;
  const slug = selected, version = selectionVersion;
  await loadConversation();
  if (version !== selectionVersion) return;
  if (workflowManaged(item)) {
    suitabilityContext = null;
    reviewContext = null;
    deploymentSummaryContext = null;
    for (const id of ["suitability-review", "suitability-unavailable", "deployment-review",
      "deployment-summary", "scoping-response"]) $(id).hidden = true;
    renderWorkflow(item);
  } else {
    await showSuitabilityReview(item, slug, version);
    if (version !== selectionVersion) return;
    await showDeploymentReview(item, slug, version);
    if (version !== selectionVersion) return;
    await showDeploymentSummary(item, slug, version);
    if (version !== selectionVersion) return;
  }
  updateMilestoneControls();
  renderScopingResponse(item);
  const files = await api(`/api/files?project=${encodeURIComponent(slug)}`);
  if (version !== selectionVersion) return;
  renderDiagrams(files, item);
  let hasExport = false;
  for (const audience of ["learner", "coach"]) {
    const available = actions.canExport && files.some((file) => file.audience === audience);
    $(`${audience}-zip`).hidden = !available;
    hasExport ||= available;
    $(`${audience}-zip`).href = `/api/export?project=${encodeURIComponent(slug)}&audience=${audience}`;
  }
  $("export-actions").hidden = !hasExport;
  $("export-help").hidden = !hasExport;
  const signature = JSON.stringify(files);
  if (signature === fileSignature) return;
  fileSignature = signature;
  $("files").replaceChildren(...fileGroups(files, [["reference", "Reference"]], slug));
}
function suitabilityMessage(fingerprint) {
  return `I explicitly approve this working scenario for hack authoring, as reviewed in snapshot ${fingerprint}. `
    + "Verify the snapshot is still current and record my approval with hack_workflow.py approve. "
    + "Do not start hack composition automatically, deploy an event or publish.";
}
function renderSuitabilityControls() {
  const scope = conversationScope();
  const context = suitabilityContext;
  const request = context && suitabilityRequests.get(`${context.slug}:${context.fingerprint}`);
  $("suitability-approve").disabled = !context || !scope || scope.phase !== "scenario" || scope.slug !== context.slug
    || !conversations.get(scope.key)?.canSend || busy || Boolean(conversationSending)
    || !$("suitability-confirm").checked || Boolean(request && request.status !== "failed");
  $("suitability-help").textContent = !scope || !conversations.get(scope.key)?.canSend
    ? "Open the existing scenario chat before sending approval." : "";
}
async function showSuitabilityReview(item, slug, version) {
  if (item.progress.status !== "waiting_for_user" || item.progress.stage !== "review") {
    suitabilityContext = null;
    $("suitability-review").hidden = true;
    $("suitability-unavailable").hidden = true;
    return;
  }
  if (!suitabilitySupported) {
    suitabilityContext = null;
    $("suitability-review").hidden = true;
    $("suitability-unavailable").hidden = false;
    $("suitability-unavailable").textContent = "Restart the portal to enable scenario approval.";
    return;
  }
  const review = await api(`/api/suitability-review?project=${encodeURIComponent(slug)}`);
  if (version !== selectionVersion) return;
  if (!review.available) {
    suitabilityContext = null;
    $("suitability-review").hidden = true;
    $("suitability-unavailable").hidden = item.stages?.find((stage) => stage.id === "review")?.source !== "approval-record";
    $("suitability-unavailable").textContent = `Scenario approval unavailable: ${review.reason || "No current review."}`;
    return;
  }
  $("suitability-unavailable").hidden = true;
  if (suitabilityContext?.slug !== slug || suitabilityContext.fingerprint !== review.fingerprint) {
    $("suitability-confirm").checked = false;
    $("suitability-status").textContent = "";
  }
  suitabilityContext = { slug, fingerprint: review.fingerprint };
  $("suitability-review").hidden = false;
  const checked = review.checkedAtUtc ? ` Checked: ${new Date(review.checkedAtUtc).toLocaleString()}.` : "";
  $("suitability-evidence").textContent = review.evidenceType === "historical-user-attestation"
    ? "Evidence is a historical user attestation, not independently observed live validation."
    : `Live validation passed.${checked} Checks: ${Object.keys(review.checks || {}).join(", ")}.`;
  $("suitability-limitations").textContent = Array.isArray(review.limitations) && review.limitations.length
    ? `Limitations: ${review.limitations.join(" ")}` : "Review costs and limitations in the reference files.";
  $("suitability-app").hidden = !review.applicationUrl;
  if (review.applicationUrl) $("suitability-app").href = review.applicationUrl;
  const key = `${slug}:${review.fingerprint}`;
  if (!suitabilityRequests.has(key)) {
    const sent = conversations.get(`${slug}:scenario`)?.messages?.find((message) =>
      message.role === "user" && message.text === suitabilityMessage(review.fingerprint));
    if (sent) suitabilityRequests.set(key, { requestId: sent.id, status: sent.status });
  }
  const previous = suitabilityRequests.get(key);
  if (previous?.status === "dispatched") {
    $("suitability-status").textContent = "Approval sent to the editor. Waiting for the agent to verify and record it.";
  } else if (previous && ["unknown", "dispatching"].includes(previous.status)) {
    $("suitability-status").textContent = "Delivery is uncertain. Check the existing scenario chat before retrying.";
  }
  renderSuitabilityControls();
}
async function approveSuitability() {
  const scope = conversationScope(), context = suitabilityContext;
  if (!scope || scope.phase !== "scenario" || scope.slug !== context?.slug || busy || conversationSending
      || !conversations.get(scope.key)?.canSend || !$("suitability-confirm").checked) return;
  const key = `${context.slug}:${context.fingerprint}`;
  const previous = suitabilityRequests.get(key);
  if (previous && previous.status !== "failed") return;
  const request = previous || { requestId: crypto.randomUUID().replaceAll("-", "") };
  request.status = "dispatching";
  suitabilityRequests.set(key, request);
  conversationSending = scope.key;
  $("suitability-status").textContent = "Sending your approval to the existing scenario agent...";
  renderConversation();
  renderSuitabilityControls();
  try {
    const result = await api("/api/conversation/send", {
      projectSlug: scope.slug, phase: "scenario", text: suitabilityMessage(context.fingerprint),
      requestId: request.requestId, suitabilityFingerprint: context.fingerprint,
    });
    request.status = result.status;
    if (result.status !== "dispatched") {
      throw new Error(result.error || "Delivery is unconfirmed. Check the existing scenario chat before retrying.");
    }
    if (suitabilityContext?.slug === context.slug && suitabilityContext.fingerprint === context.fingerprint) {
      $("suitability-status").textContent = "Approval sent to the editor. Waiting for the agent to verify and record it.";
    }
  } catch (value) {
    if (request.status === "dispatching") request.status = "unknown";
    if (suitabilityContext?.slug === context.slug && suitabilityContext.fingerprint === context.fingerprint) {
      $("suitability-status").textContent = `Approval not confirmed: ${value.message}`;
    }
  } finally {
    conversationSending = "";
    await loadConversation();
    renderConversation();
    renderSuitabilityControls();
  }
}
function fileGroups(files, audiences, slug) {
  return audiences
    .filter(([audience]) => files.some((file) => file.audience === audience))
    .map(([audience, name]) => {
      const section = document.createElement("section");
      const heading = document.createElement("h3");
      heading.textContent = name;
      section.append(heading);
      for (const file of files.filter((entry) => entry.audience === audience)) {
        const button = document.createElement("button");
        button.className = "file";
        button.type = "button";
        button.textContent = file.path;
        button.addEventListener("click", () => preview(slug, file.path).catch(error));
        section.append(button);
      }
      return section;
    });
}
async function showDeploymentReview(item, slug, version) {
  reviewContext = null;
  const outcomes = [["requirements", "Scenario description"], ["architecture", "Architecture"],
    ["diagrams", "Architecture and runtime diagrams"], ["bicep", "Bicep"],
    ["application", "Application"], ["local-validation", "Creation review"]]
    .map(([id, label]) => {
      const step = item.stages?.find((stage) => stage.id === id);
      return step?.status === "completed" ? null
        : step ? `${label}: ${step.status.replaceAll("_", " ")} - ${step.summary}` : `${label}: not reported`;
    }).filter(Boolean);
  $("deployment-preparation-attention").hidden = !outcomes.length;
  const outcomesSignature = JSON.stringify([slug, outcomes]);
  if (outcomesSignature !== preparationOutcomesSignature) {
    $("deployment-preparation-outcomes").replaceChildren(...outcomes.map((text) => {
      const line = document.createElement("li");
      line.textContent = text;
      return line;
    }));
    preparationOutcomesSignature = outcomesSignature;
  }
  if (item.progress.status !== "waiting_for_user") {
    $("deployment-review").hidden = true;
    $("readiness-approval-action").hidden = true;
    $("deployment-approval-action").hidden = true;
    $("prepare-readiness-action").hidden = true;
    reviewSignature = "";
    return;
  }
  const review = await api(`/api/review?project=${encodeURIComponent(slug)}`);
  if (version !== selectionVersion) return;
  const canRequestPreparation = milestoneActionsSupported && Boolean(item.pendingFingerprint)
    && !suitabilityContext && ["architecture", "local-validation", "deployment", "review"].includes(item.progress.stage);
  $("deployment-review").hidden = !review.available
    && !(canRequestPreparation && item.progress.stage === "deployment");
  if (!review.available) {
    reviewSignature = "";
    $("review-content").replaceChildren();
    $("review-path").textContent = "The agent has not saved the current deployment review.";
    $("readiness-approval-action").hidden = true;
    $("deployment-approval-action").hidden = true;
    $("prepare-readiness-action").hidden = $("deployment-review").hidden || !canRequestPreparation;
    $("prepare-readiness").textContent = item.progress.decision?.includes("deployment")
      ? "Ask agent to update readiness results" : "Ask agent to prepare readiness checks";
    if (!$("deployment-review").hidden) {
      $("deployment-review-title").textContent = "Prepare Azure deployment";
      $("deployment-review-origin").hidden = true;
      $("next-action").textContent = item.progress.decision?.includes("deployment")
        ? "The agent requests deployment approval, but the review is missing. Ask it to save the current "
          + "results and deployment scope before deciding."
        : "Ask the agent to prepare the readiness request and deployment review. "
          + "This does not authorize Azure checks or deployment.";
    } else if (item.progress.decision === "readiness-authorization") {
      $("next-action").textContent = "The agent is requesting read-only readiness authorization, not deployment "
        + "approval. Review the request and respond in the portal conversation.";
    } else if (!suitabilityContext
        && ["architecture", "local-validation", "deployment", "review"].includes(item.progress.stage)) {
      $("next-action").textContent = "If deployment approval is requested, ask the scenario agent to save a "
        + "deployment-review.md with the proposed scope, then refresh to review it and prepare your response.";
    }
    return;
  }
  const signature = `${review.fingerprint}:${item.progress.decision || ""}:${item.progress.stage}`;
  if (signature !== reviewSignature) {
    renderMarkdown($("review-content"), review.text);
    $("review-path").textContent = review.path;
    $("deployment-approval-status").textContent = "";
    $("readiness-approval-status").textContent = "";
    $("deployment-confirm").checked = false;
    $("readiness-confirm").checked = false;
    reviewSignature = signature;
  }
  const canApprove = deploymentDecisionSupported && milestonePrerequisitesSupported && review.canApprove === true
    && item.progress.decision === "deployment-ready-authorization";
  const canAuthorizeReadiness = milestoneActionsSupported && review.canAuthorizeReadiness === true;
  reviewContext = { slug, fingerprint: review.fingerprint, path: review.path, canApprove, canAuthorizeReadiness };
  const deploymentDecision = ["architecture", "local-validation", "deployment"].includes(item.progress.stage);
  const deploymentMilestone = item.stages?.some((stage) => stage.id === "deployment");
  const reportedStage = item.stages?.find((stage) => stage.id === item.progress.stage)?.label || item.progress.stage;
  $("deployment-review-origin").hidden = !deploymentMilestone || item.progress.stage === "deployment";
  $("deployment-review-origin").textContent = `The agent's pending report is under ${reportedStage}; `
    + "the reported milestone status is unchanged.";
  $("deployment-approval-action").hidden = !deploymentDecision || !canApprove;
  $("readiness-approval-action").hidden = !deploymentDecision || !canAuthorizeReadiness;
  $("prepare-readiness-action").hidden = !canRequestPreparation
    || (deploymentDecision && (canApprove || canAuthorizeReadiness));
  $("prepare-readiness").textContent = item.progress.decision?.includes("deployment")
    ? "Ask agent to update readiness results" : "Ask agent to prepare readiness checks";
  $("deployment-review-title").textContent = item.progress.decision === "readiness-authorization"
    ? "Read-only Azure readiness authorization"
    : deploymentDecision && canApprove ? "Azure deployment authorization" : "Deployment review and next decision";
  if (canAuthorizeReadiness && deploymentDecision) {
    $("next-action").textContent = "Step 1: select Authorize reviewed read-only checks and continue after reviewing "
      + "the exact scope. This is read-only readiness authorization, not deployment approval.";
  } else if (canApprove && deploymentDecision) {
    $("next-action").textContent = "Step 2: review the current agent-reported results and deployment scope. "
      + "Resolve failed, unknown or missing checks before deciding. The portal does not independently verify the checks.";
  } else if ((!deploymentDecisionSupported || !milestonePrerequisitesSupported)
      && item.progress.decision?.includes("deployment")) {
    $("next-action").textContent = "When active work is safely stopped, restart the portal server and reload "
      + "to use the updated deployment authorization action. You can review the existing VS Code chat meanwhile.";
  } else if (item.progress.decision?.includes("deployment")) {
    $("next-action").textContent = "Deployment approval is unavailable until the agent reports all required "
      + "checks passed and the required earlier milestones completed. Ask the agent to update the "
      + "current results and explain any blockers; the portal does not independently verify those reports.";
  } else if (canRequestPreparation) {
    $("next-action").textContent = "Under Azure deployment, ask the agent to prepare readiness checks and "
      + "clarify the next decision. This request does not authorize checks or deployment.";
  } else {
    $("next-action").textContent = "Review the deployment information and respond in the existing scenario chat.";
  }
}
async function showDeploymentSummary(item, slug, version) {
  deploymentSummaryContext = null;
  const stage = item.stages?.find((entry) => entry.id === "deployment");
  if (!stage || ["not_reported", "available"].includes(stage.status)) {
    $("deployment-readiness-evidence").hidden = true;
    $("deployment-summary").hidden = true;
    deploymentSummarySignature = "";
    return;
  }
  const finalReport = ["completed", "failed"].includes(stage.status);
  if (finalReport || $("deployment-review").hidden) $("deployment-readiness-evidence").hidden = true;
  $("deployment-summary").hidden = !finalReport;
  $("deployment-summary-action").hidden = true;
  if (!deploymentSummarySupported) {
    $("deployment-readiness-evidence").hidden = true;
    if (finalReport) $("deployment-summary-path").textContent =
      "Restart the portal server and reload to view the deployment report here.";
    $("deployment-summary-content").replaceChildren();
    return;
  }
  const summary = await api(`/api/deployment-summary?project=${encodeURIComponent(slug)}`);
  if (version !== selectionVersion) return;
  if (!summary.available) {
    $("deployment-readiness-evidence").hidden = true;
    if (finalReport) $("deployment-summary-path").textContent = "The agent has not saved a deployment report yet.";
    $("deployment-summary-content").replaceChildren();
    deploymentSummarySignature = "";
    return;
  }
  if (!finalReport) {
    const details = summary.text.match(/^##[ \t]+Deployment Details[ \t]*\r?\n([\s\S]*?)(?=^##[ \t]+|(?![\s\S]))/im);
    if (details && !$("deployment-review").hidden) {
      const signature = JSON.stringify([slug, details[1]]);
      if (signature !== readinessEvidenceSignature) {
        renderMarkdown($("deployment-readiness-evidence-content"), details[1]);
        readinessEvidenceSignature = signature;
      }
      $("deployment-readiness-evidence").hidden = false;
    } else $("deployment-readiness-evidence").hidden = true;
    return;
  }
  $("deployment-summary-title").textContent = stage.status === "completed"
    ? "Azure deployment report" : "Azure deployment attempt report";
  if (summary.fingerprint !== deploymentSummarySignature) {
    renderMarkdown($("deployment-summary-content"), summary.text.replace(
      /^# Step 5: Deployment Summary\b/im, "# Deployment Summary"));
    $("deployment-summary-path").textContent = summary.path;
    $("deployment-summary-status").textContent = "";
    $("summary-confirm").checked = false;
    deploymentSummarySignature = summary.fingerprint;
  }
}
function milestoneDecision(kind, item, stage) {
  const context = kind === "summary" ? deploymentSummaryContext : reviewContext;
  if (["continue", "details", "stop", "prepare-readiness"].includes(kind)) {
    if (!item?.pendingFingerprint || item.progress.stage !== stage) return null;
    const messages = {
      continue: "Reconcile my actual prior responses and reuse matching authority. This grants no new Azure, directory, "
        + "deployment, suitability, event or publication authorization. If authority is missing or materially changed, "
        + "report the exact outstanding decision and options in the portal and wait.",
      details: "Describe the pending decision and its exact options and targets in a portal status report. "
        + "For readiness, list exact targets, checks and exclusions under '## Read-only readiness authorization' "
        + "in deployment-review.md; for deployment, save the full scope there. "
        + "Do not perform operations beyond my existing authorization.",
      "prepare-readiness": "Prepare the Azure deployment review and reconcile my actual prior scoped consent. "
        + "Continue independent authorized work. If read-only readiness authority is genuinely missing, describe "
        + "the exact targets, checks and exclusions under '## Read-only readiness authorization' in "
        + "deployment-review.md and report --stage deployment --status waiting_for_user "
        + "--decision readiness-authorization. Report readiness checks and blockers under deployment, not "
        + "architecture or review. Do not query Azure beyond existing authority. Reconcile existing preparation "
        + "and readiness evidence into the review, including failures, unknowns and deferred what-if. Report "
        + "completed Bicep, application and local validation only if verified. Only after every required readiness "
        + "check passes, request genuinely missing deployment approval with --decision deployment-ready-authorization "
        + "at the waiting deployment stage. Otherwise explain blockers and the next decision; continue independent "
        + "authorized work. This request grants no consent to checks, writes or deployment.",
      stop: "Stop work on this scenario. Do not deploy, make further cloud changes, start hack composition or publish. "
        + "Confirm when you have stopped.",
    };
    return { fingerprint: item.pendingFingerprint, phase: stage.startsWith("hack-") ? "composition" : "scenario",
      payload: { pendingStageFingerprint: item.pendingFingerprint, pendingStage: stage },
      text: `For the ${stage} pending report ${item.pendingFingerprint}: ${messages[kind]}` };
  }
  if (!context || context.slug !== item?.projectSlug) return null;
  const prefix = `(review fingerprint: ${context.fingerprint}; SHA-256 of the file's raw bytes, `
    + "verifiable with Get-FileHash -Algorithm SHA256). "
    + "Verify the file before editing it; portal status updates do not invalidate this review. "
    + "Do not require the fingerprint to be embedded in the file or confuse it with a suitability fingerprint. "
    + "Reuse matching prior authority for unchanged targets and operations; request only genuinely missing "
    + "authority or materially changed scope.";
  if (kind === "readiness" && context.canAuthorizeReadiness) {
    return { ...context, phase: "scenario", payload: { readinessReviewFingerprint: context.fingerprint },
      text: `I authorize only the read-only readiness checks and targets described in ${context.path} ${prefix}, `
        + "subject to my existing restrictions. This does not authorize deployment, writes, directory changes, "
        + "new permissions, scenario suitability, event deployment or publication. Verify the review is current "
        + "and ask before any operation outside that scope." };
  }
  if (kind === "deployment" && context.canApprove) {
    return { ...context, phase: "scenario", payload: { deploymentReviewFingerprint: context.fingerprint },
      text: `I approve the Azure deployment explicitly proposed in ${context.path} ${prefix}, `
        + "within its stated targets, operations, costs and limitations. I also authorize the necessary read-only "
        + "Azure readiness, quota and what-if checks for those reviewed targets, subject to my explicit restrictions. "
        + "This does not approve separate directory operations, role assignments or privilege changes beyond the "
        + "reviewed scope, event deployment, publication or scenario suitability. Verify the review is current "
        + "and obtain any other required approvals before proceeding. Recheck affected prerequisites and target "
        + "when changed; stop for failed, unknown or mismatched required checks rather than deploying." };
  }
  if (kind === "summary" && context.canRespond) {
    return { ...context, phase: "scenario", payload: { deploymentSummaryFingerprint: context.fingerprint },
      text: `I reviewed and approve the deployment summary in ${context.path} ${prefix}, `
        + "including any recorded what-if results and limitations. Proceed only within my existing deployment "
        + "authorization. This does not approve additional scope, directory operations, permissions, scenario "
        + "suitability, event deployment or publication. Reconcile my actual prior responses and reuse matching "
        + "read-only authorization. If further authorization is needed, explain the exact pending decision." };
  }
  return null;
}
function milestoneRequest(kind, item, stage) {
  const decision = milestoneDecision(kind, item, stage);
  if (!decision) return null;
  const key = `${item.projectSlug}:${kind}:${decision.fingerprint}`;
  if (!milestoneRequests.has(key)) {
    const sent = conversations.get(`${item.projectSlug}:${decision.phase}`)?.messages?.find((message) =>
      message.role === "user" && message.text === decision.text);
    if (sent) milestoneRequests.set(key, { requestId: sent.id, status: sent.status });
  }
  return milestoneRequests.get(key);
}
function decisionStatus(status) {
  return status === "dispatched" ? "Sent to the existing agent. Waiting for its response."
    : status === "failed" ? "Not sent. You can retry after resolving the reported issue."
    : "Delivery is uncertain or in progress. Check the existing chat before retrying.";
}
function updateMilestoneControls() {
  const item = scenarios.find((entry) => entry.projectSlug === selected);
  const scope = conversationScope();
  if (workflowManaged(item)) {
    for (const id of ["prepare-readiness", "approve-readiness", "prepare-deployment-approval",
      "prepare-summary-response"]) $(id).disabled = true;
    updateWorkflowControls();
    return;
  }
  const prepare = milestoneDecision("prepare-readiness", item, item?.progress.stage);
  const prepareRequest = milestoneRequest("prepare-readiness", item, item?.progress.stage);
  $("prepare-readiness").disabled = !prepare || !scope || scope.slug !== item?.projectSlug
    || scope.phase !== prepare.phase || !conversations.get(scope.key)?.canSend || busy || Boolean(conversationSending)
    || Boolean(prepareRequest && prepareRequest.status !== "failed");
  $("prepare-readiness-status").textContent = prepareRequest ? decisionStatus(prepareRequest.status) : "";
  for (const [kind, button, check, status] of [
    ["readiness", "approve-readiness", "readiness-confirm", "readiness-approval-status"],
    ["deployment", "prepare-deployment-approval", "deployment-confirm", "deployment-approval-status"],
    ["summary", "prepare-summary-response", "summary-confirm", "deployment-summary-status"],
  ]) {
    const decision = milestoneDecision(kind, item);
    const request = milestoneRequest(kind, item);
    $(button).disabled = !decision || !$(check).checked || !scope || scope.slug !== item?.projectSlug
      || scope.phase !== decision.phase || !conversations.get(scope.key)?.canSend || busy || Boolean(conversationSending)
      || Boolean(request && request.status !== "failed");
    if (request) $(status).textContent = decisionStatus(request.status);
  }
}
async function sendMilestoneDecision(kind, stage, statusElement, actionButton) {
  const item = scenarios.find((entry) => entry.projectSlug === selected);
  const decision = milestoneDecision(kind, item, stage);
  const scope = conversationScope();
  const ids = { readiness: ["readiness-confirm", "readiness-approval-status"],
    deployment: ["deployment-confirm", "deployment-approval-status"],
    summary: ["summary-confirm", "deployment-summary-status"] };
  const status = statusElement || $(ids[kind][1]);
  if (!decision || !scope || scope.slug !== item?.projectSlug || scope.phase !== decision.phase
      || !conversations.get(scope.key)?.canSend || busy || conversationSending
      || (ids[kind] && !$(ids[kind][0]).checked)) {
    status.textContent = "Review the current request and open its existing conversation before responding.";
    return;
  }
  const key = `${item.projectSlug}:${kind}:${decision.fingerprint}`;
  const previous = milestoneRequest(kind, item, stage);
  if (previous && previous.status !== "failed") return;
  const request = previous || { requestId: crypto.randomUUID().replaceAll("-", "") };
  request.status = "dispatching";
  milestoneRequests.set(key, request);
  conversationSending = scope.key;
  if (actionButton) actionButton.disabled = true;
  status.textContent = "Sending your response to the existing agent...";
  updateMilestoneControls();
  try {
    const result = await api("/api/conversation/send", { projectSlug: scope.slug, phase: decision.phase,
      text: decision.text, requestId: request.requestId, ...decision.payload });
    request.status = result.status;
    status.textContent = result.status === "failed" ? `Not sent: ${result.error || "Retry after resolving the issue."}`
      : decisionStatus(result.status);
  } catch (value) {
    request.status = "unknown";
    status.textContent = `Delivery not confirmed: ${value.message}. Check the existing chat before retrying.`;
  } finally {
    conversationSending = "";
    if (actionButton) actionButton.disabled = request.status !== "failed";
    await loadConversation();
    renderConversation();
    updateMilestoneControls();
  }
}
async function preview(slug, path) {
  const version = selectionVersion, view = viewVersion;
  const url = `/api/file?project=${encodeURIComponent(slug)}&path=${encodeURIComponent(path)}`;
  const response = await fetch(url);
  if (!response.ok) throw new Error((await response.json()).error);
  const image = path.toLowerCase().endsWith(".png");
  const markdown = path.toLowerCase().endsWith(".md");
  const text = image ? "" : await response.text();
  if (version !== selectionVersion || view !== viewVersion) return;
  $("preview").hidden = false;
  $("preview-title").textContent = path;
  $("preview-image").hidden = !image;
  $("preview-text").hidden = image || markdown;
  $("preview-markdown").hidden = !markdown;
  if (image) $("preview-image").src = url;
  else if (markdown) renderMarkdown($("preview-markdown"), text);
  else $("preview-text").textContent = text;
  $("preview").scrollIntoView({ behavior: "smooth", block: "start" });
}
async function handoff(phase) {
  if (!selected) throw new Error("Select a scenario.");
  const request = { projectSlug: selected, phase };
  if (phase === "deployment-review") {
    if (reviewContext?.slug !== selected) throw new Error("Refresh and read the current review before continuing.");
    request.reviewFingerprint = reviewContext.fingerprint;
  }
  const value = await api("/api/handoff", request);
  $("scenario-handoff-status").textContent = value.message;
  $("hack-handoff-status").textContent = value.message;
}
async function reopenChat(phase) {
  if (!selected) throw new Error("Select a scenario.");
  const value = await api("/api/chat-open", { projectSlug: selected, phase });
  $("scenario-chat-link-status").textContent = value.message;
  return value;
}
async function openScenarioChat() {
  const item = scenarios.find((entry) => entry.projectSlug === selected);
  if (!item) throw new Error("Select a scenario.");
  if (item.progress.status === "saved" && !item.chatLinks?.scenario) {
    await handoff(item.intakeMode === "scope" ? "scoping" : "scenario");
  }
  else await reopenChat("scenario");
}
async function respondToScoping(decision) {
  const slug = selected;
  const item = scenarios.find((entry) => entry.projectSlug === selected);
  if (!item?.scoping?.canRespond) throw new Error("Refresh and review a brief that is awaiting your response.");
  const changes = $("scoping-changes").value.trim();
  if (decision === "changes_requested" && !changes) throw new Error("Describe the changes you want before submitting.");
  if (decision === "confirmed" && changes) throw new Error("Submit your requested changes or clear them before confirming.");
  scopingPendingSlug = slug;
  renderScopingResponse(item);
  try {
    const value = await api("/api/scoping-response", {
      projectSlug: slug, fingerprint: item.scoping.fingerprint, decision, changes,
    });
    const current = scenarios.find((entry) => entry.projectSlug === slug);
    if (current?.scoping) {
      current.scoping.response = value.response;
      current.scoping.responseCurrent = value.response.fingerprint === current.scoping.fingerprint;
    }
    if (selected !== slug) return;
    $("scoping-changes").value = "";
    $("scoping-editor").hidden = true;
    drawBoard();
    if (current) $("scenario-status").textContent = group(current);
  } finally {
    scopingPendingSlug = "";
  }
}
async function action(work, scoping = false, errorId = "error") {
  if (busy) return;
  const slug = selected;
  busy = true;
  renderConversation();
  $(errorId).hidden = true;
  if (scoping) $("scoping-response-error").hidden = true;
  const buttons = ["open-agent", "open-composition", "check-chat-status", "permissions-open-chat",
    "handoff-permissions-open-chat",
    "scoping-confirm", "scoping-modify", "scoping-request-changes", "scoping-cancel", "scoping-open-chat"];
  for (const id of buttons) $(id).disabled = true;
  try { await work(); } catch (value) {
    error(value, errorId);
    if (scoping && selected === slug) {
      $("scoping-response-error").textContent = value.message;
      $("scoping-response-error").hidden = false;
      $("scoping-response-error").focus({ preventScroll: true });
      $("scoping-response-error").scrollIntoView({ block: "nearest" });
    }
  }
  finally {
    busy = false;
    for (const id of buttons) $(id).disabled = false;
    const item = scenarios.find((entry) => entry.projectSlug === selected);
    if (item) {
      $("check-chat-status").disabled = item.progress.status === "saved" && !item.chatLinks?.scenario;
      renderScopingResponse(item);
    }
    renderConversation();
  }
}
function systemButtons() {
  for (const id of ["system-check", "system-identity"]) {
    $(id).disabled = systemBusy || !$("system-consent").checked;
  }
}
function saveConnectionObservation(service, observation, kind = "") {
  try {
    const key = `fbcbuilder-connection-${kind ? `${kind}-` : ""}${service}`;
    if (observation === null) sessionStorage.removeItem(key);
    else sessionStorage.setItem(key, JSON.stringify(observation));
  } catch (value) {
    if (!["SecurityError", "QuotaExceededError"].includes(value.name)) throw value;
    $("connection-support").textContent = "Connection results cannot be saved for this tab; check again after a reload.";
  }
}
function validConnectionDiagnostics(result) {
  const detail = (item) => item && typeof item.detail === "string" && item.detail.length <= 1000;
  return result && detail(result.tool) && ["available", "missing"].includes(result.tool.status)
    && detail(result.authentication) && ["verified", "not_verified", "not_checked"].includes(result.authentication.status)
    && Array.isArray(result.network) && result.network.length === 2 && result.network.every((item) =>
      detail(item) && typeof item.endpoint === "string" && item.endpoint.length <= 300
      && typeof item.url === "string" && item.url.length <= 300
      && ["responded", "attention", "failed"].includes(item.status));
}
function drawConnectionDiagnostics(service, observation) {
  const { tool, network, authentication } = observation.result;
  $(`connection-${service}-diagnostics`).textContent = [
    `Last diagnosis: ${new Date(observation.checkedAt).toLocaleString()}; results may have changed.`,
    `Tool (${tool.status}): ${tool.detail}`,
    ...network.map((item) => `Network - ${item.endpoint} (${item.url}; ${item.status}): ${item.detail}`),
    `Authentication (${authentication.status.replaceAll("_", " ")}): ${authentication.detail}`,
  ].join("\n");
}
function restoreConnectionDiagnostics(service) {
  let saved;
  try { saved = sessionStorage.getItem(`fbcbuilder-connection-diagnostic-${service}`); }
  catch (value) {
    if (!["SecurityError", "QuotaExceededError"].includes(value.name)) throw value;
    $("connection-support").textContent = "Connection results cannot be saved for this tab; check again after a reload.";
    return;
  }
  if (saved === null) return;
  let observation;
  try { observation = JSON.parse(saved); }
  catch (value) {
    if (!(value instanceof SyntaxError)) throw value;
  }
  if (!observation || typeof observation.checkedAt !== "string" || !Number.isFinite(Date.parse(observation.checkedAt))
      || !validConnectionDiagnostics(observation.result)) {
    $(`connection-${service}-diagnostics`).textContent = "Saved diagnostics are invalid; diagnose again.";
    return;
  }
  drawConnectionDiagnostics(service, observation);
}
function clearConnectionDiagnostics(service) {
  saveConnectionObservation(service, null, "diagnostic");
  $(`connection-${service}-diagnostics`).textContent = "Sign-in may change this result. Diagnose again afterward.";
}
async function diagnoseConnection(service) {
  const check = $(`connection-${service}-check`);
  const chat = $(`connection-${service}-chat`);
  const diagnose = $(`connection-${service}-diagnose`);
  const status = $(`connection-${service}-diagnostics`);
  if (!connectionDiagnosticsSupported || check.disabled || chat.disabled || diagnose.disabled) return;
  check.disabled = true;
  chat.disabled = true;
  diagnose.disabled = true;
  status.textContent = "Checking the tool, network endpoints and authentication; this may take a moment...";
  try {
    saveConnectionObservation(service, null, "diagnostic");
    const result = await api("/api/connections/diagnose", { service });
    if (!validConnectionDiagnostics(result)) throw new Error("The diagnostic response was incomplete.");
    const observation = { checkedAt: new Date().toISOString(), result };
    drawConnectionDiagnostics(service, observation);
    saveConnectionObservation(service, observation, "diagnostic");
  } catch (value) {
    status.textContent = `Diagnostics could not complete: ${value.message}`;
  } finally {
    check.disabled = false;
    chat.disabled = false;
    diagnose.disabled = false;
  }
}
function drawConnectionObservation(service, observation) {
  const label = { azure: "Azure", azd: "azd", github: "GitHub" }[service];
  const indicator = $(`connection-${service}-indicator`);
  const passed = observation.state === "connected";
  indicator.dataset.state = observation.state;
  indicator.textContent = passed ? "✓" : "!";
  indicator.setAttribute("aria-label", `${label}: last connection check ${passed ? "passed" : "failed"}`);
  const checked = new Date(observation.checkedAt).toLocaleString();
  $(`connection-${service}-status`).textContent = passed
    ? `${service === "azd" ? label : `${label} CLI`}: ${observation.account}`
      + `${service === "azure" ? `; subscription: ${observation.subscription}` : ""}`
      + `${observation.tenantId ? `; tenant: ${observation.tenantId}` : ""}. `
      + `Last checked ${checked}; the account may have changed.`
    : `Last connection check failed ${checked}; check again for details.`;
  connectionObservations.set(service, observation);
  updateConnectionMatch();
}
function updateConnectionMatch() {
  const azure = connectionObservations.get("azure");
  const azd = connectionObservations.get("azd");
  const message = $("connection-account-match");
  const warning = $("connection-account-warning");
  const comparable = azure?.state === "connected" && azd?.state === "connected";
  const accountsDiffer = comparable && azure.account.trim().toLowerCase() !== azd.account.trim().toLowerCase();
  const tenantsDiffer = comparable && azure.tenantId.trim().toLowerCase() !== azd.tenantId.trim().toLowerCase();
  const mismatch = accountsDiffer || tenantsDiffer;
  warning.hidden = !mismatch;
  message.dataset.state = mismatch ? "mismatch" : comparable ? "match" : "unknown";
  message.textContent = mismatch
    ? `Warning: The last checked Azure CLI and azd ${accountsDiffer && tenantsDiffer ? "accounts and tenants"
      : accountsDiffer ? "account names" : "tenants"} differ. Verify the intended deployment context.`
    : comparable ? "The last checked Azure CLI and azd accounts and observed tenants match; "
      + "deployment permissions are not verified."
      : "Check Azure and azd to compare their accounts and tenants.";
}
function restoreConnectionObservation(service) {
  let saved;
  try {
    saved = sessionStorage.getItem(`fbcbuilder-connection-${service}`);
  } catch (value) {
    if (!["SecurityError", "QuotaExceededError"].includes(value.name)) throw value;
    $("connection-support").textContent = "Connection results cannot be saved for this tab; check again after a reload.";
    return;
  }
  if (saved === null) return;
  let observation;
  try { observation = JSON.parse(saved); }
  catch (value) {
    if (!(value instanceof SyntaxError)) throw value;
    $(`connection-${service}-status`).textContent = "Saved connection result is invalid; check again.";
    return;
  }
  if (!observation || !["connected", "failed"].includes(observation.state)
      || typeof observation.checkedAt !== "string" || !Number.isFinite(Date.parse(observation.checkedAt))
      || (observation.state === "connected" && (typeof observation.account !== "string"
        || !observation.account.trim() || observation.account.length > 300
        || (azdConnectionsSupported && ["azure", "azd"].includes(service) && (typeof observation.tenantId !== "string"
          || !observation.tenantId.trim() || observation.tenantId.length > 300))
        || (service === "azure" && (typeof observation.subscription !== "string"
          || !observation.subscription.trim() || observation.subscription.length > 300))))) {
    $(`connection-${service}-status`).textContent = "Saved connection result is invalid; check again.";
    return;
  }
  drawConnectionObservation(service, observation);
}
async function connectionAction(service, action) {
  const check = $(`connection-${service}-check`);
  const chat = $(`connection-${service}-chat`);
  const diagnose = $(`connection-${service}-diagnose`);
  const status = $(`connection-${service}-status`);
  const indicator = $(`connection-${service}-indicator`);
  const label = { azure: "Azure", azd: "azd", github: "GitHub" }[service];
  if (check.disabled || chat.disabled) return;
  const resetsAzd = service === "azure" && action === "chat" && azdConnectionsSupported;
  const azdCheck = $("connection-azd-check");
  const azdChat = $("connection-azd-chat");
  const azdDiagnose = $("connection-azd-diagnose");
  if (resetsAzd && (azdCheck.disabled || azdChat.disabled)) {
    status.textContent = "Wait for the azd action to finish before opening Azure sign-in.";
    return;
  }
  check.disabled = true;
  chat.disabled = true;
  diagnose.disabled = true;
  indicator.dataset.state = "unknown";
  indicator.textContent = "?";
  indicator.setAttribute("aria-label", `${label}: not checked`);
  status.textContent = action === "check" ? "Checking the local CLI account..." : "Opening VS Code...";
  try {
    saveConnectionObservation(service, null);
    if (action === "chat" && connectionDiagnosticsSupported) clearConnectionDiagnostics(service);
    connectionObservations.delete(service);
    updateConnectionMatch();
    if (resetsAzd) {
      azdCheck.disabled = true;
      azdChat.disabled = true;
      azdDiagnose.disabled = true;
      saveConnectionObservation("azd", null);
      if (connectionDiagnosticsSupported) clearConnectionDiagnostics("azd");
      connectionObservations.delete("azd");
      updateConnectionMatch();
      $("connection-azd-indicator").dataset.state = "unknown";
      $("connection-azd-indicator").textContent = "?";
      $("connection-azd-indicator").setAttribute("aria-label", "azd: not checked");
      $("connection-azd-status").textContent = "Azure sign-in may change azd. Check again afterward.";
    }
    const result = await api(`/api/connections/${action}`, { service });
    if (action === "check") {
      if (typeof result.account !== "string" || !result.account.trim()
          || (azdConnectionsSupported && ["azure", "azd"].includes(service)
            && (typeof result.tenantId !== "string" || !result.tenantId.trim()))
          || (service === "azure" && (typeof result.subscription !== "string" || !result.subscription.trim()))) {
        throw new Error("The connection check did not return valid account and tenant information.");
      }
      const observation = { state: "connected", checkedAt: new Date().toISOString(), account: result.account,
        ...(typeof result.tenantId === "string" ? { tenantId: result.tenantId } : {}),
        ...(service === "azure" ? { subscription: result.subscription } : {}) };
      drawConnectionObservation(service, observation);
      saveConnectionObservation(service, observation);
    } else status.textContent = result.message;
  } catch (value) {
    if (action === "check") {
      indicator.dataset.state = "failed";
      indicator.textContent = "!";
      indicator.setAttribute("aria-label", `${label}: last connection check failed`);
      saveConnectionObservation(service, { state: "failed", checkedAt: new Date().toISOString() });
    }
    status.textContent = action === "chat"
      ? `Sign-in chat could not be confirmed: ${value.message} Check VS Code before retrying.`
      : `Connection check failed: ${value.message}`;
  } finally {
    check.disabled = false;
    chat.disabled = false;
    diagnose.disabled = !connectionDiagnosticsSupported;
    if (resetsAzd) {
      azdCheck.disabled = false;
      azdChat.disabled = false;
      azdDiagnose.disabled = !connectionDiagnosticsSupported;
    }
  }
}
function setSystemStatus(text) {
  $("system-status").textContent = text;
  $("system-nav-status").textContent = text;
  $("deployment-system-tools").textContent = systemReport
    ? `Shared tool checks: ${systemReport.ready ? "passed" : "need attention"} (${systemReport.checkedAtUtc}).`
    : `Shared tool checks: ${["Check failed", "Needs attention"].includes(text) ? "check failed; see System" : "not checked"}.`;
  $("deployment-system-identity").textContent = !systemIdentity ? "Shared Azure sign-in check: not checked."
    : systemIdentity.status === "ready" ? `Shared Azure sign-in check: passed (${systemIdentity.checkedAtUtc}).`
    : "Shared Azure sign-in check: needs attention; see System.";
}
function updateSystemReadiness() {
  setSystemStatus(systemReport?.ready === false || systemIdentity?.status === "failed" ? "Needs attention"
    : !systemReport ? "Not checked"
    : systemIdentity?.status !== "ready" ? "Sign-in not checked" : "Ready");
}
function drawIdentity(value) {
  systemIdentity = value;
  $("system-identity-status").textContent = !value ? "Azure CLI / azd sign-in not checked."
    : value.status !== "ready" ? `Sign-in needs attention: ${value.reason}`
    : `Verified ${value.checkedAtUtc}: ${value.identity.scope.account}; tenant ${value.identity.scope.tenantId}; `
      + `subscription ${value.identity.scope.subscriptionId}. Azure CLI and azd match. No IDs need to be typed.`;
  updateSystemReadiness();
}
function drawSystem(value) {
  const checks = value.report?.checks || value.checks;
  systemReport = value.report;
  $("system-summary").textContent = !value.report ? "Workspace-wide toolchain has not been checked."
    : `${checks.filter((entry) => entry.ok).length}/${checks.length} checks passed. `
      + `Last checked: ${value.report.checkedAtUtc}. Shared by all scenarios; recheck after tool/environment changes.`;
  $("system-checks").replaceChildren(...checks.map((entry) => {
    const li = document.createElement("li");
    li.className = entry.ok === true ? "passed" : entry.ok === false ? "failed" : "";
    const name = document.createElement("strong");
    name.textContent = `${entry.ok === true ? "Passed" : entry.ok === false ? "Needs attention" : "Not checked"}: ${entry.name}`;
    li.append(name);
    for (const text of [entry.detail, entry.fix]) {
      if (!text) continue;
      const detail = document.createElement("small");
      detail.textContent = text;
      li.append(detail);
    }
    const stages = entry.stages || Object.entries(value.plan.stages)
      .filter(([, tools]) => tools.includes(entry.id)).map(([stage]) => stage);
    if (stages.length) {
      const affected = document.createElement("small");
      affected.textContent = `Used by: ${stages.join(", ")}`;
      li.append(affected);
    }
    return li;
  }));
  drawIdentity(value.identity);
}
async function loadSystemPlan() {
  setSystemStatus("Not checked");
  $("system-summary").textContent = "Loading the workspace-wide checklist...";
  $("system-checks").replaceChildren();
  try {
    const value = await api("/api/prerequisites/plan", {});
    drawSystem(value);
  } catch (value) {
    systemReport = null;
    setSystemStatus("Needs attention");
    $("system-summary").textContent = value.message;
    throw value;
  }
}
async function runSystemCheck(identityOnly = false) {
  if (systemBusy || !$("system-consent").checked) return;
  systemBusy = true;
  systemButtons();
  $("error").hidden = true;
  try {
    if (identityOnly) {
      $("system-identity-status").textContent = "Checking existing Azure CLI / azd sign-in...";
      drawIdentity(await api("/api/system/identity", { toolConsent: true }));
    } else {
      setSystemStatus("Checking");
      $("system-summary").textContent = "Checking tools, Python packages, PNG rendering and feed connectivity...";
      await api("/api/prerequisites/check", { toolConsent: true });
      await loadSystemPlan();
    }
  } catch (value) {
    if (identityOnly) drawIdentity({ status: "failed", reason: value.message });
    else {
      systemReport = null;
      setSystemStatus("Check failed");
      $("system-summary").textContent = value.message;
    }
    error(value);
  } finally { systemBusy = false; systemButtons(); }
}
let testPreview = null;
let testBusy = false;
let testSupported = false;
let testPublicationChatSupported = false;
let testVersion = 0;
let testPublicationId = "";
let testPolling = false;
let testPublicationRestored = false;
let testPublicationStatusReceived = false;

const activeViewKey = "fbcbuilder-active-view";
const activeScenarioKey = "fbcbuilder-active-scenario";
const testPublicationKey = "fbcbuilder-test-publication";
const testPublicationPendingKey = "fbcbuilder-test-publication-pending";

function readActiveStorage(key) {
  try { return localStorage.getItem(key); }
  catch (value) {
    if (!["SecurityError", "QuotaExceededError"].includes(value.name)) throw value;
    return null;
  }
}
function writeActiveStorage(key, value) {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch (value) {
    if (!["SecurityError", "QuotaExceededError"].includes(value.name)) throw value;
  }
}

function testControls() {
  const scenario = $("test-kind").value === "scenario";
  const workflowScenario = scenario && testPreview?.mode !== "test" && workflowManaged(scenarios.find((item) =>
    item.projectSlug === $("test-scenario").value));
  $("test-source-label").hidden = scenario;
  $("test-scenario-label").hidden = !scenario;
  $("test-destination-form").hidden = workflowScenario;
  $("test-workflow-publication").hidden = !workflowScenario;
  const https = $("test-kind").value === "https";
  $("test-source-caption").textContent = https ? "Public GitHub repository or HTTPS ZIP URL" : "Local folder path";
  $("test-source").placeholder = https ? "https://github.com/owner/repository" : "C:\\path\\to\\Skillable Repository";
  $("test-preview").disabled = testBusy || !testSupported || (scenario && !$("test-scenario").value);
  $("test-fixture").disabled = testBusy || !testSupported;
  $("test-publish").disabled = workflowScenario || testBusy || !testSupported
    || !testPreview?.eligible || !$("test-reviewed").checked
    || ["test-account", "test-owner", "test-repository", "test-branch"].some((id) => !$(id).value.trim());
}
function invalidateTestPreview() {
  testVersion++;
  testPreview = null;
  $("test-results").hidden = true;
  $("test-status").textContent = "Source changed. Preview the package again.";
  testControls();
}
function testList(id, entries, render = (entry) => entry) {
  $(id).replaceChildren(...entries.map((entry) => {
    const item = document.createElement("li");
    item.textContent = render(entry);
    return item;
  }));
}
function testFileTree(files) {
  const root = new Map();
  for (const file of files) {
    const parts = file.split("/");
    let folder = root;
    for (const name of parts.slice(0, -1)) {
      if (!folder.has(name)) folder.set(name, new Map());
      folder = folder.get(name);
    }
    folder.set(parts[parts.length - 1], null);
  }
  function render(folder) {
    return [...folder].map(([name, children]) => {
      const item = document.createElement("li");
      if (children === null) {
        item.textContent = name;
      } else {
        const details = document.createElement("details");
        const summary = document.createElement("summary");
        const list = document.createElement("ul");
        summary.textContent = name;
        list.append(...render(children));
        details.append(summary, list);
        item.append(details);
      }
      return item;
    });
  }
  $("test-files").replaceChildren(...render(root));
  $("test-file-details").open = true;
}
async function previewTestPackage(fixture = false) {
  if (testBusy || !testSupported) return;
  const version = ++testVersion;
  testPreview = null;
  testBusy = true;
  $("test-results").hidden = true;
  $("test-status").textContent = "Inspecting the selected package...";
  $("test-status").dataset.status = "running";
  testControls();
  try {
    const kind = fixture ? "fixture" : $("test-kind").value;
    const result = await api("/api/test-preview", { kind, source: $("test-source").value.trim(),
      projectSlug: $("test-scenario").value });
    if (version !== testVersion) return;
    testPreview = result;
    $("test-results").hidden = false;
    $("test-summary").textContent = `${result.files.length} files, ${result.resources.length} listed ARM resources. `
      + (result.eligible ? "No blocking static checks found." : "Blocking checks require attention.");
    testList("test-errors", result.errors, (message) => `Blocked: ${message}`);
    testList("test-warnings", result.warnings, (message) => `Warning: ${
      message === "Static checks do not prove Azure deployment, initialization, application behavior or Skillable import."
        ? "Static checks do not prove deployment, initialization, application behavior or Skillable import."
        : message}`);
    testList("test-resources", result.resources, (entry) => `${entry.audience}: ${entry.type} - ${entry.name}`);
    testFileTree(result.files);
    $("test-status").textContent = fixture || result.mode === "test"
      ? "Test data previewed. Any URL above is not being used." : "Package previewed.";
  } catch (value) {
    if (version === testVersion) $("test-status").textContent = `Preview failed: ${value.message}`;
  } finally {
    if (version === testVersion) $("test-status").dataset.status = "";
    testBusy = false;
    testControls();
  }
}
async function openTestPublication() {
  if (testBusy || $("test-publish").disabled) return;
  testBusy = true;
  testPublicationId = "";
  testPublicationRestored = false;
  testPublicationStatusReceived = false;
  $("test-publication-details").hidden = false;
  $("test-publication-details").open = true;
  $("test-publication-heading").textContent = "Publication review";
  $("test-publication-chat").hidden = true;
  $("test-publication-chat-status").textContent = "";
  clearTestDeviceCode();
  writeActiveStorage(testPublicationPendingKey, "true");
  writeActiveStorage(activeViewKey, "test");
  $("test-publication-active").hidden = false;
  $("test-publication-active").textContent =
    "Publication review active. Finish the review and confirmation in VS Code.";
  $("test-publication-status").textContent = "Opening the VS Code publication review...";
  $("test-publication-status").dataset.status = "running";
  $("test-publication-url").hidden = true;
  testControls();
  try {
    const result = await api("/api/test-publication", {
      previewId: testPreview.previewId, account: $("test-account").value.trim(), owner: $("test-owner").value.trim(),
      repository: $("test-repository").value.trim(), branch: $("test-branch").value.trim(),
      destination: $("test-destination").value, reviewed: $("test-reviewed").checked,
    });
    testPublicationId = result.publicationId;
    $("test-publication-chat").hidden = false;
    writeActiveStorage(testPublicationKey, testPublicationId);
    writeActiveStorage(testPublicationPendingKey, null);
    writeActiveStorage(activeViewKey, "test");
    navigate("test");
    $("test-publication-status").textContent = "Review opened in VS Code. Publication is not yet confirmed.";
    await refreshTestPublication();
  } catch (value) {
    testPublicationId = "";
    writeActiveStorage(testPublicationKey, null);
    writeActiveStorage(testPublicationPendingKey, null);
    $("test-publication-active").hidden = true;
    $("test-publication-status").textContent = `Review could not be confirmed: ${value.message} `
      + "Check the agent chat before retrying.";
    $("test-publication-status").dataset.status = "";
  } finally {
    testBusy = false;
    testControls();
  }
}
async function refreshTestPublication() {
  if (!testPublicationId || testPolling) return;
  const id = testPublicationId;
  testPolling = true;
  try {
    const result = await api(`/api/test-publication-status?id=${encodeURIComponent(id)}`);
    if (id !== testPublicationId) return;
    const source = result.publicationSource;
    const sourceLabel = source?.kind === "scenario" && source.projectSlug
      ? `Scenario: ${source.projectSlug}`
      : ({ fixture: "Test data", https: "Public repository or ZIP", local: "Local repository" }[source?.kind]
        || "Source not recorded");
    $("test-publication-heading").textContent = `Publication review - ${sourceLabel}`;
    if (!testPublicationStatusReceived && testPublicationRestored && result.status === "completed") {
      $("test-publication-details").open = false;
    }
    testPublicationStatusReceived = true;
    $("test-publication-status").textContent = `Agent report: ${result.summary}`;
    $("test-publication-status").dataset.status = result.status === "running" ? "running" : "";
    if (result.deviceCode) {
      if ($("test-device-code").textContent !== result.deviceCode) $("test-device-copy-status").textContent = "";
      $("test-device-code").textContent = result.deviceCode;
      $("test-device-login").hidden = false;
    } else {
      clearTestDeviceCode();
    }
    if (result.status === "waiting_for_user") {
      $("test-publication-active").hidden = false;
      $("test-publication-active").textContent = result.deviceCode
        ? "Complete GitHub sign-in using the code below. Publication still requires review and approval in chat."
        : "Your response is needed in the existing chat. Review the agent report and approve publication there.";
    } else if (result.status === "completed") {
      $("test-publication-active").hidden = false;
      $("test-publication-active").textContent = "Publication completed and independently verified in GitHub.";
    } else if (result.status === "failed") {
      $("test-publication-active").hidden = false;
      $("test-publication-active").textContent =
        "Publication review failed or stopped. Check the VS Code report before retrying.";
    } else {
      $("test-publication-active").hidden = false;
      if (!$("test-publication-active").textContent.startsWith("Restored publication review.")) {
        $("test-publication-active").textContent =
          "Publication review active. Continue in VS Code.";
      }
    }
    $("test-publication-url").hidden = !result.url;
    if (result.url) $("test-publication-url").href = result.url;
  } catch (value) {
    if (id === testPublicationId) {
      clearTestDeviceCode();
      $("test-publication-status").textContent = `Status unavailable: ${value.message}`;
      $("test-publication-status").dataset.status = "";
    }
  } finally { testPolling = false; }
}
function clearTestDeviceCode() {
  $("test-device-login").hidden = true;
  $("test-device-code").textContent = "";
  $("test-device-copy-status").textContent = "";
}
async function copyTestDeviceCode() {
  const code = $("test-device-code").textContent;
  if (!code || $("test-device-login").hidden) return;
  try {
    if (!navigator.clipboard?.writeText) throw new Error("Clipboard access is unavailable.");
    await navigator.clipboard.writeText(code);
    if (code === $("test-device-code").textContent) $("test-device-copy-status").textContent = "Code copied.";
  } catch (value) {
    if (code === $("test-device-code").textContent) {
      $("test-device-copy-status").textContent = "Could not copy the code. Select and copy it manually.";
    }
  }
}
async function openTestPublicationChat() {
  if (!testPublicationId) return;
  if (!testPublicationChatSupported) {
    $("test-publication-chat-status").textContent =
      "Restart the portal and activate FBC Builder Scenario Chat 0.4.1 to open the existing publication chat.";
    return;
  }
  $("test-publication-chat").disabled = true;
  $("test-publication-chat-status").textContent = "Opening the existing publication chat...";
  try {
    const result = await api("/api/test-publication-open", { publicationId: testPublicationId });
    $("test-publication-chat-status").textContent = result.message;
  } catch (value) {
    $("test-publication-chat-status").textContent = `Could not open the publication chat: ${value.message}`;
  } finally { $("test-publication-chat").disabled = false; }
}
async function loadReuseSources() {
  const sources = await api("/api/reuse-sources");
  if (sources.errors.length) {
    $("import-source-status").textContent = `Some sources could not be read: ${
      sources.errors.map((entry) => `${entry.id}: ${entry.error}`).join("; ")}`;
  }
  $("import-source").replaceChildren(new Option("Build fresh", ""), ...sources.scenarios.map((entry) => {
    const option = new Option(`${entry.title} (${entry.id}) - ${entry.metadataStatus}`, entry.id);
    option.disabled = !entry.available;
    return option;
  }));
}
let importNameAutofilled = false;

function importIdentifier() {
  return $("import-name").value.trim().toLowerCase().replace(/\s+/g, "-");
}
function validImportIdentifier(slug) {
  return slug.length <= 40 && /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug);
}
function updateImportIdentifier() {
  const slug = importIdentifier();
  $("import-identifier").textContent = !slug ? "Identifier: enter a scenario name."
    : validImportIdentifier(slug) ? `Identifier: ${slug}`
      : `Invalid identifier: ${slug}. Use letters, numbers, spaces and single hyphens; maximum 40 characters.`;
}
function prefillImportName(name) {
  if (importNameAutofilled) $("import-name").value = "";
  if (!$("import-name").value && validImportIdentifier(name)) {
    $("import-name").value = name;
    importNameAutofilled = true;
  } else {
    importNameAutofilled = false;
  }
  updateImportIdentifier();
}
function readInputFile(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      try { resolve(reader.result.split(",", 2)[1]); } catch (value) { reject(value); }
    };
    reader.onerror = () => reject(new Error(`Cannot read ${file.name}.`));
    reader.readAsDataURL(file);
  });
}
async function importInputs() {
  orphanWorkspace = null;
  $("import-orphan-review").hidden = true;
  if (!importSupported) throw new Error("Restart the portal runtime before importing inputs.");
  const zip = [...$("import-zip").files];
  const folder = [...$("import-folder").files];
  if (zip.length && folder.length) throw new Error("Choose either one ZIP or one folder, not both.");
  if ($("import-source").value
      && (!importSource || importSource.scenarioId !== $("import-source").value)) {
    throw new Error("Review the selected source before importing or adapting.");
  }
  if (!zip.length && !folder.length) throw new Error("Choose a ZIP archive or input folder.");
  const projectSlug = importIdentifier();
  if (!validImportIdentifier(projectSlug)) {
    throw new Error("Enter a scenario name that produces a valid identifier of at most 40 characters.");
  }
  const files = zip.length ? zip : folder;
  if (files.length > 1000) {
    throw new Error("Input exceeds the 1000-file limit.");
  }
  $("import-status").textContent = "Preparing files for import...";
  const name = zip.length ? zip[0].name : folder[0].webkitRelativePath.split("/")[0];
  let result;
  try {
    const payload = zip.length
      ? { kind: "zip", name, projectSlug, content: await readInputFile(zip[0]) }
      : { kind: "folder", name, projectSlug, files: await Promise.all(folder.map(async (file) => ({
        path: file.webkitRelativePath, content: await readInputFile(file),
      }))) };
    if ($("import-source").value) {
      payload.reuseSource = importSource;
    }
    if ($("hack-type").value) payload.hackType = $("hack-type").value;
    if (payload.hackType === "m365-copilot") {
      payload.m365Options = ["agents", "cowork"].filter((id) => $(`m365-option-${id}`).checked);
    }
    $("import-status").textContent = "Importing files...";
    result = await api("/api/import", payload);
  } catch (value) {
    $("import-status").textContent = "Import could not be confirmed. Check the error and scenario list before retrying.";
    if (value.orphanWorkspace?.projectSlug && value.orphanWorkspace?.path && value.orphanWorkspace?.identity) {
      orphanWorkspace = value.orphanWorkspace;
      $("import-orphan-review").hidden = false;
    }
    throw value;
  }
  $("import-status").textContent = "Imported. Opening the scenario chat...";
  navigate("build");
  await refresh();
  await select(result.projectSlug);
  try {
    await handoff(result.intakeMode === "scope" ? "scoping" : "scenario");
    if (result.intakeWarnings?.length) {
      error(new Error(`Imported with metadata needing review: ${result.intakeWarnings.join(" ")}`));
    }
  } catch (value) {
    error(value);
  }
}
function openOrphanDialog() {
  if (!orphanWorkspace || busy) return;
  $("orphan-name").textContent = orphanWorkspace.projectSlug;
  $("orphan-path").textContent = orphanWorkspace.path;
  $("orphan-confirmation").value = "";
  $("orphan-reviewed").checked = false;
  $("orphan-stopped").checked = false;
  $("orphan-error").hidden = true;
  updateOrphanConfirmation();
  $("orphan-dialog").showModal();
  $("orphan-confirmation").focus();
}
function updateOrphanConfirmation() {
  $("orphan-confirm").disabled = busy || !orphanWorkspace
    || $("orphan-confirmation").value !== orphanWorkspace.projectSlug
    || !$("orphan-reviewed").checked || !$("orphan-stopped").checked;
}
async function deleteOrphanWorkspace() {
  if (busy || !orphanWorkspace || $("orphan-confirm").disabled) return;
  busy = true;
  updateOrphanConfirmation();
  $("orphan-error").hidden = true;
  try {
    await api("/api/scenarios/delete-orphan", {
      projectSlug: orphanWorkspace.projectSlug, confirmation: $("orphan-confirmation").value,
      expectedIdentity: orphanWorkspace.identity, reviewedFolder: true, workStopped: true,
    });
    orphanWorkspace = null;
    $("orphan-dialog").close();
    $("import-orphan-review").hidden = true;
    $("import-error").hidden = true;
    $("import-status").textContent = "Folder removed. You can retry the import.";
  } catch (value) {
    $("orphan-error").textContent = value.message;
    $("orphan-error").hidden = false;
  } finally {
    busy = false;
    updateOrphanConfirmation();
  }
}
function renderMatches(host, matches, isCurrent, target) {
  host.replaceChildren();
  for (const match of matches) {
    const card = document.createElement("article");
    card.className = "reuse-match";
    const heading = document.createElement("h4");
    heading.textContent = match.title;
    const label = document.createElement("p");
    label.className = "muted";
    label.textContent = `${match.fit} / ${match.available ? "Local files available" : "Inspiration only"} / `
      + `${match.metadataStatus} / profile ${match.profileState}`;
    const summary = document.createElement("p");
    summary.textContent = match.summary;
    const reasons = document.createElement("p");
    reasons.textContent = `Why it surfaced: ${match.reasons.join("; ")}.`;
    const differences = document.createElement("ul");
    for (const text of match.concerns) {
      const item = document.createElement("li");
      item.textContent = text;
      differences.append(item);
    }
    const evidence = document.createElement("p");
    evidence.className = "muted";
    evidence.textContent = Object.entries(match.evidence || {}).flatMap(([feature, refs]) =>
      refs.map((ref) => `${feature}: ${ref.path}:${ref.line} (${ref.basis}, not runtime proof)`)).join("; ");
    const review = document.createElement("button");
    review.type = "button";
    review.className = "secondary";
    review.textContent = match.available ? "Review match" : "Reference files unavailable";
    review.disabled = !match.available;
    const preview = document.createElement("div");
    preview.hidden = true;
    review.addEventListener("click", () => action(async () => {
      if (!isCurrent()) throw new Error("The target idea changed. Review the current suggestions instead.");
      const source = await api(`/api/reuse-source?project=${encodeURIComponent(match.scenarioId)}`);
      if (!isCurrent()) return;
      if (source.manifestDigest !== match.manifestDigest) {
        throw new Error("Source metadata changed. Refresh the page or edit the idea to compare current starting points.");
      }
      const brief = document.createElement("article");
      brief.className = "markdown";
      renderMarkdown(brief, source.brief);
      const use = document.createElement("button");
      use.type = "button";
      use.textContent = "Use as starting point";
      use.addEventListener("click", () => action(async () => {
        if (!isCurrent()) throw new Error("The target brief changed. Compare the current catalog matches again.");
        const snapshot = { scenarioId: source.scenarioId, manifestDigest: source.manifestDigest,
          artifactsDigest: source.artifactsDigest };
        await api("/api/reuse-selection", { ...target, reuseSource: snapshot });
        briefMatchMessage = "";
        await refresh();
      }));
      preview.replaceChildren(brief, use);
      preview.hidden = false;
    }));
    card.append(heading, label, summary, reasons, differences, evidence, review, preview);
    host.append(card);
  }
}
async function compareBriefMatches() {
  const item = scenarios.find((entry) => entry.projectSlug === selected);
  const target = { projectSlug: selected, fingerprint: item?.scoping?.fingerprint };
  const isCurrent = () => selected === target.projectSlug && scenarios.find((entry) =>
    entry.projectSlug === selected)?.scoping?.fingerprint === target.fingerprint;
  const result = await api("/api/reuse-recommendations", { ...target, fromBrief: true });
  if (!isCurrent()) return;
  let matches = result.matches;
  let sourceError = "";
  const activeSource = item.scoping?.reuseSelection ? item.scoping.reuseSelection.source : item.reuseSource;
  if (item.scoping?.blockedReuseRecovery && activeSource
      && !matches.some((match) => match.scenarioId === activeSource.scenarioId)) {
    try {
      const source = await api(`/api/reuse-source?project=${encodeURIComponent(activeSource.scenarioId)}`);
      if (!isCurrent()) return;
      matches = [{ scenarioId: source.scenarioId, title: source.title,
        summary: "Previously selected source. Review its current content before selecting it again.",
        available: true, manifestDigest: source.manifestDigest, metadataStatus: source.metadataStatus,
        profileState: "not assessed", fit: "Previous starting point",
        reasons: ["Previously selected for this scenario"], concerns: [], evidence: {} }, ...matches];
    } catch (value) {
      if (!isCurrent()) return;
      sourceError = `The previous source is unavailable: ${value.message} Choose another source or build fresh. `;
    }
  }
  briefMatchMessage = sourceError + (result.errors.length
    ? `Some catalog metadata could not be read: ${result.errors.map((entry) => entry.error).join("; ")}`
    : matches.length ? "Review a source before selecting. A selection requests a revised brief, not a build."
      : "No useful catalog match found. Continue with the original idea.");
  $("brief-reuse-status").textContent = briefMatchMessage;
  renderMatches($("brief-reuse-cards"), matches, isCurrent, target);
}
async function initialize() {
  const catalog = await api("/api/catalog");
  if (catalog.portalMode !== "visualizer") throw new Error("Restart the old portal to load visualization-only mode.");
  hackTypes = catalog.hackTypes || [];
  for (const type of hackTypes) {
    const option = new Option(type.enabled ? type.name : `${type.name} (not available yet)`, type.id);
    option.disabled = !type.enabled;
    $("hack-type").append(option);
  }
  $("hack-type").addEventListener("change", () => {
    $("m365-options").hidden = $("hack-type").value !== "m365-copilot";
    renderBanner();
  });
  if (!Number.isInteger(catalog.backendEngineVersion) || catalog.backendEngineVersion < 20) {
    throw new Error("Restart the portal and refresh to enable starting from an existing scenario.");
  }
  if (catalog.backendEngineVersion >= 53) listenForPortalRefresh();
  importSupported = catalog.backendEngineVersion >= 50;
  const connectionsSupported = catalog.backendEngineVersion >= 51;
  azdConnectionsSupported = catalog.backendEngineVersion >= 54;
  connectionDiagnosticsSupported = catalog.backendEngineVersion >= 55;
  for (const service of ["azure", "azd", "github"]) {
    const supported = service === "azd" ? azdConnectionsSupported : connectionsSupported;
    if (supported) restoreConnectionObservation(service);
    for (const action of ["check", "chat"]) {
      const button = $(`connection-${service}-${action}`);
      button.disabled = !supported;
      button.addEventListener("click", () => { void connectionAction(service, action); });
    }
    const diagnose = $(`connection-${service}-diagnose`);
    diagnose.disabled = !connectionDiagnosticsSupported;
    if (connectionDiagnosticsSupported) restoreConnectionDiagnostics(service);
    diagnose.addEventListener("click", () => { void diagnoseConnection(service); });
  }
  if (!connectionsSupported) $("connection-support").textContent = "Restart the portal to enable connection checks.";
  else if (!azdConnectionsSupported) $("connection-support").textContent = "Restart the portal to enable the azd check.";
  else if (!connectionDiagnosticsSupported) $("connection-support").textContent = "Restart the portal to enable diagnostics.";
  suitabilitySupported = catalog.backendEngineVersion >= 27;
  deleteSupported = catalog.backendEngineVersion >= 28;
  recoverySupported = catalog.backendEngineVersion >= 29;
  chatActivitySupported = catalog.backendEngineVersion >= 38;
  reportDetailsSupported = catalog.backendEngineVersion >= 39;
  testSupported = catalog.backendEngineVersion >= 31;
  testPublicationChatSupported = catalog.backendEngineVersion >= 32;
  deploymentSummarySupported = catalog.backendEngineVersion >= 34;
  readinessDecisionSupported = catalog.backendEngineVersion >= 35;
  deploymentDecisionSupported = catalog.backendEngineVersion >= 43;
  milestoneActionsSupported = catalog.backendEngineVersion >= 36;
  milestonePrerequisitesSupported = catalog.backendEngineVersion >= 44;
  if (!testSupported) $("test-status").textContent = "Restart the portal runtime to enable Skillable Deploy.";
  $("import-submit").disabled = !importSupported;
  if (!importSupported) $("import-status").textContent = "Restart the portal runtime to enable input import.";
  reuseDiscoveryEnabled = catalog.backendEngineVersion >= 22;
  $("brief-reuse-compare").addEventListener("click", () => action(compareBriefMatches));
  $("brief-reuse-clear").addEventListener("click", () => action(async () => {
    const item = scenarios.find((entry) => entry.projectSlug === selected);
    await api("/api/reuse-selection", { projectSlug: selected, fingerprint: item?.scoping?.fingerprint, reuseSource: null });
    briefMatchMessage = "";
    await refresh();
  }));
  await loadReuseSources().catch((value) => {
    $("import-source-status").textContent = `Cannot load sources: ${value.message}. Reload the page to retry.`;
    error(value);
  });
  $("import-source").addEventListener("change", () => {
    importSource = null;
    $("import-source-brief").replaceChildren();
    $("import-source-status").textContent = $("import-source").value
      ? "Review the selected source before importing or adapting." : "";
  });
  $("import-preview").addEventListener("click", () => action(async () => {
    const id = $("import-source").value;
    if (!id) throw new Error("Choose a source scenario to review.");
    const source = await api(`/api/reuse-source?project=${encodeURIComponent(id)}`);
    if ($("import-source").value !== id) throw new Error("Source selection changed. Review the current source.");
    importSource = { scenarioId: source.scenarioId, manifestDigest: source.manifestDigest,
      artifactsDigest: source.artifactsDigest };
    renderMarkdown($("import-source-brief"), source.brief);
    $("import-source-status").textContent = `Reviewed ${source.title}. Source files remain unchanged.`;
  }));
  $("import-form").addEventListener("submit", (event) => {
    event.preventDefault();
    void action(importInputs, false, "import-error");
  });
  $("import-name").addEventListener("input", () => {
    importNameAutofilled = false;
    updateImportIdentifier();
  });
  $("import-orphan-review").addEventListener("click", openOrphanDialog);
  $("orphan-confirmation").addEventListener("input", updateOrphanConfirmation);
  $("orphan-reviewed").addEventListener("change", updateOrphanConfirmation);
  $("orphan-stopped").addEventListener("change", updateOrphanConfirmation);
  $("orphan-confirm").addEventListener("click", () => { void deleteOrphanWorkspace(); });
  $("orphan-cancel").addEventListener("click", () => $("orphan-dialog").close());
  $("import-zip").addEventListener("change", () => {
    if ($("import-zip").files.length) $("import-folder").value = "";
    const name = $("import-zip").files[0]?.name || "";
    prefillImportName(name.replace(/\.zip$/i, ""));
    orphanWorkspace = null;
    $("import-orphan-review").hidden = true;
    $("import-error").hidden = true;
  });
  $("import-folder").addEventListener("change", () => {
    if ($("import-folder").files.length) $("import-zip").value = "";
    prefillImportName($("import-folder").files[0]?.webkitRelativePath.split("/")[0] || "");
    orphanWorkspace = null;
    $("import-orphan-review").hidden = true;
    $("import-error").hidden = true;
  });
  $("system-consent").addEventListener("change", systemButtons);
  $("system-check").addEventListener("click", () => runSystemCheck());
  $("system-identity").addEventListener("click", () => runSystemCheck(true));
  for (const id of ["test-kind", "test-source", "test-scenario"]) {
    $(id).addEventListener(id === "test-source" ? "input" : "change", () => {
      invalidateTestPreview();
      if (id === "test-source") return;
      const slug = $("test-kind").value === "scenario" ? $("test-scenario").value : "";
      if (slug && slug !== selected) void action(() => select(slug));
      else updateSelectionVisibility();
    });
  }
  for (const id of ["test-account", "test-owner", "test-repository", "test-branch", "test-destination", "test-reviewed"]) {
    $(id).addEventListener(id === "test-destination" || id === "test-reviewed" ? "change" : "input", testControls);
  }
  $("test-preview").addEventListener("click", () => { void previewTestPackage(); });
  $("test-fixture").addEventListener("click", () => { void previewTestPackage(true); });
  $("test-publish").addEventListener("click", () => { void openTestPublication(); });
  $("test-publication-chat").addEventListener("click", () => { void openTestPublicationChat(); });
  $("test-device-copy").addEventListener("click", () => { void copyTestDeviceCode(); });
  testControls();
  const savedPublication = readActiveStorage(testPublicationKey);
  if (/^[a-f0-9]{32}$/.test(savedPublication || "")) {
    testPublicationId = savedPublication;
    testPublicationRestored = true;
    $("test-publication-details").hidden = false;
    $("test-publication-details").open = true;
    $("test-publication-chat").hidden = false;
    $("test-publication-active").hidden = false;
    $("test-publication-active").textContent =
      "Restored publication review. Continue the confirmation in VS Code.";
    if (!explicitStartView) navigate("test");
  } else {
    if (readActiveStorage(testPublicationPendingKey) === "true") {
      $("test-publication-details").hidden = false;
      $("test-publication-details").open = true;
      $("test-publication-active").hidden = false;
      $("test-publication-active").textContent =
        "Restored an in-progress publication handoff. Continue in VS Code and wait for the review report.";
      if (!explicitStartView) navigate("test");
    }
    const savedView = readActiveStorage(activeViewKey);
    if (!explicitStartView && readActiveStorage(testPublicationPendingKey) !== "true"
        && views.includes(savedView)) navigate(savedView);
  }
  const savedScenario = readActiveStorage(activeScenarioKey);
  if (savedScenario) {
    void refresh().then(async () => {
      if (scenarios.some((item) => item.projectSlug === savedScenario)) await select(savedScenario);
    }).catch(error);
  }
  void refreshTestPublication();
  $("open-agent").addEventListener("click", () => action(openScenarioChat));
  $("check-chat-status").addEventListener("click", () => action(() => reopenChat("scenario")));
  $("workflow-open-chat").addEventListener("click", () => action(() => reopenChat("scenario")));
  $("workflow-current-stage").addEventListener("click", () => {
    const stage = Array.from($("workflow-tasks").children)
      .find(task => task.dataset.taskId === $("workflow-current-stage").dataset.stageId);
    if (!stage) return;
    $("workflow-task-board").open = true;
    stage.scrollIntoView({ behavior: "smooth", block: "start" });
  });
  $("recover-scenario").addEventListener("click", () => openRecoveryDialog());
  $("recovery-confirmation").addEventListener("input", updateRecoveryConfirmation);
  $("recovery-confirm").addEventListener("click", () => { void recoverScenario(); });
  $("recovery-cancel").addEventListener("click", () => $("recovery-dialog").close());
  $("delete-scenario").addEventListener("click", openDeleteDialog);
  $("delete-confirmation").addEventListener("input", updateDeleteConfirmation);
  $("delete-stopped").addEventListener("change", updateDeleteConfirmation);
  $("delete-confirm").addEventListener("click", () => { void deleteScenario(); });
  $("delete-cancel").addEventListener("click", () => $("delete-dialog").close());
  $("suitability-confirm").addEventListener("change", renderSuitabilityControls);
  $("suitability-approve").addEventListener("click", () => { void approveSuitability(); });
  for (const id of ["readiness-confirm", "deployment-confirm", "summary-confirm"]) {
    $(id).addEventListener("change", updateMilestoneControls);
  }
  $("approve-readiness").addEventListener("click", () => { void sendMilestoneDecision("readiness"); });
  $("prepare-readiness").addEventListener("click", () => {
    const item = scenarios.find((entry) => entry.projectSlug === selected);
    void sendMilestoneDecision("prepare-readiness", item?.progress.stage,
      $("prepare-readiness-status"), $("prepare-readiness"));
  });
  $("prepare-deployment-approval").addEventListener("click", () => { void sendMilestoneDecision("deployment"); });
  $("prepare-summary-response").addEventListener("click", () => { void sendMilestoneDecision("summary"); });
  $("conversation-input").addEventListener("input", () => {
    const scope = conversationScope();
    if (!scope) return;
    const previous = conversationDrafts.get(scope.key);
    const text = $("conversation-input").value;
    conversationDrafts.set(scope.key, previous?.text.trim() === text.trim() ? { ...previous, text }
      : { text, ...(text.trim() && previous?.deploymentReview ? { deploymentReview: previous.deploymentReview } : {}),
        ...(text.trim() && previous?.deploymentSummary ? { deploymentSummary: previous.deploymentSummary } : {}) });
    renderConversation();
  });
  $("conversation-input").addEventListener("keydown", (event) => {
    if (event.key !== "Enter" || event.shiftKey || event.isComposing || event.keyCode === 229) return;
    event.preventDefault();
    if (!$("conversation-send").disabled) void sendConversationMessage();
  });
  $("conversation-form").addEventListener("submit", (event) => {
    event.preventDefault();
    void sendConversationMessage();
  });
  const openConversation = () => action(async () => {
    const scope = conversationScope();
    if (!scope) return;
    await reopenChat(scope.phase);
    await loadConversation();
  });
  $("conversation-open").addEventListener("click", openConversation);
  $("permissions-open-chat").addEventListener("click", openConversation);
  $("handoff-permissions-open-chat").addEventListener("click", openConversation);
  $("scoping-changes").addEventListener("input", () => {
    const item = scenarios.find((entry) => entry.projectSlug === selected);
    if (item) renderScopingResponse(item);
  });
  $("scoping-modify").addEventListener("click", () => {
    const item = scenarios.find((entry) => entry.projectSlug === selected);
    if (busy || !item?.scoping?.canRespond) return;
    const response = item.scoping.response;
    if (!$("scoping-changes").value && item.scoping.responseCurrent
        && response?.decision === "changes_requested" && response.continuation?.status !== "dispatched") {
      $("scoping-changes").value = response.changes;
    }
    $("scoping-editor").hidden = false;
    $("scoping-response-error").hidden = true;
    renderScopingResponse(item);
    $("scoping-changes").focus();
    $("scoping-changes").scrollIntoView({ block: "nearest" });
  });
  $("scoping-cancel").addEventListener("click", () => {
    if (busy) return;
    $("scoping-changes").value = "";
    $("scoping-editor").hidden = true;
    $("scoping-response-error").hidden = true;
    const item = scenarios.find((entry) => entry.projectSlug === selected);
    if (item) renderScopingResponse(item);
    $("scoping-modify").focus();
  });
  $("scoping-open-chat").addEventListener("click", () => action(async () => {
    const slug = selected;
    const value = await reopenChat("scenario");
    if (selected === slug) $("scoping-chat-status").textContent = `${value.message} `
      + "The brief controls handle continuation automatically; use this chat to review progress and decisions.";
  }, true));
  $("scoping-confirm").addEventListener("click", () => action(() => respondToScoping("confirmed"), true));
  $("scoping-request-changes").addEventListener("click", () => action(() => respondToScoping("changes_requested"), true));
  $("open-package-folder").addEventListener("click", () => action(async () => {
    if (!selected) throw new Error("Select a scenario.");
    const value = await api("/api/open-package-folder", { projectSlug: selected });
    $("package-folder-status").textContent = value.message;
  }));
  $("open-composition").addEventListener("click", () => action(() => handoff("composition")));
  $("refresh").addEventListener("click", () => refresh().catch(error));
  $("active-project").addEventListener("change", () => select($("active-project").value).catch(error));
  await loadSystemPlan().catch(error);
  await refresh().catch(error);
  setInterval(() => { void refresh().catch(error); void refreshTestPublication(); }, 4000);
}
initializeNavigation();
initializeAppearance();
initialize().catch((value) => {
  if (scenarioLoadState !== "ready") setScenarioLoadState("failed");
  error(value);
});
