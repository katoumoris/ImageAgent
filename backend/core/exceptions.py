class AgentException(Exception):
    def __init__(self, message: str, agent_type: str = "", code: str = "AGENT_ERROR"):
        self.message = message
        self.agent_type = agent_type
        self.code = code
        super().__init__(self.message)


class AgentRequeryException(AgentException):
    def __init__(self, message: str, requery_id: str, agent_type: str = ""):
        super().__init__(message, agent_type, "REQUERY")
        self.requery_id = requery_id


class UnsupportedRequestTypeException(Exception):
    def __init__(self, request_type: str):
        self.request_type = request_type
        super().__init__(f"Unsupported request type: {request_type}")


class AuthenticationException(Exception):
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message)


class AuthorizationException(Exception):
    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(message)


class TaskNotFoundException(Exception):
    def __init__(self, task_id: str):
        self.task_id = task_id
        super().__init__(f"Task not found: {task_id}")


class LLMServiceException(Exception):
    def __init__(self, message: str = "LLM service error"):
        super().__init__(message)


class ExportException(Exception):
    def __init__(self, message: str = "Export failed", format_type: str = ""):
        self.format_type = format_type
        super().__init__(message)
