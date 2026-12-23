"use strict";
const $ = (id) => document.getElementById(id);
let selected = "";
let scenarios = [];
let busy = false;
let polling = false;
let scenarioGeneration = 0;
let fileSignature = "";
let selectionVersion = 0;
let reviewContext = null;
let reviewSignature = "";
let suitabilityContext = null;
let suitabilitySupported = false;
const suitabilityRequests = new Map();
let scopingDraftSlug = "";
let scopingPendingSlug = "";
let systemBusy = false;
let systemReport = null;
let systemIdentity = null;
let projectSignature = "";
let viewVersion = 0;
let reuseSource = null;
let entryMode = "new";
let reuseDiscoveryEnabled = false;
let matchTimer = null;
let matchVersion = 0;
let dismissedMatchInput = "";
let acceptedMatchTitle = "";
let briefMatchContext = "";
let briefMatchMessage = "";
let completedMatchInput = "";
let inFlightMatchInput = "";
let inFlightMatchVersion = 0;
let importSource = null;
let importSourceIntake = null;
let importSupported = false;
let adaptationSupported = false;
let deleteSupported = false;
let recoverySupported = false;
let deletionTarget = "";
let recoveryTarget = "";
let recoveryChatText = "";
let recoveryProgress = null;
let recoveryInvalidated = false;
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
let conversationKey = "";
let conversationSignature = "";
let conversationSending = "";
const views = ["create", "build", "hack", "system"];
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
    const title = { create: "intake-title", build: "build-title", hack: "hack-title-heading", system: "system-title" }[view];
    $(title).focus();
  }
}
function navigate(view) {
  location.hash = `#${view}`;
  showView(view, true);
}
function initializeNavigation() {
  showView(location.hash.slice(1));
  for (const view of views) {
    $(`nav-${view}`).addEventListener("click", (event) => {
      event.preventDefault();
      navigate(view);
    });
  }
  addEventListener("hashchange", () => showView(location.hash.slice(1), true));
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
    throw failure;
  }
  return value;
}
function error(value) { $("error").textContent = value.message; $("error").hidden = false; }
function group(item) {
  if (item.scoping?.canRespond && item.scoping.responseCurrent
      && item.scoping.response?.continuation?.status === "failed") return "Needs attention";
  if (item.scoping?.canRespond && item.scoping.responseCurrent
      && item.scoping.response?.continuation?.status === "dispatched") return "Starting";
  if (briefConfirmed(item)) return "Ready to start";
  return { running: "Building", in_progress: "Building", handed_off: "Starting",
    waiting_for_user: "Waiting for you", blocked: "Needs attention", failed: "Needs attention",
    completed: "Ready to export", approved: "Scenario approved", saved: "Ready to start" }[item.progress.status]
    || "Status unavailable";
}
function hackGroup(item) {
  if (item.actions?.canExport) return "Completed hack creation";
  if (["blocked", "failed", "waiting_for_user"].includes(item.progress.status)) return "Needs attention";
  const hackStages = (item.stages || []).filter((stage) => stage.id.startsWith("hack-"));
  const started = hackStages.some((stage) =>
    ["running", "completed", "handed_off", "blocked", "failed", "waiting_for_user"].includes(stage.status));
  if ((item.progress.stage || "").startsWith("hack-") || started) {
    if (item.composition?.status === "stale"
        && !["running", "in_progress", "handed_off"].includes(item.progress.status)) return "Needs attention";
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
  const canRespond = item.scoping?.canRespond;
  const confirmed = briefConfirmed(item);
  const editing = !$("scoping-editor").hidden;
  const draft = $("scoping-changes").value.trim();
  const response = item.scoping?.response;
  const reusePending = item.scoping?.reuseSelection && item.scoping.canConfirm === false;
  const dispatched = Boolean(item.scoping?.responseCurrent && response?.continuation?.status === "dispatched");
  const confirmationSent = confirmed && dispatched && !draft;
  const needsReview = Boolean(canRespond && !dispatched);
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
  renderMilestones(stages, "stage-history", "stage-count");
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
function updateSelectionVisibility() {
  const item = scenarios.find((entry) => entry.projectSlug === selected);
  const eligible = Boolean(item && hackEligible(item));
  const visible = Boolean(item && ($("view-hack").hidden || eligible)
    && ($("view-build").hidden || !eligible));
  $("scenario").hidden = !visible;
  const hasHackItems = scenarios.some(hackEligible);
  $("hack-empty").hidden = hasHackItems;
  $("hack-select").hidden = !hasHackItems || eligible;
  $("hack-detail").hidden = !eligible;
  $("open-agent").hidden = !visible;
  $("scenario-chat-link-status").hidden = !visible;
  renderConversation();
}

function conversationScope() {
  const item = scenarios.find((entry) => entry.projectSlug === selected);
  if (!item || (!$("view-hack").hidden && !hackEligible(item))
      || (!$("view-build").hidden && hackEligible(item))
      || ($("view-build").hidden && $("view-hack").hidden)) return null;
  const phase = $("view-hack").hidden ? "scenario" : "composition";
  return { slug: selected, phase, key: `${selected}:${phase}` };
}
function renderConversation() {
  const scope = conversationScope();
  $("conversation").hidden = !scope;
  $("editor-permissions").hidden = !scope;
  if (!scope) {
    if ($("recovery-dialog").open) updateRecoveryConfirmation();
    return;
  }
  const current = conversations.get(scope.key);
  const draft = conversationDrafts.get(scope.key);
  if (conversationKey !== scope.key) {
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
  if ($("recovery-dialog").open) updateRecoveryConfirmation();
}
function recoveryState(scope, current) {
  const saved = [...(current?.messages || [])].reverse().find((entry) => entry.role === "user"
    && (entry.text === recoveryText || entry.text === recoveryConfirmedText(scope.slug)));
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
  const request = recoveryState(scope, current);
  const waiting = request && request.status !== "failed";
  $("recover-scenario").disabled = !recoverySupported || !current?.canSend || busy
    || Boolean(conversationSending) || Boolean(waiting);
  $("recovery-status").textContent = !recoverySupported
    ? "Restart the portal and refresh to enable recovery."
    : !current?.canSend ? "Open the existing scenario chat before requesting recovery."
    : waiting ? `${request.error ? `${request.error} ` : ""}Recovery was requested or delivery is uncertain. `
      + "Check the existing chat; dispatch is not proof of execution. A new agent report unlocks another request."
    : request?.status === "failed" ? `Recovery was not dispatched: ${request.error || "check the existing chat"}. `
      + "You can retry explicitly."
    : "Recovery uses the existing chat and does not reset milestones or grant new permissions.";
}
function openRecoveryDialog(fromChat = false) {
  const scope = conversationScope();
  if (!scope || scope.phase !== "scenario" || $("recover-scenario").disabled || $("recover-scenario").hidden) return;
  recoveryTarget = scope.slug;
  recoveryChatText = fromChat ? $("conversation-input").value : "";
  const progress = scenarios.find((entry) => entry.projectSlug === scope.slug).progress;
  recoveryProgress = { status: progress.status, stage: progress.stage, updatedAtUtc: progress.updatedAtUtc };
  recoveryInvalidated = false;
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
    || !item || group(item) !== "Needs attention"
    || item.progress.status !== recoveryProgress.status || item.progress.stage !== recoveryProgress.stage
    || item.progress.updatedAtUtc !== recoveryProgress.updatedAtUtc;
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
  if (!item || group(item) !== "Needs attention") return;
  const current = conversations.get(scope.key);
  const previous = recoveryState(scope, current);
  if (!current?.canSend || (previous && previous.status !== "failed")) return;
  $("recovery-dialog").close();
  const request = previous?.text === recoveryConfirmedText(scope.slug) ? previous : {
    requestId: crypto.randomUUID().replaceAll("-", ""), createdAtUtc: new Date().toISOString(),
    text: recoveryConfirmedText(scope.slug),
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
      if (!current.available || current.fingerprint !== draft.deploymentReview) {
        throw new Error("The deployment review or status changed. Clear this draft and review the current plan before approving.");
      }
      if (conversationScope()?.key !== scope.key) {
        throw new Error("Scenario selection changed. Review the approval before sending it.");
      }
    }
    const value = await api("/api/conversation/send", {
      projectSlug: scope.slug, phase: scope.phase, text, requestId: draft.requestId,
    });
    if (value.status === "dispatched") {
      conversationDrafts.delete(scope.key);
      if (conversationScope()?.key === scope.key) {
        $("conversation-input").value = "";
        if (draft.deploymentReview) {
          $("deployment-approval-status").textContent = "Message sent to the editor; agent response is not yet confirmed.";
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
function drawBoard() {
  const hackItems = scenarios.filter(hackEligible);
  const referenceItems = scenarios.filter((item) => !hackEligible(item));
  const items = !$("view-hack").hidden ? hackItems
    : !$("view-build").hidden ? referenceItems : scenarios;
  const options = items.map((item) => [item.projectSlug,
    `${item.title} - ${!$("view-hack").hidden ? hackGroup(item) : group(item)}`]);
  const signature = JSON.stringify(options);
  if (signature !== projectSignature) {
    $("active-project").replaceChildren(new Option("Choose a scenario", ""),
      ...options.map(([slug, title]) => new Option(title, slug)));
    projectSignature = signature;
  }
  $("active-project").value = items.some((item) => item.projectSlug === selected) ? selected : "";
  drawScenarioBoard(referenceItems, "board");
  drawScenarioBoard(hackItems, "hack-board", true);
}
function drawScenarioBoard(items, id, hack = false) {
  const classify = hack ? hackGroup : group;
  const names = hack ? ["Ready for hack creation", "Building hack", "Completed hack creation",
    "Needs attention", "Status unavailable"]
    : ["Needs attention", "Waiting for you", "Building", "Starting",
      "Ready to start", "Scenario approved", "Ready to export", "Status unavailable"];
  $(id).replaceChildren(...names
    .filter((name, index) => (hack && index < 3) || items.some((item) => classify(item) === name)).map((name) => {
    const section = document.createElement("section");
    section.className = "column";
    const grouped = items.filter((item) => classify(item) === name);
    const title = document.createElement("h3");
    title.textContent = `${name} (${grouped.length})`;
    section.append(title);
    for (const item of grouped) {
      const button = document.createElement("button");
      button.className = "card";
      button.type = "button";
      button.setAttribute("aria-pressed", String(selected === item.projectSlug));
      const heading = document.createElement("strong");
      heading.textContent = item.projectSlug;
      const stage = document.createElement("small");
      stage.textContent = hack && name === "Ready for hack creation" ? "Approved reference; ready to create materials."
        : hack && name === "Completed hack creation" ? "Packages validated; event not deployed."
        : item.progress.stage
        ? `${item.progress.stage.replaceAll("-", " ")} - ${item.progress.status === "in_progress"
          ? hack ? "step completed; work may continue" : "step completed; scenario still in progress"
          : classify(item)}`
        : item.progress.summary;
      button.append(heading, stage);
      button.addEventListener("click", () => select(item.projectSlug).catch(error));
      section.append(button);
    }
    return section;
  }));
}
async function refresh() {
  if (polling) return;
  polling = true;
  const generation = scenarioGeneration;
  try {
    const updated = await api("/api/scenarios");
    if (generation !== scenarioGeneration) return;
    scenarios = updated;
    drawBoard();
    if (selected) await detail();
    else updateSelectionVisibility();
  } finally { polling = false; }
}
async function select(slug) {
  selectionVersion++;
  selected = slug;
  fileSignature = "";
  reviewContext = null;
  reviewSignature = "";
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
function renderMilestones(stages, listId, countId) {
  const statuses = { completed: "Completed", running: "Running", waiting_for_user: "Waiting for your input",
    blocked: "Blocked", failed: "Failed", handed_off: "Handed off", available: "Artifacts available",
    unconfirmed: "Completion unconfirmed",
    brief_confirmed: "Brief confirmed", changes_requested: "Changes saved - revision pending",
    not_reported: "Not started / unreported" };
  $(countId).textContent = stages.length
    ? `${stages.filter((stage) => stage.status === "completed").length} of ${stages.length} milestones completed`
    : "No stage history available";
  $(listId).replaceChildren(...stages.map((stage) => {
    const li = document.createElement("li");
    li.dataset.status = stage.status;
    const icon = document.createElement("span");
    icon.className = "milestone-icon";
    icon.setAttribute("aria-hidden", "true");
    icon.textContent = { blocked: "!", failed: "!", waiting_for_user: "?", handed_off: "..." }[stage.status] || "";
    const heading = document.createElement("strong");
    heading.textContent = stage.label;
    const status = document.createElement("span");
    status.className = "tag";
    status.textContent = statuses[stage.status] || stage.status;
    const summary = document.createElement("p");
    summary.textContent = stage.summary;
    li.append(icon, heading, status, summary);
    if (stage.updatedAtUtc) {
      const time = document.createElement("small");
      time.className = "muted";
      time.textContent = `Reported: ${new Date(stage.updatedAtUtc).toLocaleString()}`;
      li.append(time);
    }
    return li;
  }));
}
async function detail() {
  const item = scenarios.find((entry) => entry.projectSlug === selected);
  updateSelectionVisibility();
  if (!item) return;
  $("scenario-title").textContent = item.title;
  $("scenario-status").textContent = group(item);
  $("summary").textContent = item.progress.summary;
  const recoveryNeeded = group(item) === "Needs attention";
  for (const id of ["recover-scenario", "recovery-help", "recovery-status"]) $(id).hidden = !recoveryNeeded;
  $("updated").textContent = item.progress.updatedAtUtc
    ? `Last agent report: ${new Date(item.progress.updatedAtUtc).toLocaleString()}. This is reported progress, not a process monitor.`
    : "No agent progress report yet. Existing files and old portal worker errors do not establish current agent state.";
  const stages = item.stages || [];
  $("scoping-notes").hidden = !item.scoping?.available;
  if (item.scoping?.available) renderMarkdown($("scoping-content"), item.scoping.text);
  else $("scoping-content").replaceChildren();
  if (scopingDraftSlug !== selected) {
    $("scoping-changes").value = "";
    $("scoping-editor").hidden = true;
    $("scoping-response-error").hidden = true;
    $("scoping-response-error").textContent = "";
    $("scoping-chat-status").textContent = "";
    scopingDraftSlug = selected;
  }
  $("scoping-response").hidden = !item.scoping?.canRespond;
  renderMilestones(stages.filter((stage) => stage.id.startsWith("hack-")), "hack-stage-history", "hack-stage-count");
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
  $("open-composition").hidden = !actions.canCompose;
  $("composition-help").hidden = !actions.canCompose;
  $("open-hack").hidden = !actions.canCompose && !actions.canExport;
  $("scenario-actions").hidden = !actions.canCompose && !actions.canExport;
  $("hack-project-title").textContent = item.title;
  $("hack-status").textContent = hackGroup(item);
  $("hack-guidance").textContent = actions.canCompose
    ? "The working scenario is approved. Create and validate the learner and private coach materials below."
    : actions.canExport ? "Hack materials are validated and ready to export. Event deployment remains a separate request."
    : ["running", "in_progress", "handed_off"].includes(item.progress.status)
      ? "Work is still in progress. Hack creation and exports remain unavailable until their approval and validation requirements are met."
      : `Hack creation and exports depend on scenario approval and package validation. ${
        item.approval?.reason || "Follow the next action in Build & validate."}`;
  $("next-action").textContent = actions.canCompose
    ? "Scenario approved. Open Create hack to compose the learner and private coach materials."
    : actions.canExport ? "Hack materials are validated. Open Create hack to export them. No event deployment is implied."
    : {
      running: "Building was reported in progress. Check VS Code for pending tool approvals if updates pause.",
      in_progress: "The latest step is complete, but the scenario is still being built. Check VS Code if updates pause.",
      handed_off: "Your brief was sent. Check VS Code for pending tool approvals while waiting for the first report.",
      waiting_for_user: "Your response is needed in the existing agent chat. Follow the request above.",
      saved: "Your brief is saved but building has not started. Select Start scenario chat to begin.",
      unknown: "No current progress is available. Check the existing agent chat before opening another one.",
      blocked: "Building needs attention. Review the issue above in the existing agent chat.",
      failed: "Building reported a failure. Review the issue above in the existing agent chat.",
    }[item.progress.status] || "Check the existing agent chat for the next step.";
  if (!actions.canCompose && item.approval?.reason && item.progress.status === "waiting_for_user") {
    $("next-action").textContent += ` Hack materials are not available: ${item.approval.reason}`;
  }
  renderScopingResponse(item);
  $("open-agent").disabled = busy;
  $("open-composition").disabled = busy;
  const slug = selected, version = selectionVersion;
  await loadConversation();
  if (version !== selectionVersion) return;
  await showSuitabilityReview(item, slug, version);
  if (version !== selectionVersion) return;
  await showDeploymentReview(item, slug, version);
  if (version !== selectionVersion) return;
  const files = await api(`/api/files?project=${encodeURIComponent(slug)}`);
  if (version !== selectionVersion) return;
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
    || !$("suitability-confirm").checked || request?.status === "dispatched";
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
    $("suitability-unavailable").hidden = false;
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
  if (previous?.status === "dispatched") return;
  const request = previous || { requestId: crypto.randomUUID().replaceAll("-", "") };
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
  if (item.progress.status !== "waiting_for_user") {
    $("deployment-review").hidden = true;
    reviewSignature = "";
    return;
  }
  const review = await api(`/api/review?project=${encodeURIComponent(slug)}`);
  if (version !== selectionVersion) return;
  $("deployment-review").hidden = !review.available;
  if (!review.available) {
    reviewSignature = "";
    if (["architecture", "local-validation", "deployment"].includes(item.progress.stage)) {
      $("next-action").textContent = "If deployment approval is requested, ask the scenario agent to save a "
        + "deployment-review.md with the proposed scope, then refresh to review it and prepare your response.";
    }
    return;
  }
  if (review.fingerprint !== reviewSignature) {
    renderMarkdown($("review-content"), review.text);
    $("review-path").textContent = review.path;
    $("deployment-approval-status").textContent = "";
    reviewSignature = review.fingerprint;
  }
  reviewContext = { slug, fingerprint: review.fingerprint, path: review.path };
  const deploymentDecision = ["architecture", "local-validation", "deployment"].includes(item.progress.stage);
  $("deployment-approval-action").hidden = !deploymentDecision;
  $("next-action").textContent = deploymentDecision
    ? "Read the review below, then prepare an Azure deployment approval or respond in the existing conversation. "
      + "Matching prior consent is reused; only unresolved scope needs a response."
    : "Read the review below, then respond in the existing scenario conversation.";
}
function prepareDeploymentApproval() {
  const scope = conversationScope();
  const review = reviewContext;
  const status = $("deployment-approval-status");
  if ($("deployment-approval-action").hidden || !scope || scope.phase !== "scenario" || scope.slug !== review?.slug) {
    status.textContent = "Select the scenario and review the current deployment plan before preparing approval.";
    return;
  }
  if (!conversations.get(scope.key)?.canSend) {
    status.textContent = "Open the existing scenario chat before preparing an approval message.";
    return;
  }
  if (busy || conversationSending) return;
  if ($("conversation-input").value.trim()) {
    status.textContent = "Send or clear your existing chat draft before preparing an approval message.";
    return;
  }
  const text = `I approve the Azure deployment explicitly proposed in ${review.path} `
    + `(review fingerprint: ${review.fingerprint}), within its stated targets, operations, costs and limitations. `
    + "This does not approve separate Entra directory operations, additional permissions, event deployment, "
    + "publication or scenario suitability. Confirm that this exact review is still current and obtain any other "
    + "required approvals before proceeding.";
  conversationDrafts.set(scope.key, { text, deploymentReview: review.fingerprint });
  $("conversation-input").value = text;
  $("conversation-error").hidden = true;
  status.textContent = "Approval prepared, not sent. Review the message and select Send message in the scenario conversation.";
  renderConversation();
  $("conversation-input").focus();
  $("conversation-input").scrollIntoView({ block: "nearest" });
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
  $("handoff-status").textContent = value.message;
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
async function action(work, scoping = false) {
  if (busy) return;
  const slug = selected;
  busy = true;
  renderConversation();
  $("error").hidden = true;
  if (scoping) $("scoping-response-error").hidden = true;
  const buttons = ["create", "refine", "reuse-source", "reuse-load", "reuse-clear", "open-agent", "open-composition",
    "scoping-confirm", "scoping-modify", "scoping-request-changes", "scoping-cancel", "scoping-open-chat"];
  for (const id of buttons) $(id).disabled = true;
  try { await work(); } catch (value) {
    error(value);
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
    if (item) renderScopingResponse(item);
    renderConversation();
  }
}
function choices(catalog, key) {
  $(key).replaceChildren(...catalog[key].map((entry) => {
    const label = document.createElement("label");
    const input = document.createElement("input");
    input.type = "checkbox"; input.value = entry.id; input.name = key;
    input.checked = entry.id === "foundry" || entry.id === "generic";
    input.disabled = entry.id === "foundry";
    if (key === "businessUnits") input.addEventListener("change", () => {
      const inputs = [...document.querySelectorAll('input[name="businessUnits"]')];
      if (input.checked) for (const other of inputs) {
        if (other !== input && (input.value === "generic" || other.value === "generic")) other.checked = false;
      }
      if (!inputs.some((other) => other.checked)) inputs.find((other) => other.value === "generic").checked = true;
    });
    label.append(input, document.createTextNode(entry.name));
    return label;
  }));
}
function selectedChoice(name) {
  return document.querySelector(`input[name="${name}"]:checked`)?.value || "";
}
function industryIcon(name) {
  const paths = {
    "Financial Services": "M3 10h18L12 3 3 10M5 10v10m5-10v10m4-10v10m5-10v10M3 21h18",
    "Healthcare / Life Sciences": "M9 3h6v6h6v6h-6v6H9v-6H3V9h6V3Z",
    "Manufacturing & Mobility": "M3 21V10l6 4V8l6 4V3h4v18H3Zm3-4h1m4 0h1m4 0h1",
    "Retail & Consumer Goods": "M3 3h2l3 12h10l3-9H6M9 19a1 1 0 1 0 0 .1m8-.1a1 1 0 1 0 0 .1",
    "Media & Communications": "M12 9v12m-4 0h8M8 5a6 6 0 0 0 0 9m8-9a6 6 0 0 1 0 9M5 2a10 10 0 0 0 0 16m14-16a10 10 0 0 1 0 16M12 6v1",
    "Energy & Resources": "m14 2-9 12h7l-2 8 9-12h-7l2-8Z",
    "Government": "M3 21h18M5 21V9h14v12M3 9h18l-9-6-9 6Zm6 4v4m6-4v4M12 3V1",
    "Education": "m2 9 10-6 10 6-10 6L2 9Zm4 3v6l6 3 6-3v-6m4-3v10",
    "Professional & Business Services": "M9 7V3h6v4M3 7h18v14H3V7Zm0 6 9 3 9-3m-9 0v5",
    "Hospitality & Travel": "m2 12 8 2-3 7 3-1 4-6 5 1 3-2-7-3 2-7-2-2-5 7-6-1-2 3Z",
    "Nonprofit": "M12 21 3 12C-2 5 6 0 12 7c6-7 14-2 9 5l-9 9Z",
  };
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "industry-icon");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", paths[name] || "M3 3h7v7H3V3Zm11 0h7v7h-7V3ZM3 14h7v7H3v-7Zm11 0h7v7h-7v-7Z");
  path.setAttribute("fill", "none");
  path.setAttribute("stroke", "currentColor");
  path.setAttribute("stroke-width", "1.7");
  path.setAttribute("stroke-linejoin", "round");
  path.setAttribute("stroke-linecap", "round");
  svg.append(path);
  return svg;
}
function singleChoiceCards(id, name, entries, initial, onChange) {
  $(id).replaceChildren(...entries.map((entry) => {
    const label = document.createElement("label");
    label.className = "selection-card";
    const input = document.createElement("input");
    input.type = "radio";
    input.name = name;
    input.value = entry.id;
    input.required = true;
    input.checked = entry.id === initial;
    if (onChange) input.addEventListener("change", () => { if (input.checked) onChange(entry); });
    const title = document.createElement("span");
    title.textContent = entry.name;
    label.append(input);
    if (name === "industry") label.append(industryIcon(entry.name));
    label.append(title);
    return label;
  }));
}
function systemButtons() {
  for (const id of ["system-check", "system-identity"]) {
    $(id).disabled = systemBusy || !$("system-consent").checked;
  }
}
function setSystemStatus(text) {
  $("system-status").textContent = text;
  $("system-nav-status").textContent = text;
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
async function loadReuseSources() {
  const sources = await api("/api/reuse-sources");
  $("reuse-source").replaceChildren(new Option("Choose a source", ""), ...sources.scenarios.map((entry) => {
    const option = new Option(`${entry.title} (${entry.id}) - ${entry.metadataStatus}`
      + (entry.available ? "" : " - unavailable"), entry.id);
    option.disabled = !entry.available;
    return option;
  }));
  $("reuse-status").textContent = sources.errors.length
    ? `Some sources could not be read: ${sources.errors.map((entry) => `${entry.id}: ${entry.error}`).join("; ")}`
    : "Select a local source, then modify its brief below. Inferred metadata still needs review.";
  $("import-source").replaceChildren(new Option("Build fresh", ""), ...sources.scenarios.map((entry) => {
    const option = new Option(`${entry.title} (${entry.id}) - ${entry.metadataStatus}`, entry.id);
    option.disabled = !entry.available;
    return option;
  }));
}
function readInputFile(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(",", 2)[1]);
    reader.onerror = () => reject(new Error(`Cannot read ${file.name}.`));
    reader.readAsDataURL(file);
  });
}
function updateImportMode() {
  const sourceOnly = Boolean($("import-source").value)
    && !$("import-zip").files.length && !$("import-folder").files.length;
  $("import-target").hidden = !sourceOnly;
  $("import-submit").textContent = sourceOnly ? "Adapt and open scenario chat" : "Import and open scenario chat";
  setImportNameError("");
}
function importNameError() {
  const slug = $("import-target-slug").value.trim();
  if (!slug) return "Enter a new scenario name.";
  if (slug.length > 40 || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) {
    return "Use at most 40 lowercase letters, numbers and single hyphens.";
  }
  if (slug === importSource?.scenarioId) return "Use a new scenario name, different from the source.";
  return "";
}
function setImportNameError(message) {
  $("import-target-slug").setAttribute("aria-invalid", message ? "true" : "false");
  $("import-target-slug-error").textContent = message;
  $("import-target-slug-error").hidden = !message;
}
async function importInputs() {
  if (!importSupported) throw new Error("Restart the portal runtime before importing inputs.");
  const zip = [...$("import-zip").files];
  const folder = [...$("import-folder").files];
  if (zip.length && folder.length) throw new Error("Choose either one ZIP or one folder, not both.");
  if ($("import-source").value
      && (!importSource || importSource.scenarioId !== $("import-source").value)) {
    throw new Error("Review the selected source before importing or adapting.");
  }
  if (!zip.length && !folder.length) {
    if (!importSource || !$("import-source").value) {
      throw new Error("Choose a ZIP or folder, or select and review an existing scenario to adapt.");
    }
    if (!adaptationSupported) throw new Error("Restart the portal runtime and refresh to adapt without an upload.");
    const slug = $("import-target-slug").value.trim();
    const prompt = $("import-target-prompt").value.trim();
    const nameError = importNameError();
    setImportNameError(nameError);
    if (nameError) {
      $("import-target-slug").focus();
      $("import-target-slug").scrollIntoView({ block: "center" });
      return;
    }
    if (!prompt || prompt.length > 6000) throw new Error("Describe the adapted scenario in 1-6000 characters.");
    if (!importSourceIntake) throw new Error("Review the selected source again to load its intake.");
    $("import-status").textContent = "Creating the adapted scenario workspace...";
    const result = await api("/api/adapt", {
      ...importSourceIntake, projectSlug: slug, prompt, intakeMode: "scope", reuseSource: importSource,
    });
    $("import-status").textContent = "Workspace created and brief saved. Opening the scoping chat...";
    navigate("build");
    await refresh();
    await select(result.projectSlug);
    await handoff("scoping");
    return;
  }
  const files = zip.length ? zip : folder;
  if (files.length > 1000 || files.reduce((total, file) => total + file.size, 0) > 25 * 1024 * 1024) {
    throw new Error("Input exceeds the 1000-file / 25 MiB limit.");
  }
  const name = zip.length ? zip[0].name : folder[0].webkitRelativePath.split("/")[0];
  const payload = zip.length
    ? { kind: "zip", name, content: await readInputFile(zip[0]) }
    : { kind: "folder", name, files: await Promise.all(folder.map(async (file) => ({
      path: file.webkitRelativePath, content: await readInputFile(file),
    }))) };
  if ($("import-source").value) {
    payload.reuseSource = importSource;
  }
  $("import-status").textContent = "Importing files...";
  const result = await api("/api/import", payload);
  $("import-status").textContent = "Imported. Opening the scenario chat...";
  navigate("build");
  await refresh();
  await select(result.projectSlug);
  await handoff(result.intakeMode === "scope" ? "scoping" : "scenario");
}
function matchInput() {
  const value = { prompt: $("prompt").value.trim(), industry: selectedChoice("industry"),
    agenticPattern: selectedChoice("agenticPattern") || "ai-decides" };
  for (const key of ["services", "businessUnits", "pillars", "domains"]) {
    value[key] = [...document.querySelectorAll(`input[name="${key}"]:checked`)].map((input) => input.value).sort();
  }
  return value;
}
function matchValid(version, fingerprint) {
  return version === matchVersion && entryMode === "new" && !reuseSource
    && fingerprint === JSON.stringify(matchInput());
}
function queueMatches(immediate = false) {
  const fingerprint = JSON.stringify(matchInput());
  // Textarea change/blur events fire while clicking a card; keep results for unchanged inputs.
  if (entryMode === "new" && !reuseSource && (completedMatchInput === fingerprint
      || (inFlightMatchInput === fingerprint && inFlightMatchVersion === matchVersion))) return;
  completedMatchInput = "";
  matchVersion++;
  clearTimeout(matchTimer);
  if (!reuseDiscoveryEnabled || entryMode !== "new") {
    $("reuse-suggestions").hidden = true;
    return;
  }
  if (reuseSource) return;
  $("reuse-suggestions").hidden = true;
  $("reuse-suggestion-cards").replaceChildren();
  const value = matchInput();
  if (value.prompt.length < 35 || value.prompt.split(/\s+/).length < 6
      || JSON.stringify(value) === dismissedMatchInput) return;
  matchTimer = setTimeout(() => { void suggestMatches(); }, immediate ? 0 : 900);
}
async function suggestMatches() {
  if (!reuseDiscoveryEnabled || entryMode !== "new" || reuseSource) return;
  const value = matchInput();
  const fingerprint = JSON.stringify(value);
  const version = ++matchVersion;
  if (value.prompt.length < 35 || value.prompt.split(/\s+/).length < 6 || fingerprint === dismissedMatchInput) return;
  inFlightMatchInput = fingerprint;
  inFlightMatchVersion = version;
  try {
    const result = await api("/api/reuse-recommendations", value);
    if (!matchValid(version, fingerprint)) return;
    completedMatchInput = fingerprint;
    $("reuse-suggestions").hidden = !result.matches.length && !result.errors.length;
    $("reuse-suggestions-status").textContent = result.errors.length
      ? `Some catalog metadata could not be read: ${result.errors.map((item) => `${item.id}: ${item.error}`).join("; ")}`
      : "Potential matches based on workflow and architecture signals. Your idea remains unchanged.";
    renderMatches($("reuse-suggestion-cards"), result.matches, () => matchValid(version, fingerprint));
  } catch (value) {
    if (!matchValid(version, fingerprint)) return;
    $("reuse-suggestions").hidden = false;
    $("reuse-suggestions-status").textContent = `Catalog comparison unavailable: ${value.message} `
      + "You can still refine or build your original idea.";
  } finally {
    if (inFlightMatchVersion === version) inFlightMatchInput = "";
  }
}
function renderMatches(host, matches, isCurrent, target = null) {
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
        if (target) {
          await api("/api/reuse-selection", { ...target, reuseSource: snapshot });
          briefMatchMessage = "";
          await refresh();
        } else {
          reuseSource = snapshot;
          acceptedMatchTitle = source.title;
          matchVersion++;
          host.replaceChildren();
          $("reuse-suggestions-status").textContent = `Starting from ${acceptedMatchTitle}. `
            + "Your project name, idea and selections are preserved. Both buttons refine before any copying or build.";
          $("create").textContent = "Refine adapted brief";
        }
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
function chooseScenarioEntry(mode) {
  completedMatchInput = "";
  entryMode = mode;
  $("entry-new").setAttribute("aria-pressed", String(mode === "new"));
  $("entry-existing").setAttribute("aria-pressed", String(mode === "existing"));
  $("entry-existing").setAttribute("aria-expanded", String(mode === "existing"));
  $("reuse-panel").hidden = mode !== "existing";
  if (mode === "new") {
    reuseSource = null;
    acceptedMatchTitle = "";
    $("reuse-source").value = "";
    $("reuse-preview").hidden = true;
    $("reuse-clear").hidden = true;
    $("create").textContent = "Start building";
    $("reuse-status").textContent = "Source reuse cleared. The current intake is now a new idea; no files will be copied.";
  }
  queueMatches();
}
async function initialize() {
  const catalog = await api("/api/catalog");
  if (catalog.portalMode !== "visualizer") throw new Error("Restart the old portal to load visualization-only mode.");
  if (!Number.isInteger(catalog.backendEngineVersion) || catalog.backendEngineVersion < 20) {
    throw new Error("Restart the portal and refresh to enable starting from an existing scenario.");
  }
  importSupported = catalog.backendEngineVersion >= 26;
  adaptationSupported = catalog.backendEngineVersion >= 30;
  suitabilitySupported = catalog.backendEngineVersion >= 27;
  deleteSupported = catalog.backendEngineVersion >= 28;
  recoverySupported = catalog.backendEngineVersion >= 29;
  $("import-submit").disabled = !importSupported;
  if (!importSupported) $("import-status").textContent = "Restart the portal runtime to enable input import.";
  reuseDiscoveryEnabled = catalog.backendEngineVersion >= 22;
  if (!reuseDiscoveryEnabled) {
    $("prompt-help").textContent += " Restart the portal runtime to enable automatic catalog suggestions.";
  }
  singleChoiceCards("industry", "industry", catalog.industries.map((name) => ({ id: name, name })), "");
  const patterns = catalog.agenticPatterns;
  if (!Array.isArray(patterns) || patterns.length !== 19 || !patterns.some((entry) => entry.id === "ai-decides")) {
    throw new Error("The pattern catalog is unavailable or incomplete. Restart the portal and refresh before building.");
  }
  const describePattern = (entry) => {
    $("pattern-help").textContent = entry.description;
  };
  singleChoiceCards("agentic-pattern", "agenticPattern", patterns.map((entry, index) => ({
    ...entry, name: index === 0 ? entry.name : `${String(index).padStart(2, "0")}. ${entry.name}`,
  })), "ai-decides", describePattern);
  describePattern(patterns.find((entry) => entry.id === "ai-decides"));
  if (!Array.isArray(catalog.resourceRestrictionProfiles)
      || !catalog.resourceRestrictionProfiles.some((entry) => entry.id === catalog.defaultResourceRestrictionProfile)) {
    throw new Error("Resource restrictions are unavailable. Restart the portal and refresh.");
  }
  $("resource-restriction-profile").replaceChildren(...catalog.resourceRestrictionProfiles.map((entry) => {
    const option = document.createElement("option");
    option.value = entry.id;
    option.textContent = entry.name;
    return option;
  }));
  $("resource-restriction-profile").value = catalog.defaultResourceRestrictionProfile;
  for (const key of ["services", "businessUnits", "pillars", "domains"]) choices(catalog, key);
  $("prompt").addEventListener("input", () => queueMatches());
  $("prompt").addEventListener("blur", () => queueMatches(true));
  $("intake").addEventListener("change", () => queueMatches());
  $("reuse-dismiss").addEventListener("click", () => {
    if (busy) return;
    reuseSource = null;
    acceptedMatchTitle = "";
    $("create").textContent = "Start building";
    dismissedMatchInput = JSON.stringify(matchInput());
    matchVersion++;
    clearTimeout(matchTimer);
    $("reuse-suggestions").hidden = true;
  });
  $("brief-reuse-compare").addEventListener("click", () => action(compareBriefMatches));
  $("brief-reuse-clear").addEventListener("click", () => action(async () => {
    const item = scenarios.find((entry) => entry.projectSlug === selected);
    await api("/api/reuse-selection", { projectSlug: selected, fingerprint: item?.scoping?.fingerprint, reuseSource: null });
    briefMatchMessage = "";
    await refresh();
  }));
  $("entry-new").addEventListener("click", () => { if (!busy) chooseScenarioEntry("new"); });
  $("entry-existing").addEventListener("click", () => { if (!busy) chooseScenarioEntry("existing"); });
  await loadReuseSources().catch((value) => {
    $("reuse-status").textContent = `Cannot load sources: ${value.message}. Reload the page to retry.`;
    error(value);
  });
  $("import-source").addEventListener("change", () => {
    importSource = null;
    importSourceIntake = null;
    $("import-target-prompt").value = "";
    $("import-source-brief").replaceChildren();
    $("import-source-status").textContent = $("import-source").value
      ? "Review the selected source before importing or adapting." : "";
    updateImportMode();
  });
  $("import-preview").addEventListener("click", () => action(async () => {
    const id = $("import-source").value;
    if (!id) throw new Error("Choose a source scenario to review.");
    const source = await api(`/api/reuse-source?project=${encodeURIComponent(id)}`);
    if ($("import-source").value !== id) throw new Error("Source selection changed. Review the current source.");
    importSource = { scenarioId: source.scenarioId, manifestDigest: source.manifestDigest,
      artifactsDigest: source.artifactsDigest };
    importSourceIntake = Object.fromEntries(
      ["industry", "agenticPattern", "services", "businessUnits", "pillars", "domains"]
        .map((key) => [key, source.intake[key]]),
    );
    const brief = source.brief.trim();
    $("import-target-prompt").value = brief && brief.length <= 6000 ? brief : source.intake.prompt;
    renderMarkdown($("import-source-brief"), source.brief);
    $("import-source-status").textContent = `Reviewed ${source.title}. Source files remain unchanged.`;
    updateImportMode();
  }));
  $("import-form").addEventListener("submit", (event) => {
    event.preventDefault();
    void action(importInputs);
  });
  $("import-target-slug").addEventListener("input", () => {
    if (!$("import-target-slug-error").hidden) setImportNameError(importNameError());
  });
  $("import-zip").addEventListener("change", () => {
    if ($("import-zip").files.length) $("import-folder").value = "";
    updateImportMode();
  });
  $("import-folder").addEventListener("change", () => {
    if ($("import-folder").files.length) $("import-zip").value = "";
    updateImportMode();
  });
  $("reuse-source").addEventListener("change", () => {
    reuseSource = null;
    $("reuse-preview").hidden = true;
    $("reuse-clear").hidden = true;
    $("create").textContent = "Start building";
    $("reuse-status").textContent = "Load this source before editing its brief.";
  });
  $("reuse-load").addEventListener("click", () => action(async () => {
    const id = $("reuse-source").value;
    if (!id) throw new Error("Choose an available source scenario.");
    const source = await api(`/api/reuse-source?project=${encodeURIComponent(id)}`);
    reuseSource = { scenarioId: source.scenarioId, manifestDigest: source.manifestDigest,
      artifactsDigest: source.artifactsDigest };
    $("slug").value = "";
    const editableBrief = source.brief.trim();
    const useRefinedBrief = editableBrief.length > 0 && editableBrief.length <= 6000;
    $("prompt").value = useRefinedBrief ? editableBrief : source.intake.prompt;
    for (const key of ["industry", "agenticPattern", "services", "businessUnits", "pillars", "domains"]) {
      const values = Array.isArray(source.intake[key]) ? source.intake[key] : [source.intake[key]];
      for (const input of document.querySelectorAll(`input[name="${key}"]`)) {
        input.checked = values.includes(input.value) || (key === "services" && input.value === "foundry");
      }
    }
    describePattern(patterns.find((entry) => entry.id === source.intake.agenticPattern));
    renderMarkdown($("reuse-brief"), source.brief);
    $("reuse-preview").hidden = false;
    $("reuse-preview").open = true;
    $("reuse-clear").hidden = false;
    $("create").textContent = "Refine adapted brief";
    $("reuse-status").textContent = `Modifying ${source.title}. Choose a NEW project name and edit the industry, `
      + "scope and prompt below. Both submit buttons review the adapted brief before any copying or build."
      + (useRefinedBrief ? "" : " The full source brief is reference-only; the editable prompt uses its saved intake.");
    $("slug").focus();
  }));
  $("reuse-clear").addEventListener("click", () => {
    if (!busy) chooseScenarioEntry("new");
  });
  $("system-consent").addEventListener("change", systemButtons);
  $("system-check").addEventListener("click", () => runSystemCheck());
  $("system-identity").addEventListener("click", () => runSystemCheck(true));
  $("intake").addEventListener("submit", (event) => {
    event.preventDefault();
    const scoping = event.submitter?.id === "refine" || reuseSource !== null;
    action(async () => {
      if (entryMode === "existing" && !reuseSource) {
        throw new Error("Choose a source scenario and select Modify brief from source before continuing.");
      }
      const value = { projectSlug: $("slug").value, industry: selectedChoice("industry"), prompt: $("prompt").value,
        agenticPattern: selectedChoice("agenticPattern"), intakeMode: scoping ? "scope" : "build",
        resourceRestrictionProfile: $("resource-restriction-profile").value };
      if (!value.industry || !value.agenticPattern) throw new Error("Choose one industry and one workflow pattern.");
      for (const key of ["services", "businessUnits", "pillars", "domains"]) {
        value[key] = [...document.querySelectorAll(`input[name="${key}"]:checked`)].map((input) => input.value);
      }
      if (reuseSource) value.reuseSource = reuseSource;
      await api("/api/scenarios", value);
      navigate("build");
      await refresh();
      await select(value.projectSlug);
      await handoff(scoping ? "scoping" : "scenario");
    });
  });
  $("open-agent").addEventListener("click", () => action(openScenarioChat));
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
  $("prepare-deployment-approval").addEventListener("click", prepareDeploymentApproval);
  $("conversation-input").addEventListener("input", () => {
    const scope = conversationScope();
    if (!scope) return;
    const previous = conversationDrafts.get(scope.key);
    const text = $("conversation-input").value;
    conversationDrafts.set(scope.key, previous?.text.trim() === text.trim() ? { ...previous, text }
      : { text, ...(text.trim() && previous?.deploymentReview ? { deploymentReview: previous.deploymentReview } : {}) });
    renderConversation();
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
  $("refresh-hack").addEventListener("click", () => refresh().catch(error));
  $("active-project").addEventListener("change", () => select($("active-project").value).catch(error));
  $("create").disabled = false;
  $("refine").disabled = false;
  await loadSystemPlan().catch(error);
  await refresh();
  setInterval(() => refresh().catch(error), 4000);
}
initializeNavigation();
initializeAppearance();
initialize().catch(error);
