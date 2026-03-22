/**
 * View-model helpers for pipeline visualization (reads sync store data).
 */

import { RT } from "/js/realtime-pipeline-reducer.js";

/**
 * @param {unknown} realtimeEvents
 * @param {string} correlationId
 * @returns {Record<string, any>[]}
 */
export function filterEventsByCorrelation(realtimeEvents, correlationId) {
  if (!correlationId || !Array.isArray(realtimeEvents)) return [];
  return realtimeEvents.filter((e) => e && e.correlation_id === correlationId);
}

/**
 * @param {string | undefined} s
 * @returns {number}
 */
export function parseTs(s) {
  if (!s || typeof s !== "string") return NaN;
  const t = Date.parse(s);
  return Number.isFinite(t) ? t : NaN;
}

/**
 * @param {number} ms
 * @returns {string}
 */
export function formatDuration(ms) {
  if (!Number.isFinite(ms) || ms < 0) return "—";
  if (ms < 1000) return `${Math.round(ms)} ms`;
  if (ms < 60_000) return `${(ms / 1000).toFixed(1)} s`;
  const m = Math.floor(ms / 60_000);
  const s = Math.round((ms % 60_000) / 1000);
  return `${m}m ${s}s`;
}

/**
 * @param {string | null | undefined} iso
 * @returns {string}
 */
export function formatShortTs(iso) {
  if (!iso || typeof iso !== "string") return "—";
  const t = parseTs(iso);
  if (!Number.isFinite(t)) return iso.slice(11, 19) || iso;
  const d = new Date(t);
  return d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

const BUCKET_UI = {
  queued: "queued",
  running: "running",
  completed: "done",
  failed: "failed",
};

/**
 * @param {string} correlationId
 * @param {Record<string, any> | undefined} pipeline
 * @param {Record<string, any>[]} realtimeEvents
 * @returns {{ nodes: Record<string, any>[], timeline: Record<string, any>[] }}
 */
export function buildPipelineFlowModel(correlationId, pipeline, realtimeEvents) {
  const timeline = filterEventsByCorrelation(realtimeEvents, correlationId).sort((a, b) => {
    const ta = parseTs(a.receivedAt || a.timestamp) || 0;
    const tb = parseTs(b.receivedAt || b.timestamp) || 0;
    return ta - tb;
  });

  const signalEv = timeline.find((e) => e.type === RT.SIGNAL_CREATED);
  const jobEv = timeline.find((e) => e.type === RT.JOB_CREATED);
  const moduleEvs = timeline.filter((e) => e.type === RT.MODULE_EXECUTED);
  const completeEv = timeline.find((e) => e.type === RT.JOB_COMPLETED);

  const jobId = jobEv && typeof jobEv.entity_id === "string" ? jobEv.entity_id : null;
  const job = pipeline?.jobsById && jobId ? pipeline.jobsById[jobId] : null;

  /** @type {Record<string, any>[]} */
  const nodes = [];

  const pushNode = (n) => {
    nodes.push(n);
  };

  // Signal
  if (pipeline?.signal_id || signalEv) {
    const t0 = parseTs(signalEv?.receivedAt || signalEv?.timestamp);
    const t1 = jobEv ? parseTs(jobEv.receivedAt || jobEv.timestamp) : NaN;
    pushNode({
      key: "signal",
      kind: "signal",
      label: "Signal",
      status: "done",
      timestamp: signalEv?.timestamp || signalEv?.receivedAt || null,
      durationMs: Number.isFinite(t0) && Number.isFinite(t1) ? t1 - t0 : null,
    });
  }

  // Job
  if (jobEv && job) {
    const tStart = parseTs(jobEv.receivedAt || jobEv.timestamp);
    const lastMod = moduleEvs.length ? moduleEvs[moduleEvs.length - 1] : null;
    const tAfterMods = lastMod ? parseTs(lastMod.receivedAt || lastMod.timestamp) : tStart;
    const tEnd = completeEv ? parseTs(completeEv.receivedAt || completeEv.timestamp) : NaN;
    const uiStatus = BUCKET_UI[job.bucket] || job.bucket;
    pushNode({
      key: "job",
      kind: "job",
      label: "Job",
      status: uiStatus,
      timestamp: job.last_event_timestamp || jobEv.timestamp,
      durationMs:
        Number.isFinite(tStart) && Number.isFinite(tAfterMods) && moduleEvs.length
          ? tAfterMods - tStart
          : Number.isFinite(tStart) && Number.isFinite(tEnd)
            ? tEnd - tStart
            : null,
    });
  }

  // Modules (one node each)
  for (let i = 0; i < moduleEvs.length; i += 1) {
    const m = moduleEvs[i];
    const t = parseTs(m.receivedAt || m.timestamp);
    const prev = moduleEvs[i - 1];
    const prevT = prev ? parseTs(prev.receivedAt || prev.timestamp) : jobEv ? parseTs(jobEv.receivedAt || jobEv.timestamp) : t;
    const tool = m.payload && typeof m.payload.tool_name === "string" ? m.payload.tool_name : "module";
    pushNode({
      key: `module-${i}-${m.entity_id || ""}`,
      kind: "module",
      label: tool,
      entityId: m.entity_id,
      status: "done",
      timestamp: m.timestamp || m.receivedAt,
      durationMs: Number.isFinite(prevT) && Number.isFinite(t) ? t - prevT : null,
    });
  }

  // Result
  if (job) {
    if (completeEv) {
      const tC = parseTs(completeEv.receivedAt || completeEv.timestamp);
      const prevEv = moduleEvs.length ? moduleEvs[moduleEvs.length - 1] : jobEv;
      const prevT = prevEv ? parseTs(prevEv.receivedAt || prevEv.timestamp) : parseTs(jobEv?.receivedAt || jobEv?.timestamp);
      const failed = completeEv.lifecycle_stage === "failed";
      pushNode({
        key: "result",
        kind: "result",
        label: "Result",
        status: failed ? "failed" : "done",
        timestamp: completeEv.timestamp || completeEv.receivedAt,
        durationMs: Number.isFinite(prevT) && Number.isFinite(tC) ? tC - prevT : null,
      });
    } else {
      const inProg = job.bucket === "queued" ? "queued" : "running";
      pushNode({
        key: "result",
        kind: "result",
        label: "Result",
        status: inProg,
        timestamp: null,
        durationMs: null,
      });
    }
  }

  return { nodes, timeline };
}
