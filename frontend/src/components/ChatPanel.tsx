import { useState, useRef, useEffect, useCallback } from 'react';
import { useTaskStore } from '../stores/taskStore';
import { wsService } from '../services/websocket';
import type { ChatMessage } from '../types';
import { Send, Loader2, Brain, ChevronDown, ChevronRight, Wrench } from 'lucide-react';

const SLASH_COMMANDS = [
  { command: '/recognize', description: 'Recognize and extract document content' },
  { command: '/add', description: 'Add a new field or node to the structure' },
  { command: '/modify', description: 'Modify an existing field value' },
  { command: '/delete', description: 'Delete a node from the structure' },
  { command: '/export', description: 'Export to specified format (pdf, word, image, xml, dsl)' },
  { command: '/help', description: 'Show available commands' },
];

export default function ChatPanel() {
  const { activeTaskId, getChatMessages, addChatMessage, updateTask, getActiveTask } = useTaskStore();
  const [input, setInput] = useState('');
  const [showCommands, setShowCommands] = useState(false);
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const messages = activeTaskId ? getChatMessages(activeTaskId) : [];
  const activeTask = getActiveTask();

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    if (input.startsWith('/')) {
      setShowCommands(true);
    } else {
      setShowCommands(false);
    }
  }, [input]);

  const filteredCommands = SLASH_COMMANDS.filter((c) =>
    c.command.startsWith(input.toLowerCase())
  );

  const handleSend = useCallback(async () => {
    const trimmed = input.trim();
    if (!trimmed || !activeTaskId || loading) return;

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: trimmed,
      timestamp: new Date().toISOString(),
      task_id: activeTaskId,
    };
    addChatMessage(activeTaskId, userMsg);
    setInput('');
    setLoading(true);

    try {
      if (wsService.isConnected()) {
        if (trimmed === '/recognize') {
          wsService.send({ type: 'recognize', task_id: activeTaskId, content: trimmed });
        } else {
          wsService.send({ type: 'chat', task_id: activeTaskId, content: trimmed });
        }
      } else {
        const { api } = await import('../services/api');

        let result;
        if (trimmed === '/recognize') {
          result = await api.recognizeTask(activeTaskId, trimmed);
        } else {
          result = await api.chatWithTask(activeTaskId, trimmed);
        }

        updateTask(activeTaskId, {
          status: result.status,
          dsl_structure: result.dsl_structure,
          progress: result.progress || 1,
          requery_question: result.requery_question,
        });

        if (result.thinking_log) {
          for (const thought of result.thinking_log) {
            addChatMessage(activeTaskId, {
              id: `thinking-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
              role: 'thinking',
              content: thought as string,
              timestamp: new Date().toISOString(),
              task_id: activeTaskId,
            });
          }
        }

        const resultMsg: ChatMessage = {
          id: `result-${Date.now()}`,
          role: 'assistant',
          content: result.requery_question
            ? `❓ ${result.requery_question}`
            : `✅ Done. Status: ${result.status}`,
          timestamp: new Date().toISOString(),
          task_id: activeTaskId,
        };
        addChatMessage(activeTaskId, resultMsg);
      }
    } catch (err) {
      const errorMsg: ChatMessage = {
        id: `error-${Date.now()}`,
        role: 'system',
        content: `Error: ${err instanceof Error ? err.message : 'Unknown error'}`,
        timestamp: new Date().toISOString(),
        task_id: activeTaskId,
      };
      addChatMessage(activeTaskId, errorMsg);
    } finally {
      setLoading(false);
    }
  }, [input, activeTaskId, loading, addChatMessage, updateTask]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (showCommands && filteredCommands.length > 0) {
        setInput(filteredCommands[0].command + ' ');
        setShowCommands(false);
        inputRef.current?.focus();
      } else {
        handleSend();
      }
    }
    if (e.key === 'Tab' && showCommands && filteredCommands.length > 0) {
      e.preventDefault();
      setInput(filteredCommands[0].command + ' ');
      setShowCommands(false);
    }
    if (e.key === 'Escape') {
      setShowCommands(false);
    }
  };

  const selectCommand = (command: string) => {
    setInput(command + ' ');
    setShowCommands(false);
    inputRef.current?.focus();
  };

  return (
    <div className="h-full flex flex-col bg-surface-900">
      <div className="h-10 bg-surface-800 border-b border-surface-700 flex items-center px-3 shrink-0">
        <Brain className="w-4 h-4 text-primary-400 mr-2" />
        <span className="text-sm font-medium text-white">AI Chat</span>
        {activeTask?.status === 'processing' && (
          <Loader2 className="w-3.5 h-3.5 text-yellow-400 animate-spin ml-2" />
        )}
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {messages.length === 0 && (
          <div className="text-surface-500 text-sm text-center mt-8">
            <p className="mb-2">Type <span className="slash-command">/</span> for commands</p>
            <div className="text-left mt-4 space-y-1">
              {SLASH_COMMANDS.map((cmd) => (
                <div key={cmd.command} className="text-xs">
                  <span className="slash-command">{cmd.command}</span>
                  <span className="text-surface-600"> - {cmd.description}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} />
        ))}

        {loading && (
          <div className="flex items-center gap-2 text-surface-400 text-sm">
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
            <span className="agent-thinking">AI is thinking...</span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {showCommands && filteredCommands.length > 0 && (
        <div className="mx-3 mb-1 bg-surface-800 border border-surface-600 rounded-lg overflow-hidden">
          {filteredCommands.map((cmd) => (
            <button
              key={cmd.command}
              onClick={() => selectCommand(cmd.command)}
              className="w-full px-3 py-2 text-left text-sm hover:bg-surface-700 transition flex items-center gap-2"
            >
              <span className="slash-command">{cmd.command}</span>
              <span className="text-surface-400">{cmd.description}</span>
            </button>
          ))}
        </div>
      )}

      <div className="p-3 border-t border-surface-700">
        <div className="flex gap-2">
          <input
            ref={inputRef}
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type / for commands..."
            disabled={!activeTaskId}
            className="flex-1 px-3 py-2 bg-surface-800 border border-surface-600 rounded-lg text-white text-sm placeholder-surface-500 focus:outline-none focus:ring-2 focus:ring-primary-500 disabled:opacity-50"
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || loading || !activeTaskId}
            className="px-3 py-2 bg-primary-600 hover:bg-primary-700 disabled:bg-surface-700 text-white rounded-lg transition"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}

function MessageBubble({ message }: { message: ChatMessage }) {
  const [expanded, setExpanded] = useState(false);

  if (message.role === 'thinking') {
    return (
      <div className="text-xs">
        <button
          onClick={() => setExpanded(!expanded)}
          className="flex items-center gap-1 text-surface-500 hover:text-surface-300 w-full text-left"
        >
          {expanded ? (
            <ChevronDown className="w-3 h-3" />
          ) : (
            <ChevronRight className="w-3 h-3" />
          )}
          <Wrench className="w-3 h-3" />
          <span className="truncate">{message.content}</span>
        </button>
        {expanded && (
          <div className="mt-1 ml-6 p-2 bg-surface-800 rounded text-surface-400 border border-surface-700">
            {message.content}
          </div>
        )}
      </div>
    );
  }

  if (message.role === 'system') {
    return (
      <div className="text-center text-xs text-surface-500 py-1">
        {message.content}
      </div>
    );
  }

  const isUser = message.role === 'user';

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      <div
        className={`max-w-[90%] px-3 py-2 rounded-xl text-sm ${
          isUser
            ? 'bg-primary-600 text-white rounded-br-sm'
            : 'bg-surface-800 text-surface-200 rounded-bl-sm border border-surface-700'
        }`}
      >
        <div className="whitespace-pre-wrap break-words">{message.content}</div>
        <div className={`text-[10px] mt-1 ${isUser ? 'text-primary-200' : 'text-surface-500'}`}>
          {new Date(message.timestamp).toLocaleTimeString()}
        </div>
      </div>
    </div>
  );
}
