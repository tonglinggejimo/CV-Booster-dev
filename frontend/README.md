# AI Resume Frontend

AI驱动的简历生成平台前端

## 技术栈

- React 18 + TypeScript
- Vite - 构建工具
- React Router v6 - 路由
- Ant Design 5 - UI组件库
- Axios - HTTP客户端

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

前端将运行在 http://localhost:3000

### 3. 构建生产版本

```bash
npm run build
```

## 项目结构

```
frontend/
├── src/
│   ├── components/     # 可复用组件
│   │   └── Layout/     # 布局组件
│   ├── pages/          # 页面组件
│   │   ├── Login.tsx
│   │   ├── Register.tsx
│   │   ├── ResumeList.tsx
│   │   ├── ResumeEdit.tsx
│   │   ├── AIGuide.tsx
│   │   ├── Templates.tsx
│   │   └── ResumePreview.tsx
│   ├── services/       # API服务
│   │   └── api.ts
│   ├── store/          # 状态管理
│   │   └── AuthContext.tsx
│   ├── styles/         # 样式文件
│   │   └── index.css
│   ├── App.tsx         # 应用主组件
│   └── main.tsx        # 入口文件
├── index.html
├── package.json
├── tsconfig.json
└── vite.config.ts
```

## 页面说明

### 登录/注册页
- `/login` - 用户登录
- `/register` - 用户注册

### 简历列表页
- `/resume` - 查看、管理所有简历

### AI生成简历
- `/resume/new` - 通过AI引导生成简历
  1. 输入原始简历文本
  2. 回答AI追问的问题
  3. 保存生成的结构化简历

### 简历编辑页
- `/resume/edit/:profileId` - 编辑简历内容
  - 基本信息
  - 教育背景
  - 工作经历
  - 项目经历
  - 专业技能

### 简历预览页
- `/resume/preview/:docId` - 预览和导出简历
  - 预览渲染效果
  - 导出PDF
  - 打印

### 模板库
- `/templates` - 浏览可用模板

## 开发说明

### API代理

开发环境下，`/api` 请求会代理到后端服务 `http://localhost:8000`，在 `vite.config.ts` 中配置。

### 认证状态

使用 React Context (`AuthContext`) 管理用户认证状态，token 存储在 localStorage 中。

### 样式

全局样式在 `src/styles/index.css`，组件级样式可使用 CSS Modules 或 Ant Design 的样式覆盖。
