import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from ..core.enums import AgentType, AgentStatus
from ..core.dtos import AgentTaskInfo, AgentResponseInfo
from ..core.exceptions import AgentException

logger = logging.getLogger(__name__)


class AgentRunner(ABC):

    def __init__(self, agent_type: AgentType, llm_service=None):
        self.agent_type = agent_type
        self.llm_service = llm_service
        self._thinking_log: List[str] = []

    @abstractmethod
    def get_system_prompt(self, context: AgentTaskInfo) -> str:
        ...

    @abstractmethod
    def get_user_prompt(self, context: AgentTaskInfo) -> str:
        ...

    @abstractmethod
    def parse_response(self, raw_response: str, context: AgentTaskInfo) -> Dict[str, Any]:
        ...

    def run(self, task_info: AgentTaskInfo) -> AgentResponseInfo:
        self._thinking_log = []
        try:
            self._log_thinking(f"[{self.agent_type.value}] Starting execution...")

            system_prompt = self.get_system_prompt(task_info)
            user_prompt = self.get_user_prompt(task_info)

            self._log_thinking(f"[{self.agent_type.value}] Constructed prompts, calling LLM...")

            raw_response = self._call_llm(system_prompt, user_prompt)

            self._log_thinking(f"[{self.agent_type.value}] Received LLM response, parsing...")

            parsed_data = self.parse_response(raw_response, task_info)

            self._log_thinking(f"[{self.agent_type.value}] Parsing complete.")

            if parsed_data.get("__requery__"):
                return AgentResponseInfo(
                    agent_type=self.agent_type,
                    status=AgentStatus.REQUERY,
                    requery_question=parsed_data.get("requery_question"),
                    thinking_process=self._thinking_log.copy(),
                    progress=parsed_data.get("progress", 0.0),
                )

            return AgentResponseInfo(
                agent_type=self.agent_type,
                status=AgentStatus.SUCCESS,
                data=parsed_data,
                thinking_process=self._thinking_log.copy(),
                progress=parsed_data.get("progress", 1.0),
            )

        except AgentException:
            raise
        except Exception as e:
            logger.error(f"[{self.agent_type.value}] Execution failed: {e}", exc_info=True)
            return AgentResponseInfo(
                agent_type=self.agent_type,
                status=AgentStatus.FAILED,
                error_message=str(e),
                thinking_process=self._thinking_log.copy(),
            )

    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        if self.llm_service is None:
            raise AgentException("LLM service not initialized", self.agent_type.value)
        return self.llm_service.chat(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            agent_type=self.agent_type.value,
        )

    def _log_thinking(self, message: str):
        self._thinking_log.append(message)
        logger.info(message)

    def get_thinking_log(self) -> List[str]:
        return self._thinking_log.copy()
