import logging
from typing import Any, Callable, Dict, List, Optional

from ..core.enums import AgentType, AgentStatus, ProjectType
from ..core.dtos import AgentTaskInfo, AgentResponseInfo
from ..core.exceptions import AgentException
from ..agents import IntentAgent, ImageAgent, TreeNodeAgent, GenerateAgent
from ..agents.base import AgentRunner
from .requery_manager import RequeryManager

logger = logging.getLogger(__name__)


class AgentExecutor:

    def __init__(self, llm_service=None, report_handler: Optional[Callable] = None):
        self.llm_service = llm_service
        self.report_handler = report_handler
        self.requery_manager = RequeryManager()
        self._agent_cache: Dict[str, AgentRunner] = {}

    def get_execute_agent(self, agent_type: AgentType, project_type: Optional[str] = None) -> AgentRunner:
        cache_key = f"{agent_type.value}_{project_type or 'default'}"
        if cache_key in self._agent_cache:
            return self._agent_cache[cache_key]

        agent_map = {
            AgentType.INTENTAGENT: IntentAgent,
            AgentType.IMAGEAGENT: ImageAgent,
            AgentType.TREENODEAGENT: TreeNodeAgent,
            AgentType.GENERATEAGENT: GenerateAgent,
        }

        agent_cls = agent_map.get(agent_type)
        if agent_cls is None:
            raise AgentException(f"Unknown agent type: {agent_type}")

        if agent_type == AgentType.GENERATEAGENT:
            agent = agent_cls(llm_service=self.llm_service, project_type=project_type or ProjectType.DSL.value)
        else:
            agent = agent_cls(llm_service=self.llm_service)

        self._agent_cache[cache_key] = agent
        return agent

    def execute_chain(
        self,
        agent_chain: List[AgentType],
        chat_request,
        context: Optional[AgentTaskInfo] = None,
    ) -> AgentResponseInfo:
        if context is None:
            from ..core.dtos import AgentTaskInfo
            context = AgentTaskInfo(
                task_id=chat_request.task_id or "",
                request_type=chat_request.request_type,
                user_input=chat_request.content,
            )

        project_type = chat_request.extra_params.get("project_type")
        accumulated_thinking: List[str] = []
        last_response = None

        for i, agent_type in enumerate(agent_chain):
            try:
                agent = self.get_execute_agent(agent_type, project_type)
                self._report_progress(context.task_id, (i / len(agent_chain)) * 100)

                response = agent.run(context)
                accumulated_thinking.extend(response.thinking_process)

                if response.status == AgentStatus.FAILED:
                    self._report_error(context.task_id, response.error_message or "Agent execution failed")
                    return AgentResponseInfo(
                        agent_type=agent_type,
                        status=AgentStatus.FAILED,
                        error_message=response.error_message,
                        thinking_process=accumulated_thinking,
                        progress=response.progress,
                    )

                if response.status == AgentStatus.REQUERY:
                    requery_id = self.requery_manager.create_requery(
                        task_id=context.task_id,
                        question=response.requery_question or "Please provide more information",
                        context={
                            "task_info": context,
                            "intermediate_results": context.intermediate_results,
                        },
                        remaining_chain=agent_chain[i + 1:],
                        current_index=i,
                    )
                    response.requery_id = requery_id
                    response.thinking_process = accumulated_thinking
                    return response

                context.intermediate_results[agent_type.value] = {
                    "data": response.data,
                    "status": response.status.value,
                }

                if agent_type == AgentType.IMAGEAGENT and response.data:
                    context.extracted_text = response.data.get("raw_text", "")
                if agent_type == AgentType.TREENODEAGENT and response.data:
                    context.dsl_structure = response.data

                last_response = response

            except Exception as e:
                logger.error(f"Agent {agent_type.value} execution error: {e}", exc_info=True)
                self._report_error(context.task_id, str(e))
                return AgentResponseInfo(
                    agent_type=agent_type,
                    status=AgentStatus.FAILED,
                    error_message=str(e),
                    thinking_process=accumulated_thinking,
                )

        if last_response:
            last_response.thinking_process = accumulated_thinking
            return last_response

        return AgentResponseInfo(
            agent_type=agent_chain[-1] if agent_chain else AgentType.INTENTAGENT,
            status=AgentStatus.SUCCESS,
            thinking_process=accumulated_thinking,
            progress=1.0,
        )

    def handle_requery(self, chat_request) -> AgentResponseInfo:
        requery_id = chat_request.requery_id
        if not requery_id:
            return AgentResponseInfo(
                agent_type=AgentType.INTENTAGENT,
                status=AgentStatus.FAILED,
                error_message="No requery_id provided",
            )

        requery_data = self.requery_manager.answer_requery(requery_id, chat_request.requery_answer or "")
        if requery_data is None:
            return AgentResponseInfo(
                agent_type=AgentType.INTENTAGENT,
                status=AgentStatus.FAILED,
                error_message=f"Requery {requery_id} not found or expired",
            )

        task_info: AgentTaskInfo = requery_data["context"]["task_info"]
        task_info.user_input = f"{task_info.user_input}\n[User Response]: {chat_request.requery_answer}"

        remaining_chain: List[AgentType] = requery_data["remaining_chain"]

        if not remaining_chain:
            self.requery_manager.remove_requery(requery_id)
            return AgentResponseInfo(
                agent_type=AgentType.INTENTAGENT,
                status=AgentStatus.SUCCESS,
                data={"message": "All agents completed, no remaining chain"},
            )

        chat_request.content = task_info.user_input

        result = self.execute_chain(remaining_chain, chat_request, task_info)

        if result.status != AgentStatus.REQUERY:
            self.requery_manager.remove_requery(requery_id)

        return result

    def _report_progress(self, task_id: str, progress: float):
        if self.report_handler:
            try:
                self.report_handler({
                    "type": "progress",
                    "task_id": task_id,
                    "data": {"progress": progress},
                })
            except Exception as e:
                logger.warning(f"Report handler error: {e}")

    def _report_error(self, task_id: str, error: str):
        if self.report_handler:
            try:
                self.report_handler({
                    "type": "error",
                    "task_id": task_id,
                    "data": {"error": error},
                })
            except Exception as e:
                logger.warning(f"Report handler error: {e}")
