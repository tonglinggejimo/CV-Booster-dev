# AI Resume Platform - Backend

AI驱动的简历生成平台后端服务

## 技术栈

- FastAPI - Web框架
- SQLAlchemy - ORM
- SQLite/MySQL - 数据库
- JWT - 身份认证
- httpx - HTTP客户端（调用LLM API）

## 快速开始

### 1. 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 2. 配置环境变量

创建 `.env` 文件：

```env
# 应用配置
DEBUG=True
SECRET_KEY=your-secret-key-change-in-production

# 数据库
DATABASE_URL=sqlite:///./resume_platform.db

# LLM配置
LLM_API_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=your-api-key
LLM_MODEL=deepseek-chat
```

### 3. 启动服务

```bash
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

或者：

```bash
cd backend/app
python main.py
```

### 4. 访问API文档

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API 接口

### 认证相关

- `POST /api/auth/register` - 用户注册
- `POST /api/auth/login` - 用户登录
- `GET /api/user/me` - 获取当前用户信息

### 简历管理

- `GET /api/resume/profiles` - 获取简历列表
- `GET /api/resume/profiles/{id}` - 获取简历详情
- `POST /api/resume/profiles` - 创建简历
- `PUT /api/resume/profiles/{id}` - 更新简历
- `DELETE /api/resume/profiles/{id}` - 删除简历

### AI引导

- `POST /api/resume/intake` - 提交原始文本，AI抽取结构化数据
- `POST /api/resume/answer` - 回答追问问题
- `POST /api/resume/session/{id}/commit` - 提交会话，保存简历

### 模板与文档

- `GET /api/templates/list` - 获取模板列表
- `GET /api/templates/{id}` - 获取模板详情
- `POST /api/resume/generate` - 生成简历文档
- `GET /api/resume/doc/{id}` - 获取文档详情
- `GET /api/resume/doc/{id}/export?format=pdf` - 导出PDF

## 项目结构

```
backend/
├── app/
│   ├── api/           # API路由
│   ├── core/          # 核心配置
│   ├── models/        # 数据库模型
│   ├── schemas/       # Pydantic模型
│   ├── services/      # 业务服务
│   └── main.py        # 应用入口
├── tests/             # 测试文件
└── requirements.txt   # 依赖
```
