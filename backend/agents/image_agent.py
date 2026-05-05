import json
import re
import base64
from typing import Any, Dict

from .base import AgentRunner
from ..core.enums import AgentType
from ..core.dtos import AgentTaskInfo


class ImageAgent(AgentRunner):

    def __init__(self, llm_service=None):
        super().__init__(AgentType.IMAGEAGENT, llm_service)

    def get_system_prompt(self, context: AgentTaskInfo) -> str:
        return """You are an Image/PDF Document Analysis Agent specialized in extracting structured content from invoice 
and document images. Your task is to:

1. Perform OCR-like text recognition from the provided image
2. Identify key structural elements (tables, headers, fields, line items)
3. Extract all text content with positional awareness
4. Classify recognized elements by type (invoice_number, date, amount, vendor, items, totals, etc.)

Output your analysis in strictly valid JSON format:
{
    "document_type": "invoice|receipt|contract|form|other",
    "raw_text": "all extracted text",
    "elements": [
        {
            "id": "elem_1",
            "type": "field|table|header|section|line_item",
            "label": "element label",
            "value": "element value",
            "position": {"x": 0, "y": 0, "width": 0, "height": 0},
            "confidence": 0.0-1.0,
            "children": []
        }
    ],
    "tables": [
        {
            "id": "table_1",
            "headers": ["col1", "col2"],
            "rows": [["val1", "val2"]],
            "position": {"x": 0, "y": 0, "width": 0, "height": 0}
        }
    ],
    "metadata": {
        "page_count": 1,
        "language": "zh|en|mixed",
        "has_table": true|false,
        "has_stamp": true|false
    },
    "progress": 0.6
}
"""

    def get_user_prompt(self, context: AgentTaskInfo) -> str:
        prompt = "Please analyze the following document image and extract all structured content."

        if context.user_input:
            prompt = f"User instruction: {context.user_input}\n\n{prompt}"

        return prompt

    def run(self, task_info: AgentTaskInfo) -> Any:
        self._thinking_log = []
        try:
            self._log_thinking(f"[{self.agent_type.value}] Loading image for analysis...")

            if task_info.file_path and self.llm_service:
                self._log_thinking(f"[{self.agent_type.value}] Sending image to vision model...")
                system_prompt = self.get_system_prompt(task_info)
                user_prompt = self.get_user_prompt(task_info)

                raw_response = self.llm_service.chat_with_image(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    image_path=task_info.file_path,
                )
            else:
                self._log_thinking(f"[{self.agent_type.value}] No image file, using text-only mode...")
                system_prompt = self.get_system_prompt(task_info)
                user_prompt = self.get_user_prompt(task_info)
                raw_response = self._call_llm(system_prompt, user_prompt)

            self._log_thinking(f"[{self.agent_type.value}] Parsing extracted content...")
            parsed_data = self.parse_response(raw_response, task_info)
            self._log_thinking(f"[{self.agent_type.value}] Analysis complete.")

            from ..core.dtos import AgentResponseInfo
            from ..core.enums import AgentStatus
            return AgentResponseInfo(
                agent_type=self.agent_type,
                status=AgentStatus.SUCCESS,
                data=parsed_data,
                thinking_process=self._thinking_log.copy(),
                progress=parsed_data.get("progress", 0.6),
            )
        except Exception as e:
            self._log_thinking(f"[{self.agent_type.value}] Error: {str(e)}")
            from ..core.dtos import AgentResponseInfo
            from ..core.enums import AgentStatus
            return AgentResponseInfo(
                agent_type=self.agent_type,
                status=AgentStatus.FAILED,
                error_message=str(e),
                thinking_process=self._thinking_log.copy(),
            )

    def parse_response(self, raw_response: str, context: AgentTaskInfo) -> Dict[str, Any]:
        try:
            json_match = re.search(r'\{[\s\S]*\}', raw_response)
            if json_match:
                return json.loads(json_match.group())
            return {
                "document_type": "unknown",
                "raw_text": raw_response,
                "elements": [],
                "tables": [],
                "metadata": {},
                "progress": 0.6,
            }
        except json.JSONDecodeError:
            return {
                "document_type": "unknown",
                "raw_text": raw_response,
                "elements": [],
                "tables": [],
                "metadata": {},
                "progress": 0.6,
            }
