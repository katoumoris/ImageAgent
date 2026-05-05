export interface UserInfo {
  user_id: string;
  username: string;
  role: 'admin' | 'dev' | 'viewer';
  display_name: string;
  token?: string;
}

export interface TaskInfo {
  task_id: string;
  title: string;
  status: 'pending' | 'processing' | 'completed' | 'failed' | 'requery';
  request_type: string;
  dsl_structure?: DslStructure | null;
  extracted_text?: string;
  requery_question?: string;
  requery_id?: string;
  error_message?: string;
  thinking_log?: string[];
  progress: number;
  created_at?: string;
  updated_at?: string;
  file_name?: string;
  file_type?: string;
  original_file_path?: string;
}

export interface DslNode {
  id: string;
  type: 'section' | 'field' | 'table' | 'group' | 'repeating_group';
  label: string;
  key: string;
  value: string | null;
  data_type: string;
  required: boolean;
  editable: boolean;
  position: { x: number; y: number; width: number; height: number };
  children: string[];
  validation: Record<string, unknown>;
  attributes: Record<string, unknown>;
}

export interface DslRelation {
  parent: string;
  child: string;
  type: string;
}

export interface DslStructure {
  document: {
    type: string;
    metadata: Record<string, unknown>;
  };
  nodes: DslNode[];
  relations: DslRelation[];
}

export interface WSMessage {
  type: 'status' | 'thinking' | 'progress' | 'result' | 'error' | 'pong';
  task_id?: string;
  data: Record<string, unknown>;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system' | 'thinking';
  content: string;
  timestamp: string;
  task_id?: string;
}

export interface ExportFormat {
  value: 'pdf' | 'word' | 'image' | 'xml' | 'dsl';
  label: string;
  icon: string;
}
