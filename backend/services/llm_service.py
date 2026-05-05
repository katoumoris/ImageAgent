import json
import logging
import base64
from typing import Any, Dict, List, Optional

from openai import OpenAI

from ..config import LLM_CONFIG
from ..core.exceptions import LLMServiceException
from ..core.enums import AgentType

logger = logging.getLogger(__name__)


class LLMService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.provider = LLM_CONFIG["provider"]
        self.model = LLM_CONFIG["model"]
        self.vision_model = LLM_CONFIG.get("vision_model", self.model)
        self.temperature = LLM_CONFIG["temperature"]
        self.max_tokens = LLM_CONFIG["max_tokens"]

        api_key = LLM_CONFIG.get("api_key", "")
        base_url = LLM_CONFIG.get("base_url", "https://api.openai.com/v1")

        if api_key:
            self.client = OpenAI(api_key=api_key, base_url=base_url)
        else:
            self.client = None
            logger.warning("No LLM API key configured. Running in simulation mode.")

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        agent_type: str = "",
        temperature: Optional[float] = None,
    ) -> str:
        if self.client is None:
            return self._simulate_response(system_prompt, user_prompt, agent_type)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature or self.temperature,
                max_tokens=self.max_tokens,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"LLM chat call failed: {e}")
            raise LLMServiceException(f"LLM call failed: {str(e)}")

    def chat_with_image(
        self,
        system_prompt: str,
        user_prompt: str,
        image_path: str,
    ) -> str:
        if self.client is None:
            return self._simulate_vision_response(system_prompt, user_prompt)

        try:
            with open(image_path, "rb") as f:
                image_data = base64.b64encode(f.read()).decode("utf-8")

            ext = image_path.rsplit(".", 1)[-1].lower()
            mime_map = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}
            mime_type = mime_map.get(ext, "image/png")

            response = self.client.chat.completions.create(
                model=self.vision_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": user_prompt},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:{mime_type};base64,{image_data}"},
                            },
                        ],
                    },
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"LLM vision call failed: {e}")
            raise LLMServiceException(f"Vision LLM call failed: {str(e)}")

    def _simulate_response(self, system_prompt: str, user_prompt: str, agent_type: str) -> str:
        logger.info(f"[SIMULATION] Agent={agent_type}, prompt_len={len(user_prompt)}")

        if "intent" in agent_type.lower():
            return json.dumps({
                "intent": "recognize",
                "target_type": "all",
                "target_name": None,
                "parameters": {},
                "confidence": 0.9,
                "reasoning": "User wants to recognize document content",
                "progress": 0.2,
            }, ensure_ascii=False)

        if "image" in agent_type.lower():
            return json.dumps({
                "document_type": "invoice",
                "raw_text": "INVOICE\nInvoice No: INV-2024-001\nDate: 2024-01-15\nVendor: ABC Company\nCustomer: XYZ Corp\n\nItem | Description | Qty | Unit Price | Amount\n1 | Product A | 2 | $100.00 | $200.00\n2 | Product B | 1 | $150.00 | $150.00\n\nSubtotal: $350.00\nTax (10%): $35.00\nTotal: $385.00",
                "elements": [
                    {"id": "elem_1", "type": "field", "label": "Invoice Number", "value": "INV-2024-001", "position": {"x": 0, "y": 0, "width": 100, "height": 20}, "confidence": 0.95, "children": []},
                    {"id": "elem_2", "type": "field", "label": "Date", "value": "2024-01-15", "position": {"x": 0, "y": 20, "width": 100, "height": 20}, "confidence": 0.95, "children": []},
                    {"id": "elem_3", "type": "field", "label": "Vendor", "value": "ABC Company", "position": {"x": 0, "y": 40, "width": 100, "height": 20}, "confidence": 0.90, "children": []},
                    {"id": "elem_4", "type": "field", "label": "Customer", "value": "XYZ Corp", "position": {"x": 0, "y": 60, "width": 100, "height": 20}, "confidence": 0.90, "children": []},
                    {"id": "elem_5", "type": "field", "label": "Subtotal", "value": "$350.00", "position": {"x": 0, "y": 80, "width": 100, "height": 20}, "confidence": 0.95, "children": []},
                    {"id": "elem_6", "type": "field", "label": "Tax", "value": "$35.00", "position": {"x": 0, "y": 100, "width": 100, "height": 20}, "confidence": 0.95, "children": []},
                    {"id": "elem_7", "type": "field", "label": "Total", "value": "$385.00", "position": {"x": 0, "y": 120, "width": 100, "height": 20}, "confidence": 0.95, "children": []},
                ],
                "tables": [
                    {
                        "id": "table_1",
                        "headers": ["Item", "Description", "Qty", "Unit Price", "Amount"],
                        "rows": [
                            ["1", "Product A", "2", "$100.00", "$200.00"],
                            ["2", "Product B", "1", "$150.00", "$150.00"],
                        ],
                        "position": {"x": 0, "y": 70, "width": 500, "height": 60},
                    }
                ],
                "metadata": {"page_count": 1, "language": "en", "has_table": True, "has_stamp": False},
                "progress": 0.6,
            }, ensure_ascii=False)

        if "tree_node" in agent_type.lower():
            return json.dumps({
                "document": {"type": "invoice", "metadata": {"title": "Invoice INV-2024-001", "date": "2024-01-15", "language": "en"}},
                "nodes": [
                    {"id": "n1", "type": "section", "label": "Header", "key": "header", "value": None, "data_type": "object", "required": True, "editable": True, "position": {"x": 0, "y": 0, "width": 0, "height": 0}, "children": ["n2", "n3", "n4", "n5"], "validation": {}, "attributes": {}},
                    {"id": "n2", "type": "field", "label": "Invoice Number", "key": "invoice_number", "value": "INV-2024-001", "data_type": "string", "required": True, "editable": True, "position": {"x": 0, "y": 0, "width": 100, "height": 20}, "children": [], "validation": {}, "attributes": {}},
                    {"id": "n3", "type": "field", "label": "Date", "key": "date", "value": "2024-01-15", "data_type": "date", "required": True, "editable": True, "position": {"x": 0, "y": 20, "width": 100, "height": 20}, "children": [], "validation": {}, "attributes": {}},
                    {"id": "n4", "type": "field", "label": "Vendor", "key": "vendor", "value": "ABC Company", "data_type": "string", "required": True, "editable": True, "position": {"x": 0, "y": 40, "width": 100, "height": 20}, "children": [], "validation": {}, "attributes": {}},
                    {"id": "n5", "type": "field", "label": "Customer", "key": "customer", "value": "XYZ Corp", "data_type": "string", "required": True, "editable": True, "position": {"x": 0, "y": 60, "width": 100, "height": 20}, "children": [], "validation": {}, "attributes": {}},
                    {"id": "n6", "type": "section", "label": "Line Items", "key": "line_items", "value": None, "data_type": "array", "required": True, "editable": True, "position": {"x": 0, "y": 70, "width": 500, "height": 60}, "children": ["n7", "n8"], "validation": {}, "attributes": {}},
                    {"id": "n7", "type": "repeating_group", "label": "Item 1", "key": "item_1", "value": None, "data_type": "object", "required": False, "editable": True, "position": {"x": 0, "y": 0, "width": 0, "height": 0}, "children": ["n7a", "n7b", "n7c", "n7d"], "validation": {}, "attributes": {}},
                    {"id": "n7a", "type": "field", "label": "Description", "key": "desc", "value": "Product A", "data_type": "string", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
                    {"id": "n7b", "type": "field", "label": "Qty", "key": "qty", "value": "2", "data_type": "number", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
                    {"id": "n7c", "type": "field", "label": "Unit Price", "key": "unit_price", "value": "$100.00", "data_type": "currency", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
                    {"id": "n7d", "type": "field", "label": "Amount", "key": "amount", "value": "$200.00", "data_type": "currency", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
                    {"id": "n8", "type": "repeating_group", "label": "Item 2", "key": "item_2", "value": None, "data_type": "object", "required": False, "editable": True, "position": {}, "children": ["n8a", "n8b", "n8c", "n8d"], "validation": {}, "attributes": {}},
                    {"id": "n8a", "type": "field", "label": "Description", "key": "desc", "value": "Product B", "data_type": "string", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
                    {"id": "n8b", "type": "field", "label": "Qty", "key": "qty", "value": "1", "data_type": "number", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
                    {"id": "n8c", "type": "field", "label": "Unit Price", "key": "unit_price", "value": "$150.00", "data_type": "currency", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
                    {"id": "n8d", "type": "field", "label": "Amount", "key": "amount", "value": "$150.00", "data_type": "currency", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
                    {"id": "n9", "type": "section", "label": "Footer", "key": "footer", "value": None, "data_type": "object", "required": True, "editable": True, "position": {}, "children": ["n10", "n11", "n12"], "validation": {}, "attributes": {}},
                    {"id": "n10", "type": "field", "label": "Subtotal", "key": "subtotal", "value": "$350.00", "data_type": "currency", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
                    {"id": "n11", "type": "field", "label": "Tax", "key": "tax", "value": "$35.00", "data_type": "currency", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
                    {"id": "n12", "type": "field", "label": "Total", "key": "total", "value": "$385.00", "data_type": "currency", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
                ],
                "relations": [
                    {"parent": "n1", "child": "n2", "type": "contains"},
                    {"parent": "n1", "child": "n3", "type": "contains"},
                    {"parent": "n1", "child": "n4", "type": "contains"},
                    {"parent": "n1", "child": "n5", "type": "contains"},
                    {"parent": "n6", "child": "n7", "type": "contains"},
                    {"parent": "n6", "child": "n8", "type": "contains"},
                    {"parent": "n7", "child": "n7a", "type": "contains"},
                    {"parent": "n7", "child": "n7b", "type": "contains"},
                    {"parent": "n7", "child": "n7c", "type": "contains"},
                    {"parent": "n7", "child": "n7d", "type": "contains"},
                    {"parent": "n8", "child": "n8a", "type": "contains"},
                    {"parent": "n8", "child": "n8b", "type": "contains"},
                    {"parent": "n8", "child": "n8c", "type": "contains"},
                    {"parent": "n8", "child": "n8d", "type": "contains"},
                    {"parent": "n9", "child": "n10", "type": "contains"},
                    {"parent": "n9", "child": "n11", "type": "contains"},
                    {"parent": "n9", "child": "n12", "type": "contains"},
                ],
                "progress": 0.8,
            }, ensure_ascii=False)

        if "generate" in agent_type.lower():
            return json.dumps({
                "action": "generated",
                "changes": [],
                "summary": "DSL structure generated successfully",
                "progress": 1.0,
            }, ensure_ascii=False)

        return json.dumps({"response": "Simulated response", "progress": 1.0}, ensure_ascii=False)

    def _simulate_vision_response(self, system_prompt: str, user_prompt: str) -> str:
        return self._simulate_response(system_prompt, user_prompt, "image_agent")
