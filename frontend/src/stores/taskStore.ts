import { create } from 'zustand';
import type { TaskInfo, ChatMessage, DslStructure } from '../types';

interface TaskState {
  tasks: TaskInfo[];
  activeTaskId: string | null;
  chatMessages: Record<string, ChatMessage[]>;
  isLoading: boolean;

  setTasks: (tasks: TaskInfo[]) => void;
  addTask: (task: TaskInfo) => void;
  updateTask: (taskId: string, updates: Partial<TaskInfo>) => void;
  removeTask: (taskId: string) => void;
  setActiveTask: (taskId: string | null) => void;
  getActiveTask: () => TaskInfo | undefined;

  addChatMessage: (taskId: string, message: ChatMessage) => void;
  getChatMessages: (taskId: string) => ChatMessage[];

  updateDslStructure: (taskId: string, dsl: DslStructure) => void;
  setLoading: (loading: boolean) => void;
}

export const useTaskStore = create<TaskState>((set, get) => ({
  tasks: [],
  activeTaskId: null,
  chatMessages: {},
  isLoading: false,

  setTasks: (tasks) => set({ tasks }),

  addTask: (task) =>
    set((state) => ({ tasks: [task, ...state.tasks] })),

  updateTask: (taskId, updates) =>
    set((state) => ({
      tasks: state.tasks.map((t) =>
        t.task_id === taskId ? { ...t, ...updates } : t
      ),
    })),

  removeTask: (taskId) =>
    set((state) => ({
      tasks: state.tasks.filter((t) => t.task_id !== taskId),
      activeTaskId:
        state.activeTaskId === taskId ? null : state.activeTaskId,
      chatMessages: (() => {
        const { [taskId]: _, ...rest } = state.chatMessages;
        return rest;
      })(),
    })),

  setActiveTask: (taskId) => set({ activeTaskId: taskId }),

  getActiveTask: () => {
    const { tasks, activeTaskId } = get();
    return tasks.find((t) => t.task_id === activeTaskId);
  },

  addChatMessage: (taskId, message) =>
    set((state) => ({
      chatMessages: {
        ...state.chatMessages,
        [taskId]: [...(state.chatMessages[taskId] || []), message],
      },
    })),

  getChatMessages: (taskId) => get().chatMessages[taskId] || [],

  updateDslStructure: (taskId, dsl) =>
    set((state) => ({
      tasks: state.tasks.map((t) =>
        t.task_id === taskId ? { ...t, dsl_structure: dsl } : t
      ),
    })),

  setLoading: (loading) => set({ isLoading: loading }),
}));
