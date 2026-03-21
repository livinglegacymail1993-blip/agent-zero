/**
 * Derived realtime view: pipelines (correlation groups) with job buckets and module progress.
 * Pure reducer — sync-store keeps raw `realtimeEvents`; this layer is computed on top.
 */

export const RT = {
  SIGNAL_CREATED: "signal.created",
  JOB_CREATED: "job.created",
  MODULE_EXECUTED: "module.executed",
  JOB_COMPLETED: "job.completed",
};

const BUCKET = {
  QUEUED: "queued",
  RUNNING: "running",
  COMPLETED: "completed",
  FAILED: "failed",
};

/** @typedef {{ completed_count: number, last_module_entity_id: string | null, last_tool_name: string | null }} ModuleProgress */

/** @typedef {{
 *   job_id: string,
 *   correlation_id: string,
 *   signal_id: string | null,
 *   current_stage: string,
 *   bucket: string,
 *   last_event_timestamp: string,
 *   module_progress: ModuleProgress,
 * }} PipelineJob */

/** @typedef {{
 *   correlation_id: string,
 *   signal_id: string | null,
 *   last_event_timestamp: string | null,
 *   jobsById: Record<string, PipelineJob>,
 *   active_jobs: PipelineJob[],
 *   queued_jobs: PipelineJob[],
 *   failed_jobs: PipelineJob[],
 *   completed_jobs: PipelineJob[],
 * }} PipelineView */

/** @typedef {{ pipelines: Record<string, PipelineView> }} RealtimePipelineState */

/**
 * @returns {RealtimePipelineState}
 */
export function createEmptyRealtimePipelineState() {
  return { pipelines: {} };
}

/**
 * @param {PipelineJob[]} list
 * @returns {PipelineJob[]}
 */
function sortJobsByTimeDesc(list) {
  return [...list].sort((a, b) => {
    const ta = Date.parse(a.last_event_timestamp) || 0;
    const tb = Date.parse(b.last_event_timestamp) || 0;
    return tb - ta;
  });
}

/**
 * @param {PipelineView} pipeline
 */
function recomputeBuckets(pipeline) {
  const jobs = Object.values(pipeline.jobsById);
  pipeline.active_jobs = sortJobsByTimeDesc(jobs.filter((j) => j.bucket === BUCKET.RUNNING));
  pipeline.queued_jobs = sortJobsByTimeDesc(jobs.filter((j) => j.bucket === BUCKET.QUEUED));
  pipeline.failed_jobs = sortJobsByTimeDesc(jobs.filter((j) => j.bucket === BUCKET.FAILED));
  pipeline.completed_jobs = sortJobsByTimeDesc(jobs.filter((j) => j.bucket === BUCKET.COMPLETED));
}

/**
 * @param {PipelineView | undefined} oldPl
 * @param {string} correlationId
 * @returns {PipelineView}
 */
function clonePipelineForUpdate(oldPl, correlationId) {
  if (!oldPl) {
    return {
      correlation_id: correlationId,
      signal_id: null,
      last_event_timestamp: null,
      jobsById: {},
      active_jobs: [],
      queued_jobs: [],
      failed_jobs: [],
      completed_jobs: [],
    };
  }
  return {
    ...oldPl,
    jobsById: Object.fromEntries(
      Object.entries(oldPl.jobsById).map(([k, j]) => [
        k,
        {
          ...j,
          module_progress: { ...j.module_progress },
        },
      ]),
    ),
  };
}

/**
 * @param {RealtimePipelineState} prev
 * @param {Record<string, any>} entry Normalized realtime entry (sync-store ring item)
 * @returns {RealtimePipelineState}
 */
export function reduceRealtimePipelineState(prev, entry) {
  const correlationId =
    typeof entry.correlation_id === "string" && entry.correlation_id.trim()
      ? entry.correlation_id.trim()
      : null;
  if (!correlationId) {
    return prev;
  }

  const ts =
    typeof entry.timestamp === "string" && entry.timestamp.trim()
      ? entry.timestamp.trim()
      : typeof entry.receivedAt === "string"
        ? entry.receivedAt
        : new Date().toISOString();

  const type = typeof entry.type === "string" ? entry.type : "";

  const state = {
    pipelines: { ...prev.pipelines },
  };

  const pipeline = clonePipelineForUpdate(prev.pipelines[correlationId], correlationId);
  state.pipelines[correlationId] = pipeline;

  if (!pipeline.last_event_timestamp || ts >= pipeline.last_event_timestamp) {
    pipeline.last_event_timestamp = ts;
  }

  if (type === RT.SIGNAL_CREATED && entry.entity_type === "signal") {
    if (entry.entity_id) {
      pipeline.signal_id = entry.entity_id;
    }
    recomputeBuckets(pipeline);
    return state;
  }

  if (type === RT.JOB_CREATED && entry.entity_type === "job") {
    const jobId = entry.entity_id;
    if (jobId) {
      const signalParent =
        entry.parent_id != null && typeof entry.parent_id === "string"
          ? entry.parent_id
          : pipeline.signal_id;
      const stage = typeof entry.lifecycle_stage === "string" ? entry.lifecycle_stage : "created";
      pipeline.jobsById[jobId] = {
        job_id: jobId,
        correlation_id: correlationId,
        signal_id: signalParent,
        current_stage: stage,
        bucket: BUCKET.QUEUED,
        last_event_timestamp: ts,
        module_progress: {
          completed_count: 0,
          last_module_entity_id: null,
          last_tool_name: null,
        },
      };
    }
    recomputeBuckets(pipeline);
    return state;
  }

  if (type === RT.MODULE_EXECUTED && entry.entity_type === "module") {
    const jobId =
      entry.parent_id != null && typeof entry.parent_id === "string" ? entry.parent_id.trim() : null;
    if (jobId && pipeline.jobsById[jobId]) {
      const job = pipeline.jobsById[jobId];
      job.module_progress.completed_count += 1;
      if (typeof entry.entity_id === "string") {
        job.module_progress.last_module_entity_id = entry.entity_id;
      }
      const tool = entry.payload && typeof entry.payload.tool_name === "string" ? entry.payload.tool_name : null;
      if (tool) {
        job.module_progress.last_tool_name = tool;
      }
      job.last_event_timestamp = ts;
      job.current_stage = typeof entry.lifecycle_stage === "string" ? entry.lifecycle_stage : "completed";
      if (job.bucket === BUCKET.QUEUED) {
        job.bucket = BUCKET.RUNNING;
      }
    }
    recomputeBuckets(pipeline);
    return state;
  }

  if (type === RT.JOB_COMPLETED && entry.entity_type === "job") {
    const jobId = entry.entity_id;
    if (jobId && pipeline.jobsById[jobId]) {
      const job = pipeline.jobsById[jobId];
      const failed =
        entry.lifecycle_stage === "failed" ||
        (typeof entry.lifecycle_stage === "string" && entry.lifecycle_stage.toLowerCase() === "failed");
      job.bucket = failed ? BUCKET.FAILED : BUCKET.COMPLETED;
      job.last_event_timestamp = ts;
      job.current_stage = entry.lifecycle_stage || (failed ? "failed" : "completed");
    }
    recomputeBuckets(pipeline);
    return state;
  }

  recomputeBuckets(pipeline);
  return state;
}
