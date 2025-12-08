# AI 简历生成平台

一个AI驱动的智能简历生成平台，帮助用户快速创建专业简历。

## 项目特点

- **AI智能引导**：输入原始简历信息，AI自动提取结构化数据并引导补充缺失信息
- **多套精美模板**：提供多种专业简历模板，支持中英文
- **实时预览**：即时预览简历效果
- **PDF导出**：一键导出高质量PDF文件
- **多版本管理**：支持创建和管理多份简历

## 项目结构

```
.
├── backend/            # 后端服务 (Python FastAPI)
│   ├── app/
│   │   ├── api/       # API路由
│   │   ├── core/      # 核心配置
│   │   ├── models/    # 数据库模型
│   │   ├── schemas/   # Pydantic模型
│   │   ├── services/  # 业务服务
│   │   └── main.py    # 应用入口
│   └── requirements.txt
│
├── frontend/           # 前端应用 (React + TypeScript)
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── store/
│   │   └── styles/
│   └── package.json
│
├── templates/          # 简历模板引擎
│   ├── engines/       # 模板文件
│   └── static/        # 静态资源
│
└── CLAUDE.md          # Claude Code 指南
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

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 配置 LLM API Key 等

# 启动服务
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

后端 API 文档: http://localhost:8000/docs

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
- JWT token 认证

### 简历管理
- 创建/编辑/删除简历
- 多版本管理（校招版、社招版、英文版等）

### AI智能生成
1. 用户粘贴原始简历文本
2. AI提取结构化信息
3. AI生成追问问题
4. 用户回答补充信息
5. 生成完整简历

### 模板与导出
- 5套精美模板
- 实时预览
- PDF导出
- 打印支持

## API 概览

| 模块 | 端点 | 说明 |
|------|------|------|
| 认证 | POST /api/auth/register | 用户注册 |
| 认证 | POST /api/auth/login | 用户登录 |
| 用户 | GET /api/user/me | 获取当前用户 |
| 简历 | GET /api/resume/profiles | 简历列表 |
| 简历 | POST /api/resume/profiles | 创建简历 |
| 简历 | PUT /api/resume/profiles/{id} | 更新简历 |
| AI | POST /api/resume/intake | AI分析原文 |
| AI | POST /api/resume/answer | 提交答案 |
| 模板 | GET /api/templates/list | 模板列表 |
| 文档 | POST /api/resume/generate | 生成文档 |
| 文档 | GET /api/resume/doc/{id}/export | 导出PDF |

## 技术栈

### 后端
- FastAPI - Web框架
- SQLAlchemy - ORM
- SQLite/MySQL - 数据库
- JWT - 身份认证
- httpx - HTTP客户端

### 前端
- React 18 - UI框架
- TypeScript - 类型安全
- Vite - 构建工具
- Ant Design - 组件库
- React Router - 路由

### LLM
- 支持 OpenAI 兼容接口
- 支持 DeepSeek、硅基流动等

## 开发说明

详细的开发指南请参阅:
- [后端开发文档](./backend/README.md)
- [前端开发文档](./frontend/README.md)
- [Claude Code 指南](./CLAUDE.md)

## License

MIT
