from enum import Enum


class RequestType(str, Enum):
    LOCAL_IMAGE = "local_image"
    LOCAL_EXPRESSION = "local_expression"
    LOCAL_TEXT = "local_text"
    GLOBAL_TEXT = "global_text"


class AgentType(str, Enum):
    IMAGEAGENT = "image_agent"
    GENERATEAGENT = "generate_agent"
    INTENTAGENT = "intent_agent"
    TREENODEAGENT = "tree_node_agent"


class AgentStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    REQUERY = "requery"


class UserRole(str, Enum):
    ADMIN = "admin"
    DEV = "dev"
    VIEWER = "viewer"


class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    REQUERY = "requery"


class ProjectType(str, Enum):
    PDF = "pdf"
    XML = "xml"
    IMAGE = "image"
    WORD = "word"
    DSL = "dsl"


class ExportFormat(str, Enum):
    PDF = "pdf"
    WORD = "word"
    IMAGE = "image"
    XML = "xml"
    DSL = "dsl"
