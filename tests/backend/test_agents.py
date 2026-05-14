import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from backend.agents.base import AgentRunner, AgentException
from backend.agents.intent_agent import IntentAgent
from backend.agents.image_agent import ImageAgent
from backend.agents.tree_node_agent import TreeNodeAgent
from backend.agents.generate_agent import GenerateAgent
from backend.core.dtos import AgentTaskInfo
from backend.core.enums import AgentType


class TestAgentRunnerBase:

    def test_agent_runner_is_abstract(self):
        assert hasattr(AgentRunner, "get_system_prompt")
        assert hasattr(AgentRunner, "get_user_prompt")
        assert hasattr(AgentRunner, "parse_response")

    def test_agent_runner_run_raises_exception_without_llm(self):
        agent = IntentAgent(llm_service=None)
        task_info = AgentTaskInfo(
            task_id="task-1",
            request_type="local_image",
            user_input="test",
        )
        import pytest
        with pytest.raises(AgentException, match="LLM service not initialized"):
            agent.run(task_info)


class TestIntentAgent:

    def setup_method(self):
        self.agent = IntentAgent(llm_service=None)

    def test_agent_type(self):
        assert self.agent.agent_type == AgentType.INTENTAGENT

    def test_get_system_prompt_returns_string(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="test")
        prompt = self.agent.get_system_prompt(ctx)
        assert isinstance(prompt, str)
        assert len(prompt) > 0

    def test_get_user_prompt_includes_input(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="Recognize invoice")
        prompt = self.agent.get_user_prompt(ctx)
        assert "Recognize invoice" in prompt

    def test_get_user_prompt_with_dsl_context(self):
        ctx = AgentTaskInfo(
            task_id="t1",
            request_type="local_image",
            user_input="test",
            dsl_structure={"key": "value"},
        )
        prompt = self.agent.get_user_prompt(ctx)
        assert "DSL Structure" in prompt

    def test_parse_response_valid_json(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="test")
        raw = '{"intent": "recognize", "confidence": 0.95, "progress": 0.2}'
        result = self.agent.parse_response(raw, ctx)
        assert result["intent"] == "recognize"
        assert result["confidence"] == 0.95

    def test_parse_response_invalid_json(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="test")
        raw = "not json at all"
        result = self.agent.parse_response(raw, ctx)
        assert "intent" in result


class TestImageAgent:

    def setup_method(self):
        self.agent = ImageAgent(llm_service=None)

    def test_agent_type(self):
        assert self.agent.agent_type == AgentType.IMAGEAGENT

    def test_get_system_prompt_returns_string(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="test")
        prompt = self.agent.get_system_prompt(ctx)
        assert isinstance(prompt, str)
        assert "document" in prompt.lower()

    def test_get_user_prompt_without_input(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="")
        prompt = self.agent.get_user_prompt(ctx)
        assert "analyze" in prompt.lower()

    def test_get_user_prompt_with_input(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="Find the invoice number")
        prompt = self.agent.get_user_prompt(ctx)
        assert "Find the invoice number" in prompt

    def test_parse_response_valid_json(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="test")
        raw = '{"document_type": "invoice", "elements": [], "tables": [], "metadata": {}, "progress": 0.6}'
        result = self.agent.parse_response(raw, ctx)
        assert result["document_type"] == "invoice"

    def test_parse_response_invalid_json(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="test")
        raw = "garbage"
        result = self.agent.parse_response(raw, ctx)
        assert result["document_type"] == "unknown"


class TestTreeNodeAgent:

    def setup_method(self):
        self.agent = TreeNodeAgent(llm_service=None)

    def test_agent_type(self):
        assert self.agent.agent_type == AgentType.TREENODEAGENT

    def test_get_system_prompt_returns_string(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="test")
        prompt = self.agent.get_system_prompt(ctx)
        assert isinstance(prompt, str)
        assert "DSL" in prompt or "node" in prompt.lower()

    def test_get_user_prompt_with_intermediate_data(self):
        ctx = AgentTaskInfo(
            task_id="t1",
            request_type="local_image",
            user_input="test",
            intermediate_results={
                "image_agent": {"data": {"document_type": "invoice"}}
            },
        )
        prompt = self.agent.get_user_prompt(ctx)
        assert "invoice" in prompt

    def test_parse_response_valid_json(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="test")
        raw = '{"document": {"type": "invoice"}, "nodes": [], "relations": [], "progress": 0.8}'
        result = self.agent.parse_response(raw, ctx)
        assert result["progress"] == 0.8

    def test_parse_response_invalid_json(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="test")
        raw = "garbage"
        result = self.agent.parse_response(raw, ctx)
        assert "nodes" in result
        assert "relations" in result


class TestGenerateAgent:

    def setup_method(self):
        self.agent = GenerateAgent(llm_service=None)

    def test_agent_type(self):
        assert self.agent.agent_type == AgentType.GENERATEAGENT

    def test_get_system_prompt_dsl_default(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="test")
        prompt = self.agent.get_system_prompt(ctx)
        assert "DSL" in prompt

    def test_get_user_prompt_with_dsl_structure(self):
        ctx = AgentTaskInfo(
            task_id="t1",
            request_type="local_image",
            user_input="test",
            dsl_structure={"document": {"type": "invoice"}},
        )
        prompt = self.agent.get_user_prompt(ctx)
        assert "invoice" in prompt

    def test_parse_response_valid_json(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="test")
        raw = '{"action": "generated", "changes": [], "summary": "done", "progress": 0.5}'
        result = self.agent.parse_response(raw, ctx)
        assert result["progress"] == 1.0

    def test_parse_response_invalid_json(self):
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="test")
        raw = "garbage"
        result = self.agent.parse_response(raw, ctx)
        assert result["action"] == "generated"
        assert result["progress"] == 1.0

    def test_project_type_pdf(self):
        agent = GenerateAgent(llm_service=None, project_type="pdf")
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="test")
        prompt = agent.get_system_prompt(ctx)
        assert "PDF" in prompt

    def test_project_type_image(self):
        agent = GenerateAgent(llm_service=None, project_type="image")
        ctx = AgentTaskInfo(task_id="t1", request_type="local_image", user_input="test")
        prompt = agent.get_system_prompt(ctx)
        assert "Render" in prompt
