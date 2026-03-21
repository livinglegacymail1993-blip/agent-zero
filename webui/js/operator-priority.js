/**
 * Operator attention queue from realtime stream + derived pipeline state.
 * Lower `rank` = more urgent (0 = needs attention immediately).
 */

export const DEFAULT_STUCK_AFTER_SECONDS = 120;

/**
 * @param {{ realtimeEvents?: unknown[], realtimePipelineState?: { pipelines?: Record<string, unknown> } }} sync
 * @param {number} nowMs
 * @param {{ stuckAfterSeconds?: number }} [opts]
 * @returns {Array<Record<string, unknown>>}
 */
export function computeOperatorAttention(sync, nowMs, opts = {}) {
  const stuckAfterSeconds = Number(opts.stuckAfterSeconds);
  const stuckMs = (Number.isFinite(stuckAfterSeconds) && stuckAfterSeconds > 0
    ? stuckAfterSeconds
    : DEFAULT_STUCK_AFTER_SECONDS) * 1000;

  const pipelines = sync?.realtimePipelineState?.pipelines;
  if (!pipelines || typeof pipelines !== "object") {
    return [];
  }

  const events = Array.isArray(sync?.realtimeEvents) ? sync.realtimeEvents : [];
  /** @type {Map<string, Record<string, unknown>[]>} */
  const byCid = new Map();
  for (const e of events) {
    if (!e || typeof e !== "object") continue;
    const cid = e.correlation_id;
    if (typeof cid !== "string" || !cid.trim()) continue;
    if (!byCid.has(cid)) byCid.set(cid, []);
    byCid.get(cid).push(e);
  }

  const seen = new Set();
  /** @type {Record<string, unknown>[]} */
  const items = [];

  /**
   * @param {Record<string, unknown>} it
   */
  const add = (it) => {
    const cid = it.correlation_id;
    const kid = it.kind;
    const jid = it.job_id || "";
    const sk = it.subkind || "";
    const key = `${kid}:${cid}:${jid}:${sk}`;
    if (seen.has(key)) return;
    seen.add(key);
    items.push(it);
  };

  for (const [cid, p] of Object.entries(pipelines)) {
    const evs = byCid.get(cid) || [];
    const hasSuccessComplete = evs.some(
      (e) =>
        e.type === "job.completed" &&
        typeof e.lifecycle_stage === "string" &&
        e.lifecycle_stage.toLowerCase() === "completed",
    );
    const failedCount = (p.failed_jobs && p.failed_jobs.length) || 0;

    for (const job of p.failed_jobs || []) {
      add({
        kind: "failed_job",
        rank: 1,
        correlation_id: cid,
        job_id: job.job_id,
        label: "Failed job",
        detail: typeof job.job_id === "string" ? job.job_id : "—",
        at: job.last_event_timestamp,
      });
    }

    for (const job of [...(p.active_jobs || []), ...(p.queued_jobs || [])]) {
      const ts = Date.parse(job.last_event_timestamp);
      if (Number.isFinite(ts) && nowMs - ts > stuckMs) {
        add({
          kind: "stuck_job",
          rank: 3,
          correlation_id: cid,
          job_id: job.job_id,
          label: "Stuck job (no update)",
          detail: `${Math.round((nowMs - ts) / 1000)}s since last activity`,
          at: job.last_event_timestamp,
        });
      }
    }

    if (failedCount > 0) {
      continue;
    }

    const sigs = evs.filter((e) => e.type === "signal.created");
    for (const s of sigs) {
      const pr = String(s.priority || "medium").toLowerCase();
      if (pr !== "high" && pr !== "critical") continue;
      if (hasSuccessComplete) continue;

      add({
        kind: pr === "critical" ? "critical_signal" : "high_priority_signal",
        rank: pr === "critical" ? 0 : 2,
        correlation_id: cid,
        label: pr === "critical" ? "Critical signal — not completed" : "High-priority signal — not completed",
        detail: typeof s.entity_id === "string" ? s.entity_id : cid,
        at: s.timestamp || s.receivedAt,
      });
    }
  }

  items.sort((a, b) => {
    const ra = Number(a.rank);
    const rb = Number(b.rank);
    if (ra !== rb) return ra - rb;
    const ta = Date.parse(String(a.at || "")) || 0;
    const tb = Date.parse(String(b.at || "")) || 0;
    return tb - ta;
  });

  return items;
}

/**
 * Items that should surface in the primary alert badge (most urgent).
 * @param {Record<string, unknown>[]} items
 * @returns {number}
 */
export function countUrgentAttention(items) {
  if (!Array.isArray(items)) return 0;
  return items.filter((i) => Number(i.rank) <= 1).length;
}
