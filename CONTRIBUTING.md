# 贡献指南 (Contributing Guide)

欢迎参与 CV-Booster-dev 项目！本文档将指导您如何高效地与团队协作。

## 📋 目录

- [快速开始](#快速开始)
- [阶段一：奠定基础](#-阶段一奠定基础-项目启动时)
- [阶段二：核心协作流程](#-阶段二核心协作流程-日常开发)
- [分支命名规范](#分支命名规范)
- [提交信息规范](#提交信息规范)
- [Pull Request 规范](#pull-request-规范)
- [如何报告 Bug](#如何报告-bug)
- [如何提交新功能](#如何提交新功能)
- [总结](#总结高效协作的三个关键)

---

## 快速开始

根据您的角色，选择相应的设置方式：

### 方式一：团队协作者 (Collaborator)

如果您已被添加为仓库的 **Collaborator**（协作者），**不需要 Fork**，可以直接克隆原仓库：

1. **克隆原仓库**：
   ```bash
   git clone https://github.com/original-owner/CV-Booster-dev.git
   cd CV-Booster-dev
   ```

2. **创建新分支**：
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **开始开发**，遵循本文档的协作流程

4. **推送分支并创建 PR**：
   ```bash
   git push origin feature/your-feature-name
   ```
   然后在 GitHub 上创建 Pull Request

> **注意**：即使您是 Collaborator，也**不能**直接向 `main` 分支推送代码。所有变更都必须通过 Pull Request 进行。

### 方式二：外部贡献者

如果您是外部贡献者（未被添加为 Collaborator），需要 Fork 仓库：

1. **Fork 本仓库**到您的 GitHub 账号（点击仓库右上角的 "Fork" 按钮）

2. **克隆您的 Fork**：
   ```bash
   git clone https://github.com/your-username/CV-Booster-dev.git
   cd CV-Booster-dev
   ```

3. **添加上游仓库**（可选，但推荐）：
   ```bash
   git remote add upstream https://github.com/original-owner/CV-Booster-dev.git
   ```
   这样可以方便地同步原仓库的最新代码：
   ```bash
   git fetch upstream
   git checkout main
   git merge upstream/main
   ```

4. **创建新分支**：
   ```bash
   git checkout -b feature/your-feature-name
   ```

5. **开始开发**，遵循本文档的协作流程

6. **推送分支并创建 PR**：
   ```bash
   git push origin feature/your-feature-name
   ```
   然后在 GitHub 上从您的 Fork 向原仓库创建 Pull Request

---

## 🚀 阶段一：奠定基础 (项目启动时)

在团队开始编写代码之前，先花时间设置好仓库（Repository）是至关重要的。

### 1. 明确主分支 (Main Branch)

- 确定一个**受保护的、始终保持稳定可部署**的主分支。本项目使用 `main` 分支。
- **黄金法则：** 任何人都**绝不能**直接向 `main` 分支推送（push）代码。所有的变更都必须通过"拉取请求"（Pull Request）来合入。

### 2. 设置分支保护规则 (Branch Protection Rules)

在 GitHub 仓库的 `Settings` > `Branches` 中，为 `main` 分支添加保护规则。

**强烈建议开启：**

- **Require a pull request before merging (合并前必须发起 Pull Request)**：这是协作的核心。
- **Require approvals (需要审查批准)**：设置至少需要 1-2 个团队成员的 "Approve" (批准) 才能合并。
- **Require status checks to pass before merging (合并前需要状态检查通过)**：如果您设置了自动化测试 (CI)，这个选项能确保不通过测试的代码无法被合并。
- **Do not allow bypassing the above settings (不允许绕过上述设置)**：确保所有成员都必须遵守规则。

### 3. 完善基础文档

- **`README.md`**：清晰说明项目的用途、如何安装、如何运行。一个好的 README 是团队成员（尤其是新成员）的"导航仪"。
- **`CONTRIBUTING.md`**：**(协作关键)** 明确说明团队的协作流程（即本文档）。
- **`.gitignore`**：确保所有团队成员忽略掉本地配置文件、依赖包 (`node_modules` 等) 和系统文件。

---

## 🔄 阶段二：核心协作流程 (日常开发)

这是团队每天都要遵循的循环。这个流程通常被称为 **"GitHub Flow"**，它以 Pull Request (PR) 为中心。

**流程概览：** `创建 Issue` → `拉取新分支` → `编码与提交` → `发起 Pull Request` → `代码审查 (Code Review)` → `合并`

### 1. 一切始于 Issue (任务)

无论是 Bug 还是新功能，都应该先在 GitHub 的 **`Issues`** 模块中创建一个 Issue。

**好处：**

- **任务追踪：** 所有人都能看到目前有哪些任务、谁在负责。
- **集中讨论：** 可以在 Issue 下方讨论需求的细节，而不是在微信或 Slack 里。
- **使用 Labels (标签)**：如 `bug`, `feature`, `documentation`, `enhancement`, `question` 等。
- **使用 Assignees (指派人)**：明确任务负责人。
- **使用 Milestones (里程碑)**：将相关 Issue 组织到项目里程碑中。

**Issue 模板示例：**

```markdown
## 问题描述
清晰描述问题或需求

## 复现步骤（如果是 Bug）
1. 
2. 
3. 

## 预期行为
描述您期望发生什么

## 实际行为
描述实际发生了什么

## 环境信息
- 操作系统：
- 浏览器/版本：
- 其他相关信息：
```

### 2. 拉取新分支 (Branch)

当一个成员开始处理某个 Issue (例如 Issue #42) 时，应该：

1. **确保本地 `main` 分支是最新的：**
   
   **如果您是 Collaborator（直接克隆原仓库）：**
   ```bash
   git checkout main
   git pull origin main
   ```
   
   **如果您是外部贡献者（Fork 了仓库）：**
   ```bash
   git checkout main
   git pull upstream main  # 从原仓库拉取最新代码
   git push origin main    # 可选：同步到您的 Fork
   ```

2. **创建一个描述性的新分支：**
   ```bash
   git checkout -b feature/user-profile
   # 或
   git checkout -b fix/issue-42
   ```

   分支命名规范详见 [分支命名规范](#分支命名规范) 部分。

### 3. 编码与提交 (Code & Commit)

在该新分支上进行开发。

**最佳实践：**

- **小步提交 (Atomic Commits)：** 每次只提交一个逻辑上完整的改动（例如"完成登录表单UI"，而不是"改了好多东西"）。
- **清晰的 Commit Message：** 清楚地描述这个提交*做了什么*。详见 [提交信息规范](#提交信息规范)。
- **频繁推送：** 定期将代码推送到远程分支，便于备份和协作。

**提交示例：**

```bash
# 好的提交
git commit -m "feat: 添加用户登录表单UI组件"

# 不好的提交
git commit -m "更新"
```

### 4. 发起 Pull Request (PR)

当功能开发完毕（或需要反馈时），将该分支推送到 GitHub，并创建一个 **Pull Request** (PR)，目标分支设置为 `main`。

**推送分支：**

- **Collaborator（协作者）：** 直接推送到原仓库
  ```bash
  git push origin feature/your-feature-name
  ```

- **外部贡献者：** 推送到您的 Fork
  ```bash
  git push origin feature/your-feature-name
  ```

然后在 GitHub 上创建 Pull Request（Collaborator 从原仓库的分支创建，外部贡献者从 Fork 向原仓库创建）。

**PR 的描述 (Description) 至关重要：**

- **关联 Issue：** 写入 `Closes #42` 或 `Fixes #42`，这样当 PR 被合并时，对应的 Issue 也会自动关闭。
- **说明改动：** 清晰描述"做了什么？"、"为什么这么做？"。
- **如何测试：** 告诉审查者（Reviewer）应该如何验证你的改动。
- **(可选) 截图/GIF：** 如果是 UI 改动，附上截图非常有帮助。

**PR 模板示例：**

```markdown
## 变更类型
- [ ] Bug 修复
- [ ] 新功能
- [ ] 文档更新
- [ ] 重构
- [ ] 其他

## 变更描述
简要描述本次 PR 的变更内容

## 关联 Issue
Closes #42

## 测试说明
描述如何测试这些变更

## 截图（如适用）
[在此添加截图]

## 检查清单
- [ ] 代码遵循项目规范
- [ ] 已添加必要的测试
- [ ] 已更新相关文档
- [ ] 所有测试通过
```

### 5. 代码审查 (Code Review)

PR 发起后，在 PR 页面 @ 你的同事（或使用 `Request Reviewer` 功能）来进行代码审查。

**审查者的责任：**

- 检查代码逻辑是否正确、是否健壮。
- 是否符合团队的编码规范。
- 是否引入了新的 Bug。
- 代码是否易于理解和维护。
- 是否有性能问题。

**审查的艺术：** 保持**建设性**和**尊重**。使用 GitHub 的 "Suggest Changes" 功能可以直接提出修改建议。

**审查反馈示例：**

```markdown
✅ 好的反馈：
"这里可以考虑使用更语义化的变量名，比如 `userProfile` 而不是 `data`"

❌ 不好的反馈：
"这代码太烂了"
```

**发起人的责任：** 根据反馈进行修改，并再次推送（push）到*同一个*分支（PR 会自动更新）。如果讨论后决定不修改，请在评论中说明原因。

### 6. 合并 (Merge)

当 PR 获得足够的批准（例如 1 票或 2 票 "Approve"），并且所有自动化检查（CI）都通过时：

- 点击 "Merge" 按钮将代码合入 `main` 分支。
- **推荐使用 `Squash and merge`**：它会将这个分支上的所有小提交合并成一个大提交，再并入 `main`，这能让 `main` 分支的历史记录非常干净。
- 合并后，**删除**这个特性分支，保持仓库整洁。

---

## 分支命名规范

为了保持仓库的整洁和可追溯性，请遵循以下分支命名规范：

**格式：** `<类型>/<简短描述>`

**类型前缀：**

- `feature/` - 新功能（例如：`feature/user-authentication`）
- `fix/` - Bug 修复（例如：`fix/login-error`）
- `bugfix/` - 与 `fix/` 同义，可互换使用
- `hotfix/` - 紧急修复（例如：`hotfix/security-patch`）
- `refactor/` - 代码重构（例如：`refactor/api-structure`）
- `docs/` - 文档更新（例如：`docs/api-documentation`）
- `test/` - 测试相关（例如：`test/unit-tests`）
- `chore/` - 构建过程或辅助工具的变动（例如：`chore/update-dependencies`）
- `style/` - 代码格式调整（例如：`style/format-code`）

**命名要求：**

- 使用小写字母
- 使用连字符 `-` 分隔单词，不要使用下划线
- 保持简短但描述性（建议 3-5 个单词）
- 可以包含 Issue 编号（例如：`feature/42-user-profile`）

**示例：**

```bash
✅ 好的分支名：
- feature/user-profile-page
- fix/issue-42-login-bug
- docs/api-documentation
- refactor/auth-module

❌ 不好的分支名：
- my-feature
- fix_bug
- new-stuff
- 123
```

---

## 提交信息规范

我们遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范，格式如下：

**格式：** `<类型>(<范围>): <描述>`

**类型（Type）：**

- `feat`: 新功能
- `fix`: Bug 修复
- `docs`: 文档变更
- `style`: 代码格式（不影响代码运行的变动）
- `refactor`: 重构（既不是新增功能，也不是修复 Bug）
- `perf`: 性能优化
- `test`: 添加或修改测试
- `chore`: 构建过程或辅助工具的变动
- `ci`: CI 配置文件和脚本的变更

**范围（Scope，可选）：** 说明提交影响的范围，例如 `auth`, `ui`, `api` 等。

**描述（Description）：** 简短描述本次提交的内容，使用中文或英文。

**示例：**

```bash
✅ 好的提交信息：
- feat(auth): 添加用户登录功能
- fix(ui): 修复登录页面的响应式布局问题
- docs: 更新 API 文档
- refactor(api): 重构用户服务模块
- test(auth): 添加登录功能的单元测试

❌ 不好的提交信息：
- 更新代码
- fix bug
- 修改
- WIP
```

**多行提交信息（可选）：**

对于复杂的变更，可以在第一行后添加详细说明：

```bash
feat(auth): 添加用户登录功能

- 实现邮箱/密码登录
- 添加 JWT token 验证
- 集成错误处理机制

Closes #42
```

---

## Pull Request 规范

### PR 标题规范

PR 标题应遵循与提交信息相同的规范：

**格式：** `<类型>: <简短描述>`

**示例：**

```
✅ 好的 PR 标题：
- feat: 添加用户个人资料页面
- fix: 修复登录表单验证错误
- docs: 更新贡献指南

❌ 不好的 PR 标题：
- 更新
- 新功能
- [WIP] 一些改动
```

### PR 描述模板

创建 PR 时，请使用以下模板填写描述：

```markdown
## 📝 变更类型
请勾选适用的类型：
- [ ] 🐛 Bug 修复
- [ ] ✨ 新功能
- [ ] 📚 文档更新
- [ ] ♻️ 代码重构
- [ ] ⚡️ 性能优化
- [ ] ✅ 测试相关
- [ ] 🔧 构建/工具变更
- [ ] 🎨 代码格式调整

## 📋 变更描述
简要描述本次 PR 的变更内容和目的。

## 🔗 关联 Issue
Closes #42
或
Related to #42

## 🧪 测试说明
描述如何测试这些变更：
1. 步骤 1
2. 步骤 2
3. 预期结果

## 📸 截图（如适用）
[在此添加截图或 GIF]

## ✅ 检查清单
在提交 PR 前，请确保：
- [ ] 代码遵循项目编码规范
- [ ] 已添加必要的测试（如适用）
- [ ] 已更新相关文档
- [ ] 所有现有测试通过
- [ ] 已进行自我代码审查
- [ ] PR 标题和描述清晰完整
```

### PR 大小建议

- **小型 PR（推荐）：** 100-300 行代码变更，易于审查
- **中型 PR：** 300-1000 行代码变更，需要仔细审查
- **大型 PR：** 超过 1000 行，建议拆分成多个小 PR

---

## 如何报告 Bug

如果您发现了 Bug，请按以下步骤报告：

1. **搜索现有 Issue**：确保该 Bug 尚未被报告
2. **创建新 Issue**：使用 `bug` 标签
3. **提供详细信息**：
   - 清晰的 Bug 描述
   - 复现步骤
   - 预期行为 vs 实际行为
   - 环境信息（操作系统、浏览器版本等）
   - 截图或错误日志（如适用）

**Bug 报告模板：**

```markdown
## 🐛 Bug 描述
清晰简洁地描述 Bug

## 🔄 复现步骤
1. 进入 '...'
2. 点击 '....'
3. 滚动到 '....'
4. 看到错误

## ✅ 预期行为
描述您期望发生什么

## ❌ 实际行为
描述实际发生了什么

## 📸 截图
如果适用，添加截图以帮助解释问题

## 💻 环境信息
- 操作系统：[例如 macOS 14.0]
- 浏览器：[例如 Chrome 120.0]
- 项目版本：[例如 v1.0.0]

## 📝 其他信息
添加任何其他关于问题的上下文
```

---

## 如何提交新功能

如果您想提交新功能，请按以下步骤进行：

1. **创建 Feature Issue**：先创建一个 Issue 讨论功能需求
2. **等待反馈**：等待维护者确认功能是否符合项目方向
3. **开始开发**：获得确认后，按照 [核心协作流程](#-阶段二核心协作流程-日常开发) 进行开发
4. **提交 PR**：完成开发后提交 Pull Request

**功能请求模板：**

```markdown
## 💡 功能描述
清晰简洁地描述您想要的功能

## 🎯 问题/需求
这个功能解决了什么问题？或者满足了什么需求？

## 💭 建议的解决方案
描述您希望如何实现这个功能

## 🔄 替代方案
描述您考虑过的其他解决方案

## 📝 其他信息
添加任何其他关于功能请求的上下文或截图
```

---

## 总结：高效协作的三个关键

1. **一个受保护的 `main` 分支**：绝不直接提交。
2. **以 `Pull Request` 为中心**：所有代码变更都必须经过 PR 和 Code Review。
3. **以 `Issue` 驱动开发**：所有工作都有据可循，有明确的讨论和指派。

---

## 📞 需要帮助？

如果您在贡献过程中遇到任何问题，可以：

- 在相应的 Issue 或 PR 中提问
- 查看项目的其他文档
- 联系项目维护者

感谢您的贡献！🎉
