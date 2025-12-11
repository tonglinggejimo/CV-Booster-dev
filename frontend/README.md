# CV-Booster Frontend

AI 驱动的简历生成平台前端应用

## 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| React | 18.2.0 | UI 框架 |
| TypeScript | 5.2.2 | 类型系统 |
| Vite | 5.0.8 | 构建工具 |
| React Router | 6.21.0 | 路由管理 |
| Ant Design | 5.12.2 | UI 组件库 |
| Axios | 1.6.2 | HTTP 客户端 |
| dayjs | 1.11.10 | 日期处理 |

## 快速开始

### 1. 安装依赖

```bash
cd frontend
npm install
```

### 2. 启动开发服务器

```bash
npm run dev
```

前端应用运行在 http://localhost:3000

### 3. 构建生产版本

```bash
npm run build
```

构建产物在 `dist/` 目录。

### 4. 预览生产构建

```bash
npm run preview
```

## 项目结构

```
frontend/
├── src/
│   ├── App.tsx                 # 主应用组件，路由定义
│   ├── main.tsx                # 入口文件
│   ├── components/             # 可复用组件
│   │   └── Layout/
│   │       └── MainLayout.tsx  # 主布局（导航栏、侧边栏）
│   ├── pages/                  # 页面组件
│   │   ├── Login.tsx           # 登录页
│   │   ├── Register.tsx        # 注册页
│   │   ├── ResumeList.tsx      # 简历列表页
│   │   ├── ResumeEdit.tsx      # 简历编辑页
│   │   ├── AIGuide.tsx         # AI 引导创建页
│   │   ├── Templates.tsx       # 模板选择页
│   │   └── ResumePreview.tsx   # 文档预览页
│   ├── services/               # API 服务
│   │   └── api.ts              # Axios 封装、API 定义
│   ├── store/                  # 状态管理
│   │   └── AuthContext.tsx     # 认证状态（React Context）
│   ├── utils/                  # 工具函数
│   │   └── logger.ts           # 前端日志工具
│   └── styles/                 # 样式文件
│       └── index.css           # 全局样式
├── public/                     # 静态资源
├── index.html                  # HTML 模板
├── package.json                # 依赖配置
├── tsconfig.json               # TypeScript 配置
└── vite.config.ts              # Vite 配置
```

## 路由结构

```
/
├── /login                      # 登录页（公开）
├── /register                   # 注册页（公开）
└── / (需要认证)
    ├── /resume                 # 简历列表页
    ├── /resume/new             # AI 引导创建页
    ├── /resume/edit/:profileId # 简历编辑页
    ├── /resume/preview/:docId  # 文档预览页
    └── /templates              # 模板选择页
```

### 路由守卫

- 未登录用户访问受保护路由 → 自动重定向到 `/login`
- 已登录用户访问 `/login` 或 `/register` → 自动重定向到 `/resume`

## 页面说明

### 登录页 (`/login`)

- 邮箱/密码登录
- 表单验证
- 错误提示
- 注册页链接

### 注册页 (`/register`)

- 邮箱/密码/姓名注册
- 密码强度验证
- 注册成功自动登录
- 登录页链接

### 简历列表页 (`/resume`)

- 展示用户所有简历
- 支持分页
- 操作：新建、编辑、删除、预览
- 显示最后修改时间

### AI 引导创建页 (`/resume/new`)

多步骤 AI 引导流程：

1. **输入原始文本**：粘贴简历内容或自由描述
2. **设置目标**：选择目标岗位、行业、语言
3. **AI 分析**：调用 `/api/resume/intake`，AI 提取结构化数据
4. **回答问题**：展示 AI 生成的补充问题，用户填写答案
5. **提交保存**：调用 `/api/resume/session/{id}/commit` 创建简历

### 简历编辑页 (`/resume/edit/:profileId`)

结构化表单编辑：

- **基本信息**：姓名、邮箱、电话、城市、GitHub、LinkedIn
- **个人简介**：文本域
- **教育背景**：学校、学位、专业、时间、GPA、描述
- **工作经历**：公司、职位、时间、地点、描述
- **项目经历**：项目名、角色、时间、描述
- **专业技能**：技能名、熟练度、年限
- **获奖经历**：奖项名、时间、描述
- **证书资质**：证书名、获得时间

功能按钮：
- **保存**：保存当前编辑内容
- **AI 优化**：调用 `/api/resume/optimize/{id}` 优化内容描述
- **生成预览**：选择模板并生成文档

### 模板选择页 (`/templates`)

- 展示 5 套可用模板
- 支持按语言筛选
- 支持按标签筛选
- 点击选择模板

### 文档预览页 (`/resume/preview/:docId`)

- HTML 预览渲染
- PDF 导出按钮
- 返回编辑按钮
- 打印支持

## API 客户端

### 配置

```typescript
// src/services/api.ts
const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' }
})
```

### 请求拦截器

- 自动添加 `Authorization: Bearer {token}` 头
- 生成请求 ID 用于日志追踪
- 记录请求开始时间

### 响应拦截器

- 检查业务错误码（`code !== 0`）
- 处理 401 未授权：清除 Token，跳转登录页
- 显示错误消息（Ant Design message）
- 记录响应时间

### API 模块

```typescript
// 认证
authApi.register(data)
authApi.login(data)
authApi.getMe()

// 简历
resumeApi.list(params)
resumeApi.get(profileId)
resumeApi.create(data)
resumeApi.update(profileId, data)
resumeApi.delete(profileId)

// AI 引导
llmApi.intake(data)      // 超时 3 分钟
llmApi.answer(data)      // 超时 3 分钟
llmApi.commit(sessionId, data)
llmApi.optimize(profileId)  // 超时 3 分钟

// 模板
templateApi.list(params)
templateApi.get(templateId)

// 文档
documentApi.generate(data)
documentApi.get(docId)
documentApi.export(docId, format)
```

## 状态管理

### AuthContext

使用 React Context 管理认证状态：

```typescript
interface AuthContextType {
  user: User | null
  isAuthenticated: boolean
  loading: boolean
  login(email: string, password: string): Promise<void>
  register(email: string, password: string, name?: string): Promise<void>
  logout(): void
}
```

### Token 存储

- 登录成功后存储到 `localStorage`
- Key: `access_token`、`user`
- 应用启动时自动检查并恢复状态

## 开发配置

### API 代理

开发环境下，`/api` 请求代理到后端服务：

```typescript
// vite.config.ts
export default defineConfig({
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  }
})
```

### 超时配置

| 接口类型 | 超时时间 |
|----------|----------|
| 普通接口 | 30 秒 |
| LLM 接口 | 180 秒（3 分钟） |

### 忽略的文件

以下文件/目录已在 `.gitignore` 中忽略：

```
node_modules/     # npm 依赖
venv/             # 虚拟环境（如有）
dist/             # 构建产物
```

## 样式说明

### 全局样式

`src/styles/index.css` 包含：

- CSS 变量定义（颜色、间距）
- 全局重置样式
- 通用布局样式
- 响应式断点

### 组件样式

- 使用 Ant Design 组件库
- 支持 CSS Modules
- 支持内联样式覆盖

## 构建命令

```bash
# 开发
npm run dev

# 构建
npm run build

# 预览
npm run preview

# 类型检查
npm run type-check

# 代码检查
npm run lint
```
