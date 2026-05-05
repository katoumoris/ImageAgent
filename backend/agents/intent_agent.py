import json
import re
from typing import Any, Dict

from .base import AgentRunner
from ..core.enums import AgentType
from ..core.dtos import AgentTaskInfo


class IntentAgent(AgentRunner):

    def __init__(self, llm_service=None):
        super().__init__(AgentType.INTENTAGENT, llm_service)

    def get_system_prompt(self, context: AgentTaskInfo) -> str:
        return """You are an Intent Analysis Agent specialized in document understanding tasks.
Your job is to analyze user input and determine:
1. The user's primary intent (recognize, modify, generate, query, delete, add)
2. The target entity type (field, table, section, structure, format)
3. Any specific parameters mentioned

Output your analysis in strictly valid JSON format:
{
    "intent": "recognize|modify|generate|query|delete|add",
    "target_type": "field|table|section|structure|format|all",
    "target_name": "name of the target or null",
    "parameters": {},
    "confidence": 0.0-1.0,
    "reasoning": "brief explanation",
    "progress": 0.2
}

If the user's intent is unclear, set "__requery__": true and provide a clarifying question in "requery_question".
"""

    def get_user_prompt(self, context: AgentTaskInfo) -> str:
        dsl_summary = ""
        if context.dsl_structure:
            dsl_summary = f"\n\nCurrent DSL Structure context:\n{json.dumps(context.dsl_structure, ensure_ascii=False, indent=2)[:2000]}"

        extracted_context = ""
        if context.extracted_text:
            extracted_context = f"\n\nPreviously extracted text:\n{context.extracted_text[:1500]}"

        return f"User Input: {context.user_input}{dsl_summary}{extracted_context}"

    def parse_response(self, raw_response: str, context: AgentTaskInfo) -> Dict[str, Any]:
        try:
            json_match = re.search(r'\{[\s\S]*\}', raw_response)
            if json_match:
                return json.loads(json_match.group())
            return {"intent": "query", "target_type": "all", "parameters": {}, "confidence": 0.5, "progress": 0.2}
        except json.JSONDecodeError:
            return {"intent": "query", "target_type": "all", "parameters": {}, "confidence": 0.3, "progress": 0.2}
