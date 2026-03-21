import { createStore, getStore } from "/js/AlpineStore.js";
import { callJsonApi } from "/js/api.js";
import {
  buildPipelineFlowModel,
  formatDuration,
  formatShortTs,
} from "/js/pipeline-viz-helpers.js";

const model = {
  selectedCorrelationId: null,
  detailOpen: false,
  operatorError: null,
  operatorBusy: false,

  /**
   * @param {string} cid
   */
  openPipelineDetail(cid) {
    if (typeof cid !== "string" || !cid.trim()) return;
    this.selectedCorrelationId = cid.trim();
    this.detailOpen = true;
  },

  closeDetail() {
    this.detailOpen = false;
    this.selectedCorrelationId = null;
  },

  pipelineIds() {
    const sync = getStore("sync");
    const p = sync?.realtimePipelineState?.pipelines;
    return p && typeof p === "object" ? Object.keys(p) : [];
  },

  /**
   * @param {string} cid
   */
  flowFor(cid) {
    const sync = getStore("sync");
    if (!cid || !sync) return { nodes: [], timeline: [] };
    const pipeline = sync.realtimePipelineState?.pipelines?.[cid];
    return buildPipelineFlowModel(cid, pipeline, sync.realtimeEvents || []);
  },

  /**
   * @param {string} cid
   */
  nodesFor(cid) {
    return this.flowFor(cid).nodes;
  },

  /**
   * @param {string} cid
   */
  timelineFor(cid) {
    return this.flowFor(cid).timeline;
  },

  formatDuration,
  formatShortTs,

  /**
   * @param {string | null | undefined} s
   */
  shortId(s) {
    if (typeof s !== "string" || !s) return "—";
    return s.length > 12 ? `${s.slice(0, 8)}…` : s;
  },

  statusClass(status) {
    const st = typeof status === "string" ? status.toLowerCase() : "";
    if (st === "queued") return "pipeline-viz__status--queued";
    if (st === "running") return "pipeline-viz__status--running";
    if (st === "done" || st === "completed") return "pipeline-viz__status--done";
    if (st === "failed") return "pipeline-viz__status--failed";
    return "pipeline-viz__status--muted";
  },

  /**
   * @param {string} cid
   */
  metaFor(cid) {
    const sync = getStore("sync");
    const p = sync?.realtimePipelineState?.pipelines?.[cid];
    if (!p) {
      return {
        signalId: null,
        jobIdRetry: null,
        jobIdCancel: null,
        jobIdForce: null,
      };
    }
    const failed = p.failed_jobs?.[0];
    const queued = p.queued_jobs?.[0];
    const running = p.active_jobs?.[0];
    return {
      signalId: p.signal_id || null,
      jobIdRetry: failed?.job_id || null,
      jobIdCancel: running?.job_id || queued?.job_id || null,
      jobIdForce: running?.job_id || queued?.job_id || null,
    };
  },

  canRetry(cid) {
    return !!this.metaFor(cid).jobIdRetry;
  },

  canCancel(cid) {
    return !!this.metaFor(cid).jobIdCancel;
  },

  canForceModule(cid) {
    return !!this.metaFor(cid).jobIdForce;
  },

  /**
   * @param {Record<string, unknown>} payload
   */
  async _operatorPost(payload) {
    this.operatorError = null;
    const chats = getStore("chats");
    const contextId = chats?.selectedContext?.id || null;
    const body = { ...payload };
    if (contextId) {
      body.context_id = contextId;
    }
    this.operatorBusy = true;
    try {
      await callJsonApi("/pipeline_job_control", body);
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      this.operatorError = msg;
      console.error("[pipelineViz] operator action failed:", e);
    } finally {
      this.operatorBusy = false;
    }
  },

  /**
   * @param {string} cid
   */
  async retryFailedJob(cid) {
    const m = this.metaFor(cid);
    if (!m.jobIdRetry) return;
    await this._operatorPost({
      action: "retry",
      correlation_id: cid,
      job_id: m.jobIdRetry,
      signal_id: m.signalId,
    });
  },

  /**
   * @param {string} cid
   */
  async cancelRunningJob(cid) {
    const m = this.metaFor(cid);
    if (!m.jobIdCancel) return;
    await this._operatorPost({
      action: "cancel",
      correlation_id: cid,
      job_id: m.jobIdCancel,
      signal_id: m.signalId,
    });
  },

  /**
   * @param {string} cid
   */
  async forceRunModule(cid) {
    const m = this.metaFor(cid);
    if (!m.jobIdForce) return;
    const tool = window.prompt("Optional tool name to force-run (leave empty for generic):", "") || "";
    await this._operatorPost({
      action: "force_module",
      correlation_id: cid,
      job_id: m.jobIdForce,
      signal_id: m.signalId,
      tool_name: tool.trim(),
    });
  },

  /**
   * @param {string} cid
   * @param {"approve" | "reject"} decision
   */
  async pipelineStepDecision(cid, decision) {
    const stepId = `${cid.slice(0, 16)}-step-gate`;
    await this._operatorPost({
      action: "step_decision",
      correlation_id: cid,
      step_id: stepId,
      decision,
      signal_id: this.metaFor(cid).signalId,
    });
  },
};

export const store = createStore("pipelineViz", model);
