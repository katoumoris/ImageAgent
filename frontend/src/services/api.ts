import type { UserInfo, TaskInfo, DslStructure } from '../types';

const BASE_URL = '/api';

function getHeaders(): Record<string, string> {
  const token = localStorage.getItem('token');
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE_URL}${url}`, {
    ...options,
    headers: { ...getHeaders(), ...options?.headers },
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }
  return response.json();
}

export const api = {
  login: async (username: string, password: string): Promise<UserInfo & { token: string }> => {
    return request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
  },

  register: async (
    username: string,
    password: string,
    role: string = 'viewer',
    display_name: string = '',
  ): Promise<UserInfo & { token: string }> => {
    return request('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ username, password, role, display_name }),
    });
  },

  getMe: async (): Promise<UserInfo> => {
    return request('/auth/me');
  },

  uploadFile: async (file: File): Promise<{ task_id: string; file_id: string; file_name: string; file_type: string; original_file_path: string }> => {
    const formData = new FormData();
    formData.append('file', file);
    const token = localStorage.getItem('token');
    const response = await fetch(`${BASE_URL}/tasks/upload`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Upload failed' }));
      throw new Error(error.detail);
    }
    return response.json();
  },

  recognizeTask: async (taskId: string, content?: string): Promise<TaskInfo> => {
    const formData = new FormData();
    formData.append('task_id', taskId);
    formData.append('content', content || 'Please recognize and extract content from this document');
    const token = localStorage.getItem('token');
    const response = await fetch(`${BASE_URL}/tasks/recognize`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Recognition failed' }));
      throw new Error(error.detail);
    }
    return response.json();
  },

  chatWithTask: async (taskId: string, content: string): Promise<TaskInfo> => {
    const formData = new FormData();
    formData.append('task_id', taskId);
    formData.append('content', content);
    const token = localStorage.getItem('token');
    const response = await fetch(`${BASE_URL}/tasks/chat`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Chat failed' }));
      throw new Error(error.detail);
    }
    return response.json();
  },

  replyRequery: async (taskId: string, answer: string): Promise<TaskInfo> => {
    const formData = new FormData();
    formData.append('answer', answer);
    const token = localStorage.getItem('token');
    const response = await fetch(`${BASE_URL}/tasks/${taskId}/reply`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Reply failed' }));
      throw new Error(error.detail);
    }
    return response.json();
  },

  updateStructure: async (taskId: string, structure: DslStructure): Promise<{ task_id: string; dsl_structure: DslStructure }> => {
    return request(`/tasks/${taskId}/structure`, {
      method: 'PUT',
      body: JSON.stringify(structure),
    });
  },

  getTask: async (taskId: string): Promise<TaskInfo> => {
    return request(`/tasks/${taskId}`);
  },

  listTasks: async (): Promise<TaskInfo[]> => {
    return request('/tasks/');
  },

  deleteTask: async (taskId: string): Promise<void> => {
    return request(`/tasks/${taskId}`, { method: 'DELETE' });
  },

  exportTask: async (taskId: string, format: string): Promise<{ success: boolean; download_url: string }> => {
    const formData = new FormData();
    formData.append('format', format);
    const token = localStorage.getItem('token');
    const response = await fetch(`${BASE_URL}/tasks/${taskId}/export`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Export failed' }));
      throw new Error(error.detail);
    }
    return response.json();
  },
};
