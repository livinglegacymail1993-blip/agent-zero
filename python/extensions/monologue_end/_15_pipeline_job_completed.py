from python.helpers.extension import Extension
from agent import LoopData
from python.helpers.realtime_pipeline_emit import emit_job_completed


class PipelineJobCompleted(Extension):
    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        if getattr(loop_data, "pipeline_cancelled", False):
            return
        await emit_job_completed(loop_data, failed=False)
