# CV-Booster - AI 智能简历生成平台

一个 AI 驱动的智能简历生成平台，帮助用户在 10 分钟内创建专业简历。

## 项目特点

- **AI 智能引导**：输入原始简历信息，AI 自动提取结构化数据并引导补充缺失信息
- **AI 内容优化**：使用 STAR 法则优化工作/项目描述，量化成果
- **多套精美模板**：提供 5 种专业简历模板，支持中英文
- **实时预览**：即时预览简历效果
- **PDF 导出**：一键导出高质量 PDF 文件
- **多版本管理**：支持创建和管理多份简历（校招版、社招版、英文版等）

## 技术栈

| 类别 | 技术 |
|------|------|
| 后端 | Python 3.9+, FastAPI, SQLAlchemy, JWT |
| 前端 | React 18, TypeScript, Vite, Ant Design |
| 数据库 | SQLite (开发) / MySQL (生产) |
| LLM | DeepSeek / OpenAI 兼容接口 |
| PDF | Playwright |

## 项目结构

```
CV-Booster-dev/
├── backend/                    # 后端服务 (Python FastAPI)
│   ├── app/
│   │   ├── api/               # API 路由层
│   │   │   ├── auth.py        # 认证 API
│   │   │   ├── resume.py      # 简历 CRUD API
│   │   │   ├── llm.py         # LLM 引导 API
│   │   │   ├── template.py    # 模板与文档 API
│   │   │   └── deps.py        # 依赖注入
│   │   ├── core/              # 核心配置
│   │   │   ├── config.py      # 应用配置
│   │   │   ├── database.py    # 数据库连接
│   │   │   ├── security.py    # 安全（JWT、密码）
│   │   │   └── logging.py     # 日志配置
│   │   ├── models/            # 数据库模型
│   │   ├── schemas/           # Pydantic 模式
│   │   ├── services/          # 业务服务层
│   │   │   ├── llm_service.py     # LLM 调用服务
│   │   │   └── template_service.py # 模板渲染服务
│   │   └── main.py            # 应用入口
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/                   # 前端应用 (React + TypeScript)
│   ├── src/
│   │   ├── components/        # 可复用组件
│   │   ├── pages/             # 页面组件
│   │   ├── services/          # API 客户端
│   │   ├── store/             # 状态管理
│   │   └── styles/            # 样式文件
│   ├── package.json
│   └── vite.config.ts
│
├── templates/                  # 简历模板
│   └── engines/               # HTML 模板文件
│       ├── minimal_professional.html
│       ├── campus_hiring.html
│       ├── english_professional.html
│       ├── modern_tech.html
│       └── creative_design.html
│
└── 项目执行书.md               # 详细项目文档
```

## 快速开始

### 环境要求

- Python 3.9+
- Node.js 18+
- npm 或 yarn

### 1. 启动后端

```bash
# 进入后端目录
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 配置 LLM_API_KEY

# 安装 Playwright（用于 PDF 导出）
playwright install chromium

# 启动服务
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

后端服务:
- API 服务: http://localhost:8000
- Swagger 文档: http://localhost:8000/docs
- ReDoc 文档: http://localhost:8000/redoc

### 2. 启动前端

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端应用: http://localhost:3000

## 主要功能

### 用户认证
- 用户注册/登录
- JWT Token 认证
- 自动 Token 刷新和过期处理

### 简历管理
- 创建/编辑/删除简历
- 多版本管理
- 乐观锁版本控制

### AI 智能生成流程
1. 用户粘贴原始简历文本
2. AI 提取结构化信息
3. AI 智能生成追问问题（必填项/建议项）
4. 用户回答补充信息
5. 生成完整简历 Profile

### AI 内容优化
- 使用 STAR 法则优化描述
- 量化工作成果
- 针对目标岗位优化关键词

### 模板与导出
- 5 套精美模板（极简专业版、校园求职版、英文版、现代科技版、创意设计版）
- 实时 HTML 预览
- PDF 导出（A4 尺寸）
- 打印支持

## API 概览

### 认证模块

| 方法 | 端点 | 说明 |
|------|------|------|
| POST | /api/auth/register | 用户注册 |
| POST | /api/auth/login | 用户登录 |
| GET | /api/user/me | 获取当前用户 |

### 简历模块

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | /api/resume/profiles | 简历列表 |
| POST | /api/resume/profiles | 创建简历 |
| GET | /api/resume/profiles/{id} | 简历详情 |
| PUT | /api/resume/profiles/{id} | 更新简历 |
| DELETE | /api/resume/profiles/{id} | 删除简历 |

### AI 引导模块

| 方法 | 端点 | 说明 |
|------|------|------|
| POST | /api/resume/intake | AI 分析原文 |
| POST | /api/resume/answer | 提交答案 |
| POST | /api/resume/session/{id}/commit | 提交会话 |
| POST | /api/resume/optimize/{id} | AI 优化内容 |

### 模板与文档模块

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | /api/templates/list | 模板列表 |
| GET | /api/templates/{id} | 模板详情 |
| POST | /api/resume/generate | 生成文档 |
| GET | /api/resume/doc/{id} | 文档详情 |
| GET | /api/resume/doc/{id}/export | 导出 PDF |

## 环境变量配置

### 后端配置 (.env)

```bash
# 应用配置
DEBUG=True
SECRET_KEY=your-secret-key-change-in-production

# 数据库
DATABASE_URL=sqlite:///./resume_platform.db

# JWT 认证
ACCESS_TOKEN_EXPIRE_MINUTES=120

# LLM 服务
LLM_API_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=your-api-key-here
LLM_MODEL=deepseek-chat
LLM_TIMEOUT=120

# 文件存储
UPLOAD_DIR=./uploads
PDF_OUTPUT_DIR=./outputs/pdf
```

## 默认模板

| 模板 ID | 名称 | 适用场景 |
|---------|------|----------|
| tpl_minimal | 极简专业版 | 社招技术岗位 |
| tpl_campus | 校园求职版 | 应届生校招 |
| tpl_english | English Professional | 外企/海外求职 |
| tpl_modern | 现代科技版 | 互联网/科技行业 |
| tpl_creative | 创意设计版 | 设计/创意岗位 |

## 开发说明

### 目录说明

以下目录/文件已在 `.gitignore` 中忽略：

```
# 系统文件
.DS_Store

# Claude Code 配置（个人配置）
AGENTS.md
CLAUDE.md
.claude

# 后端
backend/.env              # 环境变量（包含敏感信息）
backend/venv              # Python 虚拟环境
backend/app/__pycache__   # Python 缓存

# 前端
frontend/node_modules     # npm 依赖
frontend/venv             # 虚拟环境（如有）
```

### 详细文档

- [后端开发文档](./backend/README.md)
- [前端开发文档](./frontend/README.md)
- [项目执行书](./项目执行书.md) - 包含完整的 API 设计、数据模型、实现细节

## 贡献指南

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

## License

MIT
