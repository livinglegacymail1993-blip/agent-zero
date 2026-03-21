from python.helpers.extension import Extension
from agent import LoopData
from python.helpers.realtime_pipeline_emit import emit_module_executed


class PipelineModuleExecuted(Extension):
    async def execute(
        self,
        response=None,
        tool_name: str = "",
        loop_data: LoopData | None = None,
        **kwargs,
    ):
        if not loop_data or not tool_name:
            return
        await emit_module_executed(loop_data, tool_name=tool_name)
