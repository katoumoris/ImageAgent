import json
import re
from typing import Any, Dict

from .base import AgentRunner
from ..core.enums import AgentType
from ..core.dtos import AgentTaskInfo


class TreeNodeAgent(AgentRunner):

    def __init__(self, llm_service=None):
        super().__init__(AgentType.TREENODEAGENT, llm_service)

    def get_system_prompt(self, context: AgentTaskInfo) -> str:
        return """You are a DSL Structure Builder Agent. Your task is to convert extracted document content 
into a structured DSL (Domain Specific Language) tree representation.

The DSL structure should follow this schema:
{
    "document": {
        "type": "invoice|receipt|contract|form",
        "metadata": { "title": "", "date": "", "language": "" }
    },
    "nodes": [
        {
            "id": "unique_id",
            "type": "section|field|table|group|repeating_group",
            "label": "Display name",
            "key": "field_key",
            "value": "field value or null",
            "data_type": "string|number|date|currency|boolean",
            "required": true|false,
            "editable": true|false,
            "position": {"x": 0, "y": 0, "width": 0, "height": 0},
            "children": [],
            "validation": {"min": null, "max": null, "pattern": null},
            "attributes": {}
        }
    ],
    "relations": [
        {"parent": "parent_id", "child": "child_id", "type": "contains|references"}
    ],
    "progress": 0.8
}

For invoices, ensure you capture:
- Header section: invoice number, date, due date, vendor info, customer info
- Line items table: description, quantity, unit price, amount
- Footer section: subtotal, tax, total, payment terms
- Any stamps or annotations

Output ONLY valid JSON.
"""

    def get_user_prompt(self, context: AgentTaskInfo) -> str:
        extracted_data = ""
        if context.intermediate_results.get("image_agent"):
            extracted_data = json.dumps(
                context.intermediate_results["image_agent"].get("data", {}),
                ensure_ascii=False,
                indent=2,
            )[:4000]
        elif context.extracted_text:
            extracted_data = context.extracted_text[:4000]

        intent_info = ""
        if context.intermediate_results.get("intent_agent"):
            intent_info = json.dumps(
                context.intermediate_results["intent_agent"].get("data", {}),
                ensure_ascii=False,
            )

        return f"""Build a DSL tree structure from the following document content.

Extracted Document Content:
{extracted_data}

User Intent: {context.user_input}
Intent Analysis: {intent_info}

Generate a complete DSL structure with proper node hierarchy, field types, and relationships."""

    def parse_response(self, raw_response: str, context: AgentTaskInfo) -> Dict[str, Any]:
        try:
            json_match = re.search(r'\{[\s\S]*\}', raw_response)
            if json_match:
                data = json.loads(json_match.group())
                data["progress"] = 0.8
                return data
            return {"document": {}, "nodes": [], "relations": [], "progress": 0.8}
        except json.JSONDecodeError:
            return {"document": {}, "nodes": [], "relations": [], "progress": 0.8}
