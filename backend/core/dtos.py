from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime

from .enums import AgentType, AgentStatus, RequestType, TaskStatus, ExportFormat


@dataclass
class ChatRequest:
    request_id: str
    request_type: RequestType
    content: str
    user_id: str
    task_id: Optional[str] = None
    requery_id: Optional[str] = None
    requery_answer: Optional[str] = None
    extra_params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentTaskInfo:
    task_id: str
    request_type: RequestType
    user_input: str
    project_type: Optional[str] = None
    intermediate_results: Dict[str, Any] = field(default_factory=dict)
    agent_outputs: Dict[str, Any] = field(default_factory=dict)
    file_path: Optional[str] = None
    extracted_text: Optional[str] = None
    dsl_structure: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResponseInfo:
    agent_type: AgentType
    status: AgentStatus
    data: Dict[str, Any] = field(default_factory=dict)
    requery_question: Optional[str] = None
    requery_id: Optional[str] = None
    error_message: Optional[str] = None
    thinking_process: List[str] = field(default_factory=list)
    progress: float = 0.0


@dataclass
class AgentControllerResult:
    success: bool
    task_id: Optional[str] = None
    request_id: Optional[str] = None
    status: TaskStatus = TaskStatus.PENDING
    data: Dict[str, Any] = field(default_factory=dict)
    dsl_structure: Optional[Dict[str, Any]] = None
    requery_question: Optional[str] = None
    requery_id: Optional[str] = None
    error_message: Optional[str] = None
    thinking_log: List[str] = field(default_factory=list)
    progress: float = 0.0


@dataclass
class ExportRequest:
    task_id: str
    format: ExportFormat
    options: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExportResult:
    success: bool
    format: ExportFormat
    file_path: Optional[str] = None
    download_url: Optional[str] = None
    error_message: Optional[str] = None


@dataclass
class WSMessage:
    type: str
    task_id: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
