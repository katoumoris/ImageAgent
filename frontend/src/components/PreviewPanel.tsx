import { useTaskStore } from '../stores/taskStore';
import { Image, FileText, Loader2, AlertTriangle } from 'lucide-react';

export default function PreviewPanel() {
  const { activeTaskId, tasks } = useTaskStore();
  const activeTask = tasks.find((t) => t.task_id === activeTaskId);

  if (!activeTask) {
    return (
      <div className="flex-1 flex items-center justify-center bg-surface-900">
        <div className="text-center text-surface-500">
          <Image className="w-16 h-16 mx-auto mb-4 opacity-30" />
          <p className="text-lg">No document selected</p>
          <p className="text-sm mt-1">Upload a document or select a task to preview</p>
        </div>
      </div>
    );
  }

  if (activeTask.status === 'processing') {
    return (
      <div className="flex-1 flex items-center justify-center bg-surface-900">
        <div className="text-center">
          <Loader2 className="w-12 h-12 text-primary-400 animate-spin mx-auto mb-4" />
          <p className="text-surface-300 text-lg">Processing document...</p>
          <div className="mt-4 w-64 mx-auto">
            <div className="h-2 bg-surface-700 rounded-full overflow-hidden">
              <div
                className="h-full bg-primary-500 rounded-full transition-all duration-500"
                style={{ width: `${Math.max(activeTask.progress * 100, 5)}%` }}
              />
            </div>
            <p className="text-surface-500 text-sm mt-2">
              {Math.round(activeTask.progress * 100)}%
            </p>
          </div>
        </div>
      </div>
    );
  }

  if (activeTask.status === 'failed') {
    return (
      <div className="flex-1 flex items-center justify-center bg-surface-900">
        <div className="text-center">
          <AlertTriangle className="w-12 h-12 text-red-400 mx-auto mb-4" />
          <p className="text-red-400 text-lg">Processing failed</p>
          <p className="text-surface-500 text-sm mt-1 max-w-md">
            {activeTask.error_message || 'Unknown error occurred'}
          </p>
        </div>
      </div>
    );
  }

  if (activeTask.status === 'requery') {
    return (
      <div className="flex-1 flex items-center justify-center bg-surface-900">
        <div className="text-center max-w-md">
          <div className="w-12 h-12 rounded-full bg-yellow-500/20 flex items-center justify-center mx-auto mb-4">
            <span className="text-2xl">❓</span>
          </div>
          <p className="text-yellow-400 text-lg">Clarification Needed</p>
          <p className="text-surface-300 text-sm mt-2">
            {activeTask.requery_question || 'Please provide more information to continue.'}
          </p>
          <p className="text-surface-500 text-xs mt-2">
            Type your response in the chat panel
          </p>
        </div>
      </div>
    );
  }

  if (activeTask.original_file_path) {
    const fileName = activeTask.original_file_path.replace(/\\/g, '/').split('/').pop() || activeTask.original_file_path;
    const fileUrl = `/uploads/${fileName}`;
    const isPdf = activeTask.file_type === 'pdf' || activeTask.file_name?.endsWith('.pdf');

    if (isPdf) {
      return (
        <div className="flex-1 flex flex-col bg-surface-900">
          <div className="flex-1">
            <iframe
              src={fileUrl}
              className="w-full h-full border-0"
              title="PDF Preview"
            />
          </div>
        </div>
      );
    }

    return (
      <div className="flex-1 flex items-center justify-center bg-surface-900 p-4">
        <div className="relative max-w-full max-h-full group">
          <img
            src={fileUrl}
            alt="Document Preview"
            className="max-w-full max-h-[calc(100vh-180px)] object-contain rounded-lg shadow-lg"
          />
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 flex items-center justify-center bg-surface-900">
      <div className="text-center text-surface-500">
        <FileText className="w-16 h-16 mx-auto mb-4 opacity-30" />
        <p>No preview available</p>
        {activeTask.extracted_text && (
          <pre className="mt-4 text-left text-xs max-w-lg max-h-64 overflow-auto">
            {activeTask.extracted_text}
          </pre>
        )}
      </div>
    </div>
  );
}
