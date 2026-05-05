# ImageAgent - Multi-Agent Document Recognition System

基于多 AI Agent 协作的发票/结构化文档（图片 & PDF）识别与生成系统。

## 项目简介

ImageAgent 是一个完整的前后端分离系统，利用多 Agent 协作流水线实现：

- **文档识别**：自动从图片 / PDF 中提取文字并构建 DSL 结构化数据
- **结构化编辑**：以树形结构展示识别结果，支持手动增删改
- **自然语言交互**：通过聊天窗口用自然语言控制识别流程（增/删/改节点）
- **多格式导出**：将识别结果重新生成为 Word、PDF、PNG、XML 或 DSL JSON

## 技术栈

| 层 | 技术 |
|---|---|
| **后端框架** | FastAPI (Python) |
| **数据库** | SQLite + SQLAlchemy ORM |
| **认证** | JWT Token，角色权限（admin / dev / viewer） |
| **实时通信** | WebSocket |
| **LLM** | OpenAI 兼容 API（支持 Vision Model） |
| **前端框架** | React 18 + TypeScript |
| **样式** | Tailwind CSS |
| **状态管理** | Zustand |
| **构建工具** | Vite |

## 系统架构

```
WebSocket Client → [FastAPI] 
                      ↓
               [AgentController]   ← 调用链分发
                      ↓
               [AgentExecutor]     ← 串联执行 & 反问管理
                      ↓
   [IntentAgent] [ImageAgent] [TreeNodeAgent] [GenerateAgent]
                      ↓
               结构化响应 → 更新项目文件 → 返回结果
```

### Agent 调用链

| 请求类型 | 调用链 |
|---------|-------|
| LOCAL_IMAGE | ImageAgent → TreeNodeAgent → GenerateAgent |
| LOCAL_TEXT | IntentAgent → TreeNodeAgent → GenerateAgent |
| LOCAL_EXPRESSION | IntentAgent → TreeNodeAgent → GenerateAgent |
| GLOBAL_TEXT | IntentAgent → GenerateAgent |

### Agent 说明

| Agent | 职责 |
|-------|------|
| **IntentAgent** | 分析用户意图，确定操作类型和目标 |
| **ImageAgent** | 图片/PDF 文字识别，提取结构化元素 |
| **TreeNodeAgent** | 将提取内容构建为 DSL 树结构 |
| **GenerateAgent** | 根据 DSL 生成/修改内容，支持导出格式转换 |

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- npm 9+

### 1. 克隆项目

```bash
git clone https://github.com/katoumoris/ImageAgent.git
cd ImageAgent
```

### 2. 启动后端

```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 启动服务
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

后端运行在 `http://localhost:8000`

### 3. 启动前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端运行在 `http://localhost:5173`，API 请求自动代理到后端 8000 端口。

### 4. 登录

打开 `http://localhost:5173`，使用演示账户登录：

| 用户名 | 密码 | 角色 |
|--------|------|------|
| `admin` | `admin123` | 管理员 |
| `dev` | `dev123` | 开发者 |
| `viewer` | `viewer123` | 查看者 |

## 配置 LLM

LLM 配置在后端 `backend/config.py` 中，通过环境变量控制，**前端不暴露任何 LLM 配置**。

| 环境变量 | 说明 | 默认值 |
|---------|------|--------|
| `LLM_PROVIDER` | LLM 服务提供商 | `openai` |
| `LLM_API_KEY` | API 密钥 | 空（模拟模式） |
| `LLM_MODEL` | 文本模型 | `gpt-4o` |
| `LLM_VISION_MODEL` | 视觉模型 | `gpt-4o` |
| `LLM_BASE_URL` | API 基础地址 | `https://api.openai.com/v1` |
| `LLM_TEMPERATURE` | 温度参数 | `0.1` |
| `LLM_MAX_TOKENS` | 最大 token | `4096` |

**模拟模式**：当未配置 `LLM_API_KEY` 时，系统自动进入模拟模式，返回预设的样例发票数据，便于开发调试。

示例配置：
```bash
export LLM_API_KEY="sk-your-api-key"
export LLM_MODEL="gpt-4o"
export LLM_BASE_URL="https://api.openai.com/v1"
```

## 前端功能

### 三栏布局

- **左侧 - AI 聊天面板**：可折叠，支持自然语言交互和斜杠命令
- **中间 - 文档预览**：图片 / PDF 预览，含缩放、拖动工具栏，显示识别进度
- **右侧 - 结构编辑器**：树形 DSL 编辑，支持增删改查和搜索过滤

### 斜杠命令

在聊天框中输入 `/` 触发命令提示：

| 命令 | 说明 |
|------|------|
| `/recognize` | 开始识别文档内容 |
| `/add` | 添加新字段或节点 |
| `/modify` | 修改已有字段值 |
| `/delete` | 删除结构节点 |
| `/export` | 导出为指定格式 |
| `/help` | 显示帮助信息 |

### 工具栏

- 指针、拖拽、框选工具
- 缩放控制（放大 / 缩小 / 重置）
- 多格式导出下拉菜单（PDF / Word / Image / XML / DSL）

### 多任务支持

通过顶部 Tab 栏管理多个识别任务，每个任务独立保持预览、结构和聊天状态。

## API 接口

### 认证

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/auth/login` | 用户登录 |
| POST | `/api/auth/register` | 用户注册 |
| GET | `/api/auth/me` | 获取当前用户信息 |

### 任务

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/tasks/upload` | 上传文件 |
| POST | `/api/tasks/recognize` | 开始识别 |
| POST | `/api/tasks/chat` | 自然语言交互 |
| POST | `/api/tasks/{id}/reply` | 回复反问 |
| PUT | `/api/tasks/{id}/structure` | 更新 DSL 结构 |
| GET | `/api/tasks/{id}` | 获取任务详情 |
| GET | `/api/tasks/` | 获取任务列表 |
| DELETE | `/api/tasks/{id}` | 删除任务 |
| POST | `/api/tasks/{id}/export` | 导出文件 |

### WebSocket

```
ws://localhost:8000/ws/{token}
```

支持消息类型：`recognize` | `chat` | `reply` | `ping`

## 导出格式

| 格式 | 依赖库 | 说明 |
|------|--------|------|
| PDF | reportlab | A4 纸张，自动排版 |
| Word | python-docx | .docx 格式 |
| Image | Pillow | PNG 渲染 |
| XML | 内置 | 结构化 XML |
| DSL | 内置 | JSON 格式 DSL |

## 项目结构

```
ImageAgent/
├── backend/
│   ├── agents/              # AI Agent 实现
│   │   ├── base.py          # AgentRunner 基类
│   │   ├── intent_agent.py  # 意图识别
│   │   ├── image_agent.py   # 图片/PDF 分析
│   │   ├── tree_node_agent.py  # DSL 构建
│   │   └── generate_agent.py   # 内容生成
│   ├── core/                # 枚举、DTO、异常
│   ├── models/              # SQLAlchemy 数据模型
│   ├── routes/              # API 路由 & WebSocket
│   ├── services/            # 业务逻辑层
│   │   ├── agent_controller.py
│   │   ├── agent_executor.py
│   │   ├── llm_service.py
│   │   ├── auth_service.py
│   │   ├── requery_manager.py
│   │   └── export_service.py
│   └── main.py              # 应用入口
├── frontend/
│   ├── src/
│   │   ├── components/      # ChatPanel, PreviewPanel, StructureEditor, TabBar, Toolbar
│   │   ├── pages/           # LoginPage, WorkspacePage
│   │   ├── stores/          # Zustand 状态管理
│   │   ├── services/        # API 客户端 & WebSocket
│   │   └── types/           # TypeScript 类型定义
│   └── vite.config.ts
└── .gitignore
```

## License

MIT
