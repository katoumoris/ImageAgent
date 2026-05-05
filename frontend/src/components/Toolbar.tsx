import { useTaskStore } from '../stores/taskStore';
import {
  MousePointer2, Hand, ZoomIn, ZoomOut, RotateCw,
  Square, Search, Download,
} from 'lucide-react';
import { useState } from 'react';
import { api } from '../services/api';

type ToolType = 'pointer' | 'hand' | 'select' | 'zoom';

const EXPORT_FORMATS = [
  { value: 'pdf', label: 'PDF', icon: '📄' },
  { value: 'word', label: 'Word', icon: '📝' },
  { value: 'image', label: 'Image', icon: '🖼️' },
  { value: 'xml', label: 'XML', icon: '📋' },
  { value: 'dsl', label: 'DSL', icon: '🔧' },
];

export default function Toolbar() {
  const [activeTool, setActiveTool] = useState<ToolType>('pointer');
  const [zoom, setZoom] = useState(100);
  const [showExport, setShowExport] = useState(false);
  const [exporting, setExporting] = useState(false);
  const { activeTaskId } = useTaskStore();

  const tools: { id: ToolType; icon: React.ReactNode; label: string }[] = [
    { id: 'pointer', icon: <MousePointer2 className="w-4 h-4" />, label: 'Pointer' },
    { id: 'hand', icon: <Hand className="w-4 h-4" />, label: 'Hand' },
    { id: 'select', icon: <Square className="w-4 h-4" />, label: 'Select' },
    { id: 'zoom', icon: <Search className="w-4 h-4" />, label: 'Zoom' },
  ];

  const handleExport = async (format: string) => {
    if (!activeTaskId || exporting) return;
    setExporting(true);
    try {
      const result = await api.exportTask(activeTaskId, format);
      if (result.download_url) {
        window.open(result.download_url, '_blank');
      }
    } catch (err) {
      console.error('Export failed:', err);
    } finally {
      setExporting(false);
      setShowExport(false);
    }
  };

  return (
    <div className="h-10 bg-surface-800 border-b border-surface-700 flex items-center px-3 gap-1 shrink-0">
      {tools.map((tool) => (
        <button
          key={tool.id}
          onClick={() => setActiveTool(tool.id)}
          className={`p-1.5 rounded transition ${
            activeTool === tool.id
              ? 'bg-primary-600 text-white'
              : 'text-surface-400 hover:text-white hover:bg-surface-700'
          }`}
          title={tool.label}
        >
          {tool.icon}
        </button>
      ))}

      <div className="w-px h-5 bg-surface-600 mx-2" />

      <button
        onClick={() => setZoom(Math.max(10, zoom - 10))}
        className="p-1.5 text-surface-400 hover:text-white rounded transition"
        title="Zoom Out"
      >
        <ZoomOut className="w-4 h-4" />
      </button>
      <span className="text-surface-400 text-xs w-12 text-center">{zoom}%</span>
      <button
        onClick={() => setZoom(Math.min(200, zoom + 10))}
        className="p-1.5 text-surface-400 hover:text-white rounded transition"
        title="Zoom In"
      >
        <ZoomIn className="w-4 h-4" />
      </button>

      <button
        onClick={() => setZoom(100)}
        className="p-1.5 text-surface-400 hover:text-white rounded transition"
        title="Reset Zoom"
      >
        <RotateCw className="w-4 h-4" />
      </button>

      <div className="w-px h-5 bg-surface-600 mx-2" />

      <div className="relative">
        <button
          onClick={() => setShowExport(!showExport)}
          disabled={!activeTaskId}
          className="flex items-center gap-1 px-2 py-1.5 text-surface-400 hover:text-white rounded transition disabled:opacity-40"
          title="Export"
        >
          <Download className="w-4 h-4" />
          <span className="text-xs">Export</span>
        </button>

        {showExport && (
          <div className="absolute top-full left-0 mt-1 bg-surface-800 border border-surface-600 rounded-lg shadow-xl z-50 py-1 min-w-[140px]">
            {EXPORT_FORMATS.map((fmt) => (
              <button
                key={fmt.value}
                onClick={() => handleExport(fmt.value)}
                disabled={exporting}
                className="w-full px-3 py-2 text-left text-sm text-surface-300 hover:bg-surface-700 hover:text-white transition flex items-center gap-2 disabled:opacity-50"
              >
                <span>{fmt.icon}</span>
                <span>{fmt.label}</span>
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="flex-1" />
    </div>
  );
}
