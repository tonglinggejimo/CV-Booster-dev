# 项目启动指南（临时版）

> 目标：最快速跑通后端 + 前端联调 Demo。后续根据技术演进补充数据库迁移、CI、部署说明。

## 环境要求
- Python 3.10+
- Node.js 18+（建议使用 pnpm 或 npm）
- 本地可写权限（SQLite 会生成 `backend/app/cvbooster.db`）

## 后端启动（FastAPI）
1. 安装依赖：
   ```bash
   cd backend
   pip install -r requirements.txt
   ```
2. 启动服务（默认 8000 端口）：
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
3. 验证：
   - 健康检查：`GET http://127.0.0.1:8000/health`
   - Swagger 文档：`http://127.0.0.1:8000/docs`
4. 数据库：
   - 首次启动自动创建 SQLite 文件 `backend/app/cvbooster.db`
   - 自动种子模板表（两条模板数据）

## 前端启动（React + Vite）
1. 安装依赖：
   ```bash
   cd frontend
   npm install
   ```
2. 启动开发服务器（默认 5173 端口，已代理到后端 8000）：
   ```bash
   npm run dev
   ```
3. 访问 `http://localhost:5173`
   - `/login` 登录/注册
   - `/profiles` 简历列表/创建
   - `/intake` 粘贴原文 → Stub AI 引导 → 保存简历
   - `/profiles/:id` 选择模板生成预览、查看历史
   - `/templates` 查看模板列表

## 环境变量
- 前端可选：`VITE_API_BASE`（默认空，使用 Vite 代理到 127.0.0.1:8000）
- 后端：当前使用默认配置，`settings.secret_key` 等在 `backend/app/core/config.py`，上线前请替换。

## 已知待办
- 后端：替换 LLM/模板 stub 为真实实现，引入 Alembic 迁移，完善字段校验。
- 前端：补充表单校验、错误提示与加载态，接入真实生成/导出流程。
- 安全：使用更强的密钥和凭据管理，配置 CORS 白名单。
