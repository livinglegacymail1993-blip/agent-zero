import { createStore, getStore } from "/js/AlpineStore.js";
import {
  buildPipelineFlowModel,
  formatDuration,
  formatShortTs,
} from "/js/pipeline-viz-helpers.js";

const model = {
  selectedCorrelationId: null,
  detailOpen: false,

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
};

export const store = createStore("pipelineViz", model);
