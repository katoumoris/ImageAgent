import json
import re
from typing import Any, Dict

from .base import AgentRunner
from ..core.enums import AgentType, ProjectType
from ..core.dtos import AgentTaskInfo


class GenerateAgent(AgentRunner):

    def __init__(self, llm_service=None, project_type: str = ProjectType.DSL.value):
        super().__init__(AgentType.GENERATEAGENT, llm_service)
        self.project_type = project_type

    def get_system_prompt(self, context: AgentTaskInfo) -> str:
        if self.project_type == ProjectType.PDF.value:
            return self._get_pdf_prompt()
        elif self.project_type == ProjectType.XML.value:
            return self._get_xml_prompt()
        elif self.project_type == ProjectType.IMAGE.value:
            return self._get_image_render_prompt()
        else:
            return self._get_dsl_prompt()

    def _get_dsl_prompt(self) -> str:
        return """You are a DSL Content Generator Agent. Your task is to generate or modify DSL structure 
based on user instructions and existing DSL content.

When adding nodes:
- Generate unique IDs
- Set appropriate data types
- Maintain proper hierarchy

When modifying nodes:
- Preserve unchanged fields
- Update only specified attributes

When deleting nodes:
- Remove the node and all its children
- Clean up relations

Output valid JSON:
{
    "action": "generated|modified|deleted",
    "changes": [
        {
            "operation": "add|update|delete",
            "node_id": "affected node id",
            "changes": {}
        }
    ],
    "updated_dsl": { ... complete updated DSL structure ... },
    "summary": "Description of changes made",
    "progress": 1.0
}
"""

    def _get_pdf_prompt(self) -> str:
        return """You are a PDF Content Generator Agent. Convert DSL structure into PDF layout instructions.
Output JSON with layout specifications for PDF rendering."""

    def _get_xml_prompt(self) -> str:
        return """You are an XML Content Generator Agent. Convert DSL structure into structured XML format.
Output JSON with the XML representation."""

    def _get_image_render_prompt(self) -> str:
        return """You are an Image Render Generator Agent. Convert DSL structure into image rendering instructions.
Output JSON with rendering specifications."""

    def get_user_prompt(self, context: AgentTaskInfo) -> str:
        dsl_json = ""
        if context.dsl_structure:
            dsl_json = json.dumps(context.dsl_structure, ensure_ascii=False, indent=2)[:6000]
        elif context.intermediate_results.get("tree_node_agent"):
            tn_data = context.intermediate_results["tree_node_agent"].get("data", {})
            dsl_json = json.dumps(tn_data, ensure_ascii=False, indent=2)[:6000]

        intent_info = ""
        if context.intermediate_results.get("intent_agent"):
            intent_info = json.dumps(
                context.intermediate_results["intent_agent"].get("data", {}),
                ensure_ascii=False,
            )

        return f"""User Request: {context.user_input}

Current DSL Structure:
{dsl_json}

Intent Analysis: {intent_info}

Target Format: {self.project_type}

Generate or modify content according to user instructions."""

    def parse_response(self, raw_response: str, context: AgentTaskInfo) -> Dict[str, Any]:
        try:
            json_match = re.search(r'\{[\s\S]*\}', raw_response)
            if json_match:
                data = json.loads(json_match.group())
                data["progress"] = 1.0
                return data
            return {"action": "generated", "changes": [], "progress": 1.0}
        except json.JSONDecodeError:
            return {"action": "generated", "changes": [], "progress": 1.0}
