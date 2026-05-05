import logging
from typing import Callable, Dict, List, Optional

from ..core.enums import RequestType, AgentType, TaskStatus
from ..core.dtos import ChatRequest, AgentTaskInfo, AgentControllerResult, AgentResponseInfo
from ..core.exceptions import UnsupportedRequestTypeException
from .agent_executor import AgentExecutor
from .llm_service import LLMService

logger = logging.getLogger(__name__)


EXECUTE_CHAIN_MAP: Dict[RequestType, List[AgentType]] = {
    RequestType.LOCAL_IMAGE: [
        AgentType.IMAGEAGENT,
        AgentType.TREENODEAGENT,
        AgentType.GENERATEAGENT,
    ],
    RequestType.LOCAL_TEXT: [
        AgentType.INTENTAGENT,
        AgentType.TREENODEAGENT,
        AgentType.GENERATEAGENT,
    ],
    RequestType.LOCAL_EXPRESSION: [
        AgentType.INTENTAGENT,
        AgentType.TREENODEAGENT,
        AgentType.GENERATEAGENT,
    ],
    RequestType.GLOBAL_TEXT: [
        AgentType.INTENTAGENT,
        AgentType.GENERATEAGENT,
    ],
}


class AgentController:

    def __init__(self, report_handler: Optional[Callable] = None):
        self.llm_service = LLMService()
        self.executor = AgentExecutor(
            llm_service=self.llm_service,
            report_handler=report_handler,
        )
        logger.info("AgentController initialized")

    @staticmethod
    def get_execute_chain(request_type: RequestType) -> Optional[List[AgentType]]:
        return EXECUTE_CHAIN_MAP.get(request_type)

    def handle_agent_task(self, chat_request: ChatRequest, report_handler: Optional[Callable] = None) -> AgentControllerResult:
        try:
            if report_handler:
                self.executor.report_handler = report_handler

            execute_chain = self.get_execute_chain(chat_request.request_type)
            if execute_chain is None:
                return AgentControllerResult(
                    success=False,
                    request_id=chat_request.request_id,
                    status=TaskStatus.FAILED,
                    error_message=f"Unsupported request type: {chat_request.request_type}",
                )

            if chat_request.requery_id and chat_request.requery_answer:
                return self._handle_requery_flow(chat_request, execute_chain)

            return self._handle_normal_flow(chat_request, execute_chain)

        except Exception as e:
            logger.error(f"AgentController error: {e}", exc_info=True)
            return AgentControllerResult(
                success=False,
                request_id=chat_request.request_id,
                status=TaskStatus.FAILED,
                error_message=str(e),
            )

    def _handle_normal_flow(self, chat_request: ChatRequest, execute_chain: List[AgentType]) -> AgentControllerResult:
        task_context = AgentTaskInfo(
            task_id=chat_request.task_id or "",
            request_type=chat_request.request_type,
            user_input=chat_request.content,
            project_type=chat_request.extra_params.get("project_type"),
            file_path=chat_request.extra_params.get("file_path"),
        )

        response = self.executor.execute_chain(execute_chain, chat_request, task_context)

        return self._build_result(chat_request, response, task_context)

    def _handle_requery_flow(self, chat_request: ChatRequest, execute_chain: List[AgentType]) -> AgentControllerResult:
        response = self.executor.handle_requery(chat_request)

        task_context = AgentTaskInfo(
            task_id=chat_request.task_id or "",
            request_type=chat_request.request_type,
            user_input=chat_request.content,
        )

        return self._build_result(chat_request, response, task_context)

    def _build_result(
        self,
        chat_request: ChatRequest,
        response: AgentResponseInfo,
        task_context: AgentTaskInfo,
    ) -> AgentControllerResult:
        if response.status.value == "failed":
            return AgentControllerResult(
                success=False,
                task_id=chat_request.task_id,
                request_id=chat_request.request_id,
                status=TaskStatus.FAILED,
                error_message=response.error_message,
                thinking_log=response.thinking_process,
                progress=response.progress,
            )

        if response.status.value == "requery":
            return AgentControllerResult(
                success=True,
                task_id=chat_request.task_id,
                request_id=chat_request.request_id,
                status=TaskStatus.REQUERY,
                requery_question=response.requery_question,
                requery_id=response.requery_id,
                thinking_log=response.thinking_process,
                progress=response.progress,
            )

        dsl_structure = task_context.dsl_structure
        if not dsl_structure and task_context.intermediate_results.get("tree_node_agent"):
            dsl_structure = task_context.intermediate_results["tree_node_agent"].get("data")

        extracted_text = task_context.extracted_text
        if not extracted_text and task_context.intermediate_results.get("image_agent"):
            extracted_text = task_context.intermediate_results["image_agent"].get("data", {}).get("raw_text", "")

        return AgentControllerResult(
            success=True,
            task_id=chat_request.task_id,
            request_id=chat_request.request_id,
            status=TaskStatus.COMPLETED,
            data={
                "intermediate_results": {
                    k: v.get("data") for k, v in task_context.intermediate_results.items()
                },
                "extracted_text": extracted_text,
            },
            dsl_structure=dsl_structure,
            thinking_log=response.thinking_process,
            progress=1.0,
        )
