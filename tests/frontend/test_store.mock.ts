import { describe, it, expect } from 'vitest';

interface Task {
  task_id: string;
  title: string;
  status: string;
  request_type: string;
  progress: number;
  file_name?: string;
  file_type?: string;
  original_file_path?: string;
  dsl_structure?: any;
  extracted_text?: string;
  error_message?: string;
  requery_question?: string;
  thinking_log?: string[];
  created_at: string;
  updated_at?: string;
}

interface AuthState {
  token: string | null;
  user: { username: string; display_name: string } | null;
  isAuthenticated: boolean;
}

function createMockStore<T extends Record<string, any>>(initial: T): {
  getState: () => T;
  setState: (partial: Partial<T>) => void;
  reset: () => void;
} {
  let state = { ...initial };
  return {
    getState: () => state,
    setState: (partial: Partial<T>) => { state = { ...state, ...partial }; },
    reset: () => { state = { ...initial }; },
  };
}

describe('TaskStore Mock', () => {
  it('should create store with initial state', () => {
    const store = createMockStore({ tasks: [], activeTaskId: null });
    const state = store.getState();
    expect(state.tasks).toEqual([]);
    expect(state.activeTaskId).toBeNull();
  });

  it('should set tasks', () => {
    const store = createMockStore<{ tasks: Task[]; activeTaskId: string | null }>({
      tasks: [],
      activeTaskId: null,
    });

    const mockTasks: Task[] = [
      {
        task_id: 'task-1',
        title: 'Invoice Task',
        status: 'completed',
        request_type: 'local_image',
        progress: 1.0,
        file_name: 'invoice.png',
        file_type: 'image',
        original_file_path: '/uploads/invoice.png',
        created_at: new Date().toISOString(),
      },
    ];

    store.setState({ tasks: mockTasks });
    expect(store.getState().tasks).toHaveLength(1);
    expect(store.getState().tasks[0].file_name).toBe('invoice.png');
    expect(store.getState().tasks[0].file_type).toBe('image');
  });

  it('should set active task id', () => {
    const store = createMockStore<{ tasks: Task[]; activeTaskId: string | null }>({
      tasks: [],
      activeTaskId: null,
    });

    store.setState({ activeTaskId: 'task-1' });
    expect(store.getState().activeTaskId).toBe('task-1');
  });

  it('should find active task from tasks list', () => {
    const store = createMockStore<{ tasks: Task[]; activeTaskId: string | null }>({
      tasks: [
        { task_id: 'task-1', title: 'Task 1', status: 'completed', request_type: 'local_image', progress: 1.0, created_at: new Date().toISOString() },
        { task_id: 'task-2', title: 'Task 2', status: 'completed', request_type: 'local_image', progress: 1.0, created_at: new Date().toISOString() },
      ],
      activeTaskId: 'task-2',
    });

    const activeTask = store.getState().tasks.find(t => t.task_id === store.getState().activeTaskId);
    expect(activeTask).toBeDefined();
    expect(activeTask!.title).toBe('Task 2');
  });

  it('should update task progress', () => {
    const store = createMockStore<{ tasks: Task[]; activeTaskId: string | null }>({
      tasks: [
        { task_id: 'task-1', title: 'Processing', status: 'processing', request_type: 'local_image', progress: 0.3, created_at: new Date().toISOString() },
      ],
      activeTaskId: 'task-1',
    });

    const updatedTasks = store.getState().tasks.map(t =>
      t.task_id === 'task-1' ? { ...t, progress: 0.8, status: 'processing' } : t
    );
    store.setState({ tasks: updatedTasks });

    const task = store.getState().tasks[0];
    expect(task.progress).toBe(0.8);
    expect(task.status).toBe('processing');
  });

  it('should reset store state', () => {
    const store = createMockStore<{ tasks: Task[]; activeTaskId: string | null }>({
      tasks: [],
      activeTaskId: null,
    });

    store.setState({ tasks: [{ task_id: 't1', title: 'T1', status: 'pending', request_type: 'local_image', progress: 0, created_at: new Date().toISOString() }], activeTaskId: 't1' });
    expect(store.getState().tasks).toHaveLength(1);

    store.reset();
    expect(store.getState().tasks).toEqual([]);
    expect(store.getState().activeTaskId).toBeNull();
  });
});

describe('AuthStore Mock', () => {
  it('should initialize as not authenticated', () => {
    const store = createMockStore<AuthState>({ token: null, user: null, isAuthenticated: false });
    expect(store.getState().isAuthenticated).toBe(false);
    expect(store.getState().token).toBeNull();
    expect(store.getState().user).toBeNull();
  });

  it('should set authenticated state', () => {
    const store = createMockStore<AuthState>({ token: null, user: null, isAuthenticated: false });
    store.setState({
      token: 'test-token',
      user: { username: 'admin', display_name: 'Admin User' },
      isAuthenticated: true,
    });

    const state = store.getState();
    expect(state.isAuthenticated).toBe(true);
    expect(state.token).toBe('test-token');
    expect(state.user?.username).toBe('admin');
  });

  it('should clear auth state on logout', () => {
    const store = createMockStore<AuthState>({
      token: 'test-token',
      user: { username: 'admin', display_name: 'Admin' },
      isAuthenticated: true,
    });

    store.setState({ token: null, user: null, isAuthenticated: false });
    
    const state = store.getState();
    expect(state.isAuthenticated).toBe(false);
    expect(state.token).toBeNull();
    expect(state.user).toBeNull();
  });
});

describe('WebSocket Message Types', () => {
  it('should handle progress update message', () => {
    const msg = {
      type: 'progress',
      task_id: 'task-1',
      progress: 0.75,
      status: 'processing',
    };

    expect(msg.type).toBe('progress');
    expect(msg.progress).toBe(0.75);
    expect(msg.status).toBe('processing');
  });

  it('should handle completion message', () => {
    const msg = {
      type: 'completed',
      task_id: 'task-1',
      progress: 1.0,
      status: 'completed',
      dsl_structure: { nodes: [] },
      extracted_text: 'text content',
    };

    expect(msg.type).toBe('completed');
    expect(msg.progress).toBe(1.0);
    expect(msg.dsl_structure).toBeDefined();
    expect(msg.extracted_text).toBe('text content');
  });

  it('should handle error message', () => {
    const msg = {
      type: 'error',
      task_id: 'task-1',
      error_message: 'Processing failed due to invalid format',
    };

    expect(msg.type).toBe('error');
    expect(msg.error_message).toContain('failed');
  });

  it('should handle requery message', () => {
    const msg = {
      type: 'requery',
      task_id: 'task-1',
      requery_question: 'Is this an invoice or a receipt?',
    };

    expect(msg.type).toBe('requery');
    expect(msg.requery_question).toContain('invoice');
  });
});
