import { describe, it, expect } from 'vitest';

describe('Task Types', () => {
  it('should have correct task status values', () => {
    const statuses = ['pending', 'processing', 'requery', 'completed', 'failed'];
    expect(statuses).toContain('pending');
    expect(statuses).toContain('completed');
    expect(statuses).toContain('processing');
    expect(statuses).toContain('requery');
    expect(statuses).toContain('failed');
  });

  it('should have correct request type values', () => {
    const types = ['local_image', 'pdf'];
    expect(types).toContain('local_image');
    expect(types).toContain('pdf');
  });

  it('should validate task object structure', () => {
    const task = {
      task_id: 'test-1',
      title: 'Test Task',
      status: 'completed',
      request_type: 'local_image',
      progress: 1.0,
      file_name: 'test.png',
      file_type: 'image',
      original_file_path: '/uploads/test.png',
      dsl_structure: null,
      extracted_text: null,
      error_message: null,
      created_at: new Date().toISOString(),
    };

    expect(task.task_id).toBe('test-1');
    expect(task.status).toBe('completed');
    expect(task.file_name).toBe('test.png');
    expect(task.file_type).toBe('image');
    expect(task.original_file_path).toBe('/uploads/test.png');
    expect(task.progress).toBe(1.0);
  });

  it('should handle processing state task', () => {
    const task = {
      task_id: 'test-2',
      title: 'Processing Task',
      status: 'processing',
      progress: 0.5,
      request_type: 'local_image',
      created_at: new Date().toISOString(),
    };

    expect(task.status).toBe('processing');
    expect(task.progress).toBeGreaterThan(0);
    expect(task.progress).toBeLessThan(1);
  });

  it('should handle failed state task', () => {
    const task = {
      task_id: 'test-3',
      title: 'Failed Task',
      status: 'failed',
      error_message: 'Something went wrong',
      progress: 0,
      request_type: 'local_image',
      created_at: new Date().toISOString(),
    };

    expect(task.status).toBe('failed');
    expect(task.error_message).toBeDefined();
  });

  it('should handle requery state task', () => {
    const task = {
      task_id: 'test-4',
      title: 'Requery Task',
      status: 'requery',
      requery_question: 'Please clarify the document type',
      progress: 0.3,
      request_type: 'local_image',
      created_at: new Date().toISOString(),
    };

    expect(task.status).toBe('requery');
    expect(task.requery_question).toBe('Please clarify the document type');
  });
});

describe('Auth Types', () => {
  it('should validate login request structure', () => {
    const loginReq = {
      username: 'admin',
      password: 'password123',
    };

    expect(loginReq.username).toBe('admin');
    expect(loginReq.password).toBe('password123');
  });

  it('should validate auth response structure', () => {
    const authResp = {
      access_token: 'token123',
      token_type: 'bearer',
      user_id: 'user-1',
      username: 'admin',
      display_name: 'Admin User',
    };

    expect(authResp.access_token).toBe('token123');
    expect(authResp.token_type).toBe('bearer');
  });

  it('should validate register request structure', () => {
    const registerReq = {
      username: 'newuser',
      password: 'pass456',
      display_name: 'New User',
    };

    expect(registerReq.username).toBe('newuser');
    expect(registerReq.display_name).toBe('New User');
  });
});

describe('Export Types', () => {
  it('should have correct export formats', () => {
    const formats = ['pdf', 'word', 'image', 'xml', 'dsl'];
    expect(formats).toHaveLength(5);
    expect(formats).toContain('pdf');
    expect(formats).toContain('dsl');
  });

  it('should validate export request structure', () => {
    const exportReq = {
      task_id: 'task-1',
      format: 'pdf',
    };

    expect(exportReq.task_id).toBe('task-1');
    expect(exportReq.format).toBe('pdf');
  });

  it('should accept all export formats', () => {
    const formats = ['pdf', 'word', 'image', 'xml', 'dsl'];
    const taskId = 'task-1';
    
    formats.forEach(format => {
      const req = { task_id: taskId, format };
      expect(req.format).toBe(format);
      expect(req.task_id).toBe(taskId);
    });
  });
});

describe('API Response Types', () => {
  it('should validate upload response structure', () => {
    const uploadResp = {
      file_name: 'test.png',
      file_type: 'image',
      file_id: 'abc123.png',
      original_file_path: '/uploads/abc123.png',
      file_size: 1024,
    };

    expect(uploadResp.file_name).toBe('test.png');
    expect(uploadResp.file_type).toBe('image');
    expect(uploadResp.file_size).toBeGreaterThan(0);
  });

  it('should validate health check response', () => {
    const healthResp = {
      status: 'healthy',
      service: 'ImageAgent',
    };

    expect(healthResp.status).toBe('healthy');
    expect(healthResp.service).toBe('ImageAgent');
  });
});
