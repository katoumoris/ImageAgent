import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from backend.services.llm_service import LLMService
from backend.core.monk_data import (
    get_mock_intent_response,
    get_mock_image_response,
    get_mock_treenode_response,
    get_mock_generate_response,
)


class TestLLMServiceSimulation:

    def setup_method(self):
        self.service = LLMService()

    def test_simulate_intent_agent(self):
        result = self.service._simulate_response("system prompt", "user query", "intent_agent")
        data = json.loads(result)
        assert data["intent"] == "recognize"
        assert data["confidence"] == 0.9
        assert isinstance(data["reasoning"], str)

    def test_simulate_image_agent_invoice(self):
        result = self.service._simulate_response("system prompt", "recognize this invoice", "image_agent")
        data = json.loads(result)
        assert data["document_type"] == "invoice"
        assert len(data["elements"]) == 7
        assert len(data["tables"]) == 1
        assert "raw_text" in data

    def test_simulate_image_agent_receipt(self):
        result = self.service._simulate_response("system prompt", "receipt document", "image_agent")
        data = json.loads(result)
        assert data["document_type"] == "receipt"
        assert len(data["elements"]) == 3

    def test_simulate_image_agent_contract(self):
        result = self.service._simulate_response("system prompt", "contract agreement document", "image_agent")
        data = json.loads(result)
        assert data["document_type"] == "contract"
        assert data["metadata"]["page_count"] == 3
        assert data["metadata"]["has_stamp"] is True

    def test_simulate_treenode_agent(self):
        result = self.service._simulate_response("system prompt", "build tree", "tree_node_agent")
        data = json.loads(result)
        assert "nodes" in data
        assert "relations" in data
        assert len(data["nodes"]) == 20
        assert "document" in data

    def test_simulate_generate_agent(self):
        result = self.service._simulate_response("system prompt", "generate output", "generate_agent")
        data = json.loads(result)
        assert data["action"] == "generated"
        assert data["summary"] is not None
        assert data["progress"] == 1.0

    def test_simulate_unknown_agent(self):
        result = self.service._simulate_response("system prompt", "query", "unknown_agent")
        data = json.loads(result)
        assert "response" in data
        assert data["progress"] == 1.0

    def test_simulate_response_is_always_valid_json(self):
        agent_types = ["intent_agent", "image_agent", "tree_node_agent", "generate_agent", "unknown"]
        for agent_type in agent_types:
            result = self.service._simulate_response("test", "test", agent_type)
            data = json.loads(result)
            assert isinstance(data, dict), f"Invalid JSON for {agent_type}"

    def test_simulate_image_agent_elements_have_positions(self):
        result = self.service._simulate_response("", "recognize this invoice", "image_agent")
        data = json.loads(result)
        for elem in data["elements"]:
            assert "position" in elem
            assert "x" in elem["position"]
            assert "y" in elem["position"]
            assert "confidence" in elem

    def test_simulate_treenode_nodes_are_editable(self):
        result = self.service._simulate_response("", "build tree", "tree_node_agent")
        data = json.loads(result)
        for node in data["nodes"]:
            assert isinstance(node["editable"], bool)
            assert isinstance(node["required"], bool)

    def test_simulate_treenode_document_metadata(self):
        result = self.service._simulate_response("", "build tree", "tree_node_agent")
        data = json.loads(result)
        doc = data["document"]
        assert doc["type"] == "invoice"
        assert doc["metadata"]["title"] == "Invoice INV-2024-001"
        assert doc["metadata"]["language"] == "en"
