import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from backend.core.enums import (
    AgentType,
    AgentStatus,
    RequestType,
    TaskStatus,
    ProjectType,
    ExportFormat,
    UserRole,
)


class TestAgentType:

    def test_enum_values(self):
        assert AgentType.INTENTAGENT.value == "intent_agent"
        assert AgentType.IMAGEAGENT.value == "image_agent"
        assert AgentType.TREENODEAGENT.value == "tree_node_agent"
        assert AgentType.GENERATEAGENT.value == "generate_agent"

    def test_enum_completeness(self):
        expected = {"intent_agent", "image_agent", "tree_node_agent", "generate_agent"}
        actual = {e.value for e in AgentType}
        assert actual == expected

    def test_enum_uniqueness(self):
        values = [e.value for e in AgentType]
        assert len(values) == len(set(values))

    def test_enum_members_count(self):
        assert len(AgentType) == 4


class TestAgentStatus:

    def test_enum_values(self):
        assert AgentStatus.SUCCESS.value == "success"
        assert AgentStatus.FAILED.value == "failed"
        assert AgentStatus.REQUERY.value == "requery"

    def test_enum_members_count(self):
        assert len(AgentStatus) == 3


class TestRequestType:

    def test_enum_values(self):
        assert RequestType.LOCAL_IMAGE.value == "local_image"
        assert RequestType.LOCAL_EXPRESSION.value == "local_expression"
        assert RequestType.LOCAL_TEXT.value == "local_text"
        assert RequestType.GLOBAL_TEXT.value == "global_text"

    def test_enum_members_count(self):
        assert len(RequestType) == 4


class TestTaskStatus:

    def test_enum_values(self):
        assert TaskStatus.PENDING.value == "pending"
        assert TaskStatus.PROCESSING.value == "processing"
        assert TaskStatus.COMPLETED.value == "completed"
        assert TaskStatus.FAILED.value == "failed"
        assert TaskStatus.REQUERY.value == "requery"

    def test_enum_completeness(self):
        expected = {"pending", "processing", "completed", "failed", "requery"}
        actual = {e.value for e in TaskStatus}
        assert actual == expected


class TestProjectType:

    def test_enum_values(self):
        assert ProjectType.PDF.value == "pdf"
        assert ProjectType.XML.value == "xml"
        assert ProjectType.IMAGE.value == "image"
        assert ProjectType.WORD.value == "word"
        assert ProjectType.DSL.value == "dsl"


class TestExportFormat:

    def test_enum_values(self):
        assert ExportFormat.PDF.value == "pdf"
        assert ExportFormat.WORD.value == "word"
        assert ExportFormat.IMAGE.value == "image"
        assert ExportFormat.XML.value == "xml"
        assert ExportFormat.DSL.value == "dsl"

    def test_enum_members_count(self):
        assert len(ExportFormat) == 5


class TestUserRole:

    def test_enum_values(self):
        assert UserRole.ADMIN.value == "admin"
        assert UserRole.DEV.value == "dev"
        assert UserRole.VIEWER.value == "viewer"
