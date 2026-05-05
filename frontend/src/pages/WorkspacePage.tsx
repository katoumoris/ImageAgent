import { useEffect, useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../stores/authStore';
import { useTaskStore } from '../stores/taskStore';
import { wsService } from '../services/websocket';
import { api } from '../services/api';
import ChatPanel from '../components/ChatPanel';
import PreviewPanel from '../components/PreviewPanel';
import StructureEditor from '../components/StructureEditor';
import TabBar from '../components/TabBar';
import Toolbar from '../components/Toolbar';
import type { WSMessage, ChatMessage, TaskInfo } from '../types';
import {
  LogOut, PanelLeftClose, PanelLeft, Upload, Plus,
} from 'lucide-react';

export default function WorkspacePage() {
  const { user, logout, token } = useAuthStore();
  const {
    tasks, activeTaskId, setActiveTask, addTask, updateTask,
    addChatMessage, setTasks, removeTask,
  } = useTaskStore();
  const navigate = useNavigate();
  const [chatCollapsed, setChatCollapsed] = useState(false);
  const [wsConnected, setWsConnected] = useState(false);

  useEffect(() => {
    if (!token) {
      navigate('/login');
      return;
    }

    wsService.connect(token);
    setWsConnected(true);

    const unsub = wsService.onMessage((msg: WSMessage) => {
      handleWSMessage(msg);
    });

    loadTasks();

    return () => {
      unsub();
      wsService.disconnect();
    };
  }, [token]);

  const handleWSMessage = useCallback((msg: WSMessage) => {
    const taskId = msg.task_id;
    if (!taskId) return;

    if (msg.type === 'thinking') {
      const thinkingMsg: ChatMessage = {
        id: `thinking-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
        role: 'thinking',
        content: msg.data.message as string || '',
        timestamp: new Date().toISOString(),
        task_id: taskId,
      };
      addChatMessage(taskId, thinkingMsg);
    } else if (msg.type === 'status') {
      updateTask(taskId, {
        status: (msg.data.status as TaskInfo['status']) || 'processing',
      });
    } else if (msg.type === 'progress') {
      updateTask(taskId, { progress: msg.data.progress as number || 0 });
    } else if (msg.type === 'result') {
      const data = msg.data as Record<string, unknown>;
      updateTask(taskId, {
        status: data.status as TaskInfo['status'] || 'completed',
        dsl_structure: data.dsl_structure as TaskInfo['dsl_structure'],
        extracted_text: data.extracted_text as string,
        progress: data.progress as number || 1,
        requery_question: data.requery_question as string,
        requery_id: data.requery_id as string,
      });

      const resultMsg: ChatMessage = {
        id: `result-${Date.now()}`,
        role: 'assistant',
        content: data.requery_question
          ? `❓ ${data.requery_question}`
          : '✅ Processing completed successfully.',
        timestamp: new Date().toISOString(),
        task_id: taskId,
      };
      addChatMessage(taskId, resultMsg);
    } else if (msg.type === 'error') {
      updateTask(taskId, {
        status: 'failed',
        error_message: msg.data.error as string,
      });
    }
  }, [addChatMessage, updateTask]);

  const loadTasks = async () => {
    try {
      const taskList = await api.listTasks();
      setTasks(taskList as TaskInfo[]);
    } catch {
      // silently fail
    }
  };

  const handleLogout = () => {
    wsService.disconnect();
    logout();
    navigate('/login');
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    try {
      const result = await api.uploadFile(file);
      const isPdf = result.file_type === 'pdf' || result.file_name?.endsWith('.pdf');
      const newTask: TaskInfo = {
        task_id: result.task_id,
        title: result.file_name,
        status: 'pending',
        request_type: isPdf ? 'local_text' : 'local_image',
        progress: 0,
        file_name: result.file_name,
        file_type: result.file_type,
        original_file_path: result.original_file_path,
      };
      addTask(newTask);
      setActiveTask(result.task_id);

      addChatMessage(result.task_id, {
        id: `sys-${Date.now()}`,
        role: 'system',
        content: `File "${result.file_name}" uploaded. Use /recognize to start recognition.`,
        timestamp: new Date().toISOString(),
        task_id: result.task_id,
      });
    } catch (err) {
      console.error('Upload failed:', err);
    }

    e.target.value = '';
  };

  const activeTask = tasks.find((t) => t.task_id === activeTaskId);

  return (
    <div className="h-screen flex flex-col bg-surface-900 overflow-hidden">
      <header className="h-12 bg-surface-800 border-b border-surface-700 flex items-center justify-between px-4 shrink-0">
        <div className="flex items-center gap-3">
          <span className="text-primary-400 font-bold text-lg">ImageAgent</span>
          <span className="text-surface-500 text-xs">|</span>
          <span className="text-surface-300 text-sm">
            {user?.display_name || user?.username}
            <span className="ml-2 px-1.5 py-0.5 rounded text-xs bg-primary-600/20 text-primary-400">
              {user?.role}
            </span>
          </span>
        </div>

        <div className="flex items-center gap-2">
          <label className="flex items-center gap-1 px-3 py-1.5 bg-primary-600 hover:bg-primary-700 rounded-lg text-white text-sm cursor-pointer transition">
            <Upload className="w-3.5 h-3.5" />
            Upload
            <input type="file" className="hidden" accept="image/*,.pdf" onChange={handleFileUpload} />
          </label>

          <button
            onClick={() => setChatCollapsed(!chatCollapsed)}
            className="p-1.5 text-surface-400 hover:text-white rounded transition"
            title={chatCollapsed ? 'Show Chat' : 'Hide Chat'}
          >
            {chatCollapsed ? <PanelLeft className="w-4 h-4" /> : <PanelLeftClose className="w-4 h-4" />}
          </button>

          <button
            onClick={handleLogout}
            className="p-1.5 text-surface-400 hover:text-red-400 rounded transition"
            title="Logout"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </header>

      <TabBar />

      <div className="flex-1 flex overflow-hidden">
        <div
          className={`border-r border-surface-700 transition-all duration-300 ${
            chatCollapsed ? 'w-0 overflow-hidden border-r-0' : 'w-80'
          }`}
        >
          <ChatPanel />
        </div>

        <div className="flex-1 flex flex-col overflow-hidden">
          <Toolbar />
          <PreviewPanel />
        </div>

        <div className="w-96 border-l border-surface-700 overflow-hidden">
          <StructureEditor />
        </div>
      </div>

      <footer className="h-6 bg-surface-800 border-t border-surface-700 flex items-center px-4 text-xs text-surface-500 shrink-0">
        <span>WS: {wsConnected ? '🟢 Connected' : '🔴 Disconnected'}</span>
        {activeTask && (
          <span className="ml-4">
            Task: {activeTask.title} | Status: {activeTask.status} | Progress: {Math.round(activeTask.progress * 100)}%
          </span>
        )}
      </footer>
    </div>
  );
}
