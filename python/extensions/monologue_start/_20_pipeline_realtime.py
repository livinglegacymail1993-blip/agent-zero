from python.helpers.extension import Extension
from agent import LoopData
from python.helpers.realtime_pipeline_emit import emit_signal_and_job_created


class PipelineRealtime(Extension):
    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        ctx = getattr(self.agent.context, "id", None)
        context_id = ctx if isinstance(ctx, str) and ctx.strip() else None
        await emit_signal_and_job_created(loop_data, context_id=context_id)
