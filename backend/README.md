# CV-Booster Backend

AI 驱动的简历生成平台后端服务

## 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| FastAPI | 0.109.0 | Web 框架 |
| SQLAlchemy | 2.0.25 | ORM |
| Pydantic | 2.5.3 | 数据验证 |
| python-jose | 3.3.0 | JWT 处理 |
| passlib | 1.7.4 | 密码哈希 |
| httpx | 0.26.0 | HTTP 客户端 |
| Playwright | 1.41.0 | PDF 生成 |
| Jinja2 | 3.1.2 | 模板引擎 |

## 快速开始

### 1. 创建虚拟环境

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件：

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

### 4. 安装 Playwright（PDF 导出）

```bash
playwright install chromium
```

### 5. 启动服务

```bash
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

或使用内置启动：

```bash
cd app
python main.py
```

### 6. 访问 API 文档

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 项目结构

```
backend/
├── app/
│   ├── api/                    # API 路由层
│   │   ├── auth.py            # 认证 API（注册、登录）
│   │   ├── resume.py          # 简历 CRUD API
│   │   ├── llm.py             # LLM 引导 API（intake、answer、commit、optimize）
│   │   ├── template.py        # 模板与文档 API（generate、export）
│   │   └── deps.py            # 依赖注入（认证中间件）
│   ├── core/                   # 核心配置
│   │   ├── config.py          # 应用配置（环境变量）
│   │   ├── database.py        # 数据库连接
│   │   ├── security.py        # JWT、密码哈希
│   │   └── logging.py         # 日志配置
│   ├── models/                 # 数据库模型
│   │   ├── user.py            # 用户模型
│   │   ├── resume.py          # 简历、文档模型
│   │   ├── template.py        # 模板模型
│   │   └── llm_session.py     # LLM 会话模型
│   ├── schemas/                # Pydantic 数据模式
│   │   └── __init__.py        # 请求/响应模式定义
│   ├── services/               # 业务服务层
│   │   ├── llm_service.py     # LLM 调用服务
│   │   └── template_service.py # 模板渲染服务
│   └── main.py                 # 应用入口
├── templates/
│   └── engines/               # HTML 模板文件
├── outputs/
│   └── pdf/                   # 生成的 PDF 文件
├── logs/                      # 日志文件
├── requirements.txt
├── .env.example
└── resume_platform.db         # SQLite 数据库（开发）
```

## API 接口

### 认证模块

| 方法 | 端点 | 说明 | 请求体 |
|------|------|------|--------|
| POST | /api/auth/register | 用户注册 | `{email, password, name?}` |
| POST | /api/auth/login | 用户登录 | `{email, password}` |
| GET | /api/user/me | 获取当前用户 | - |

### 简历模块

| 方法 | 端点 | 说明 | 请求体 |
|------|------|------|--------|
| GET | /api/resume/profiles | 简历列表 | - |
| POST | /api/resume/profiles | 创建简历 | `{request: {...}}` |
| GET | /api/resume/profiles/{id} | 简历详情 | - |
| PUT | /api/resume/profiles/{id} | 更新简历 | `{request: {...}}` |
| DELETE | /api/resume/profiles/{id} | 删除简历 | - |

### AI 引导模块

| 方法 | 端点 | 说明 | 请求体 |
|------|------|------|--------|
| POST | /api/resume/intake | AI 分析原文 | `{intake_data: {raw_text, language?, ...}}` |
| POST | /api/resume/answer | 提交答案 | `{answer_data: {session_id, answers, ...}}` |
| POST | /api/resume/session/{id}/commit | 提交会话 | `{commit_data: {title?}}` |
| POST | /api/resume/optimize/{id} | AI 优化内容 | `{}` |

### 模板与文档模块

| 方法 | 端点 | 说明 | 请求体 |
|------|------|------|--------|
| GET | /api/templates/list | 模板列表 | - |
| GET | /api/templates/{id} | 模板详情 | - |
| POST | /api/resume/generate | 生成文档 | `{request: {profile_id, template_id}}` |
| GET | /api/resume/doc/{id} | 文档详情 | - |
| GET | /api/resume/doc/{id}/export | 导出 PDF | `?format=pdf` |

## 统一响应格式

```json
{
  "code": 0,
  "message": "ok",
  "data": {}
}
```

### 错误码

| 错误码 | 含义 | 说明 |
|--------|------|------|
| 0 | 成功 | - |
| 1001 | 参数错误 | 请求体格式不正确 |
| 1002 | 未登录/Token失效 | Token 过期或无效 |
| 1003 | 权限不足 | 访问他人资源 |
| 1004 | 版本冲突 | 乐观锁冲突 |
| 2001 | 资源不存在 | 简历/模板/文档不存在 |
| 3001 | LLM 服务错误 | AI 服务超时或异常 |
| 5000 | 服务器错误 | 未知异常 |

## 数据库模型

### users

```sql
user_id, email, password_hash, name, phone, status, preferences, created_at, updated_at
```

### resume_profiles

```sql
profile_id, user_id, title, language, target_position, target_industry,
basic_info (JSON), summary, education_list (JSON), experience_list (JSON),
project_list (JSON), skill_list (JSON), certificate_list (JSON),
achievement_list (JSON), extra_sections (JSON), version, created_at, updated_at
```

### resume_documents

```sql
doc_id, profile_id, user_id, template_id, render_data (JSON),
export_meta (JSON), status, created_at, updated_at
```

### templates

```sql
template_id, name, description, thumbnail_url, supported_language,
tags (JSON), version, status, layout_config (JSON), created_at, updated_at
```

### llm_sessions

```sql
session_id, user_id, profile_id, raw_input_text, structured_data (JSON),
missing_questions (JSON), language, target_position, target_industry,
step_index, status, created_at, updated_at
```

## 默认模板

系统启动时自动初始化 5 个模板：

| ID | 名称 | 文件 |
|----|------|------|
| tpl_minimal | 极简专业版 | minimal_professional.html |
| tpl_campus | 校园求职版 | campus_hiring.html |
| tpl_english | English Professional | english_professional.html |
| tpl_modern | 现代科技版 | modern_tech.html |
| tpl_creative | 创意设计版 | creative_design.html |

## LLM 服务

### 支持的 LLM 提供商

- DeepSeek（默认）
- OpenAI 兼容接口
- 硅基流动

### Mock 模式

未配置 `LLM_API_KEY` 时，系统自动使用 Mock 模式返回测试数据。

### 超时配置

LLM 相关接口超时时间为 120 秒（可配置）。

## 开发说明

### 忽略的文件

以下文件/目录已在 `.gitignore` 中忽略：

```
.env              # 环境变量（包含敏感信息）
venv/             # Python 虚拟环境
__pycache__/      # Python 缓存
```

### 日志

- 开发环境：输出到控制台
- 生产环境：输出到 `logs/app.log`

### 数据库迁移

当前使用 SQLAlchemy 自动创建表。如需迁移工具，可集成 Alembic。
