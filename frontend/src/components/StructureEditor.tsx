import { useState, useCallback } from 'react';
import { useTaskStore } from '../stores/taskStore';
import { api } from '../services/api';
import type { DslNode, DslStructure } from '../types';
import {
  ChevronRight, ChevronDown, Plus, Trash2, Edit3, Save, X,
  FolderTree, Search,
} from 'lucide-react';

export default function StructureEditor() {
  const { activeTaskId, tasks, updateDslStructure, updateTask } = useTaskStore();
  const activeTask = tasks.find((t) => t.task_id === activeTaskId);
  const dsl = activeTask?.dsl_structure;
  const [expandedNodes, setExpandedNodes] = useState<Set<string>>(new Set());
  const [editingNode, setEditingNode] = useState<string | null>(null);
  const [editValue, setEditValue] = useState('');
  const [filter, setFilter] = useState('');
  const [addingChild, setAddingChild] = useState<string | null>(null);
  const [newFieldLabel, setNewFieldLabel] = useState('');

  const nodeMap = dsl?.nodes
    ? new Map(dsl.nodes.map((n) => [n.id, n]))
    : new Map();

  const rootNodes = dsl?.nodes
    ? dsl.nodes.filter((n) => {
        const hasParent = dsl.relations?.some((r) => r.child === n.id);
        return !hasParent;
      })
    : [];

  const toggleNode = useCallback((nodeId: string) => {
    setExpandedNodes((prev) => {
      const next = new Set(prev);
      if (next.has(nodeId)) next.delete(nodeId);
      else next.add(nodeId);
      return next;
    });
  }, []);

  const startEdit = (node: DslNode) => {
    setEditingNode(node.id);
    setEditValue(node.value ?? '');
  };

  const saveEdit = async (node: DslNode) => {
    if (!activeTaskId || !dsl) return;

    const updatedNodes = dsl.nodes.map((n) =>
      n.id === node.id ? { ...n, value: editValue } : n
    );
    const updatedDsl: DslStructure = { ...dsl, nodes: updatedNodes };

    try {
      await api.updateStructure(activeTaskId, updatedDsl);
      updateDslStructure(activeTaskId, updatedDsl);
    } catch (err) {
      console.error('Failed to save:', err);
    }
    setEditingNode(null);
  };

  const deleteNode = async (nodeId: string) => {
    if (!activeTaskId || !dsl) return;

    const idsToRemove = new Set<string>();
    const collectChildren = (id: string) => {
      idsToRemove.add(id);
      const node = nodeMap.get(id);
      if (node?.children) {
        node.children.forEach(collectChildren);
      }
    };
    collectChildren(nodeId);

    const updatedNodes = dsl.nodes.filter((n) => !idsToRemove.has(n.id));
    const updatedRelations = dsl.relations?.filter(
      (r) => !idsToRemove.has(r.parent) && !idsToRemove.has(r.child)
    ) || [];

    const updatedDsl: DslStructure = {
      ...dsl,
      nodes: updatedNodes,
      relations: updatedRelations,
    };

    try {
      await api.updateStructure(activeTaskId, updatedDsl);
      updateDslStructure(activeTaskId, updatedDsl);
    } catch (err) {
      console.error('Failed to delete:', err);
    }
  };

  const addChildField = async (parentId: string) => {
    if (!activeTaskId || !dsl || !newFieldLabel.trim()) return;

    const newId = `node_${Date.now()}`;
    const newNode: DslNode = {
      id: newId,
      type: 'field',
      label: newFieldLabel,
      key: newFieldLabel.toLowerCase().replace(/\s+/g, '_'),
      value: '',
      data_type: 'string',
      required: false,
      editable: true,
      position: { x: 0, y: 0, width: 0, height: 0 },
      children: [],
      validation: {},
      attributes: {},
    };

    const updatedNodes = [...dsl.nodes, newNode];
    const updatedRelations = [
      ...(dsl.relations || []),
      { parent: parentId, child: newId, type: 'contains' },
    ];

    const updatedDsl: DslStructure = {
      ...dsl,
      nodes: updatedNodes,
      relations: updatedRelations,
    };

    try {
      await api.updateStructure(activeTaskId, updatedDsl);
      updateDslStructure(activeTaskId, updatedDsl);
      setExpandedNodes((prev) => new Set(prev).add(parentId));
    } catch (err) {
      console.error('Failed to add:', err);
    }

    setAddingChild(null);
    setNewFieldLabel('');
  };

  const getTypeColor = (type: string): string => {
    switch (type) {
      case 'section': return 'text-yellow-400';
      case 'field': return 'text-blue-400';
      case 'table': return 'text-green-400';
      case 'repeating_group': return 'text-purple-400';
      case 'group': return 'text-pink-400';
      default: return 'text-surface-400';
    }
  };

  const getTypeBg = (type: string): string => {
    switch (type) {
      case 'section': return 'bg-yellow-500/10';
      case 'field': return 'bg-blue-500/10';
      case 'table': return 'bg-green-500/10';
      case 'repeating_group': return 'bg-purple-500/10';
      case 'group': return 'bg-pink-500/10';
      default: return 'bg-surface-700';
    }
  };

  const renderNode = (node: DslNode, depth: number = 0) => {
    const isExpanded = expandedNodes.has(node.id);
    const isEditing = editingNode === node.id;
    const hasChildren = node.children && node.children.length > 0;
    const canHaveChildren = node.type !== 'field';

    if (filter && !node.label.toLowerCase().includes(filter.toLowerCase())) {
      return null;
    }

    return (
      <div key={node.id}>
        <div
          className={`flex items-center gap-1 py-1 hover:bg-surface-800/50 rounded group transition`}
          style={{ paddingLeft: depth * 16 + 8 }}
        >
          {canHaveChildren && hasChildren ? (
            <button onClick={() => toggleNode(node.id)} className="text-surface-500 hover:text-white">
              {isExpanded ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
            </button>
          ) : (
            <span className="w-3.5" />
          )}

          <span className={`px-1 py-0.5 rounded text-[10px] font-medium ${getTypeBg(node.type)} ${getTypeColor(node.type)}`}>
            {node.type}
          </span>

          <span className="text-sm text-white font-medium truncate min-w-0">
            {node.label}
          </span>

          {node.type === 'field' && (
            isEditing ? (
              <div className="flex items-center gap-1 ml-auto">
                <input
                  type="text"
                  value={editValue}
                  onChange={(e) => setEditValue(e.target.value)}
                  className="w-24 px-1.5 py-0.5 bg-surface-900 border border-surface-600 rounded text-white text-xs focus:outline-none focus:ring-1 focus:ring-primary-500"
                  autoFocus
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') saveEdit(node);
                    if (e.key === 'Escape') setEditingNode(null);
                  }}
                />
                <button onClick={() => saveEdit(node)} className="text-green-400 hover:text-green-300">
                  <Save className="w-3 h-3" />
                </button>
                <button onClick={() => setEditingNode(null)} className="text-surface-500 hover:text-white">
                  <X className="w-3 h-3" />
                </button>
              </div>
            ) : (
              <span className="ml-auto text-xs text-surface-400 truncate max-w-[120px]">
                {node.value || <span className="text-surface-600">empty</span>}
              </span>
            )
          )}

          <div className="hidden group-hover:flex items-center gap-0.5 ml-1">
            {node.type === 'field' && !isEditing && (
              <button onClick={() => startEdit(node)} className="p-0.5 text-surface-500 hover:text-primary-400" title="Edit">
                <Edit3 className="w-3 h-3" />
              </button>
            )}
            {canHaveChildren && (
              <button
                onClick={() => {
                  setAddingChild(addingChild === node.id ? null : node.id);
                  setNewFieldLabel('');
                }}
                className="p-0.5 text-surface-500 hover:text-green-400"
                title="Add child"
              >
                <Plus className="w-3 h-3" />
              </button>
            )}
            <button onClick={() => deleteNode(node.id)} className="p-0.5 text-surface-500 hover:text-red-400" title="Delete">
              <Trash2 className="w-3 h-3" />
            </button>
          </div>
        </div>

        {addingChild === node.id && (
          <div className="flex items-center gap-1 py-1 pl-4" style={{ paddingLeft: (depth + 1) * 16 + 8 }}>
            <input
              type="text"
              value={newFieldLabel}
              onChange={(e) => setNewFieldLabel(e.target.value)}
              placeholder="Field name..."
              className="flex-1 px-2 py-0.5 bg-surface-900 border border-surface-600 rounded text-white text-xs focus:outline-none focus:ring-1 focus:ring-primary-500"
              autoFocus
              onKeyDown={(e) => {
                if (e.key === 'Enter') addChildField(node.id);
                if (e.key === 'Escape') setAddingChild(null);
              }}
            />
            <button onClick={() => addChildField(node.id)} className="text-green-400 hover:text-green-300 px-1">
              <Save className="w-3 h-3" />
            </button>
            <button onClick={() => setAddingChild(null)} className="text-surface-500 hover:text-white px-1">
              <X className="w-3 h-3" />
            </button>
          </div>
        )}

        {isExpanded && hasChildren && (
          <div>
            {node.children.map((childId) => {
              const child = nodeMap.get(childId);
              if (!child) return null;
              return renderNode(child, depth + 1);
            })}
          </div>
        )}
      </div>
    );
  };

  if (!activeTask) {
    return (
      <div className="h-full flex flex-col bg-surface-900">
        <div className="h-10 bg-surface-800 border-b border-surface-700 flex items-center px-3">
          <FolderTree className="w-4 h-4 text-primary-400 mr-2" />
          <span className="text-sm font-medium text-white">Structure</span>
        </div>
        <div className="flex-1 flex items-center justify-center text-surface-500 text-sm">
          <p>No task selected</p>
        </div>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col bg-surface-900">
      <div className="h-10 bg-surface-800 border-b border-surface-700 flex items-center px-3 shrink-0">
        <FolderTree className="w-4 h-4 text-primary-400 mr-2" />
        <span className="text-sm font-medium text-white">Structure</span>
        <span className="text-xs text-surface-500 ml-2">
          ({dsl?.nodes?.length || 0} nodes)
        </span>
      </div>

      {dsl?.nodes && dsl.nodes.length > 0 && (
        <div className="px-3 py-2 border-b border-surface-700">
          <div className="relative">
            <Search className="absolute left-2 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-surface-500" />
            <input
              type="text"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              placeholder="Filter nodes..."
              className="w-full pl-7 pr-2 py-1.5 bg-surface-800 border border-surface-600 rounded text-white text-xs focus:outline-none focus:ring-1 focus:ring-primary-500"
            />
          </div>
        </div>
      )}

      <div className="flex-1 overflow-y-auto py-1">
        {!dsl || !dsl.nodes || dsl.nodes.length === 0 ? (
          <div className="flex items-center justify-center h-full text-surface-500 text-sm">
            {activeTask.status === 'completed'
              ? 'No structure data'
              : 'Waiting for recognition...'}
          </div>
        ) : (
          rootNodes.map((node) => renderNode(node))
        )}
      </div>

      <div className="h-8 bg-surface-800 border-t border-surface-700 flex items-center px-3 text-xs text-surface-500 shrink-0">
        <span>
          {activeTask.status === 'pending' && '⏳ Pending'}
          {activeTask.status === 'processing' && '🔄 Processing...'}
          {activeTask.status === 'completed' && '✅ Completed'}
          {activeTask.status === 'failed' && '❌ Failed'}
          {activeTask.status === 'requery' && '❓ Needs Input'}
        </span>
      </div>
    </div>
  );
}
