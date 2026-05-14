import json
import logging
import base64
from typing import Any, Dict, List, Optional

from openai import OpenAI

from ..config import LLM_CONFIG
from ..core.exceptions import LLMServiceException
from ..core.enums import AgentType
from ..core.monk_data import (
    get_mock_intent_response,
    get_mock_image_response,
    get_mock_treenode_response,
    get_mock_generate_response,
    get_mock_data_for_document_type,
)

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
            return get_mock_intent_response()

        if "image" in agent_type.lower():
            doc_type = "invoice"
            if "receipt" in user_prompt.lower():
                doc_type = "receipt"
            elif "contract" in user_prompt.lower() or "agreement" in user_prompt.lower():
                doc_type = "contract"
            return get_mock_image_response(doc_type)

        if "tree_node" in agent_type.lower():
            return get_mock_treenode_response()

        if "generate" in agent_type.lower():
            return get_mock_generate_response()

        return json.dumps({"response": "Simulated response", "progress": 1.0}, ensure_ascii=False)

    def _simulate_vision_response(self, system_prompt: str, user_prompt: str) -> str:
        return self._simulate_response(system_prompt, user_prompt, "image_agent")
