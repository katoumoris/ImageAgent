import { useTaskStore } from '../stores/taskStore';
import { X, FileText, Image } from 'lucide-react';
import { api } from '../services/api';

export default function TabBar() {
  const { tasks, activeTaskId, setActiveTask, removeTask } = useTaskStore();

  const handleClose = async (taskId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await api.deleteTask(taskId);
    } catch {
      // continue to remove locally
    }
    removeTask(taskId);
  };

  if (tasks.length === 0) {
    return (
      <div className="h-10 bg-surface-800 border-b border-surface-700 flex items-center px-4 text-surface-500 text-sm">
        No tasks. Upload a document to get started.
      </div>
    );
  }

  return (
    <div className="h-10 bg-surface-800 border-b border-surface-700 flex items-center overflow-x-auto shrink-0">
      {tasks.map((task) => {
        const isActive = task.task_id === activeTaskId;
        return (
          <button
            key={task.task_id}
            onClick={() => setActiveTask(task.task_id)}
            className={`h-full px-4 flex items-center gap-2 text-sm whitespace-nowrap border-r border-surface-700 transition min-w-0 ${
              isActive
                ? 'bg-surface-900 text-white border-t-2 border-t-primary-500'
                : 'text-surface-400 hover:text-white hover:bg-surface-700/50'
            }`}
          >
            {task.file_type === 'pdf' ? (
              <FileText className="w-3.5 h-3.5 shrink-0" />
            ) : (
              <Image className="w-3.5 h-3.5 shrink-0" />
            )}
            <span className="truncate max-w-[150px]">{task.title}</span>
            {task.status === 'processing' && (
              <span className="w-2 h-2 rounded-full bg-yellow-500 animate-pulse shrink-0" />
            )}
            {task.status === 'completed' && (
              <span className="w-2 h-2 rounded-full bg-green-500 shrink-0" />
            )}
            {task.status === 'failed' && (
              <span className="w-2 h-2 rounded-full bg-red-500 shrink-0" />
            )}
            <X
              className="w-3.5 h-3.5 hover:text-red-400 shrink-0 ml-1"
              onClick={(e) => handleClose(task.task_id, e)}
            />
          </button>
        );
      })}
    </div>
  );
}
