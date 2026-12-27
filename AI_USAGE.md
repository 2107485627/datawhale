# AI 使用说明

## 分工与占比

我使用 **OpenAI Codex** 协助开发 Datawhale 助教招募系统。我估算最终提交的代码中，**AI 与我的贡献比例约为 7∶3**（AI 约 70%，我约 30%）。架构设计、代码审查和图片生成单独说明。

- **我负责**整体架构设计、技术选型、代码审查和调整。我确定了 Vue 的页面与状态管理方式、FastAPI 的三层结构，并逐项核对报名、审核和助教权限的实现。
- **AI 主要负责**编写后端接口、业务逻辑、SQL 和自动化测试，生成页面插图与图标（如[横幅](frontend/public/banner.svg)和[机器人](frontend/public/robot.svg)）。Codex 还协助我梳理飞书需求、实现部分前端页面、联调接口并整理文档。

## 审查和联调中发现的问题

1. **页面职责混在一起。** 我检查 `src` 目录时发现，`App.vue` 直接处理报名和页面切换。我调整了组件分工，根组件只保留公共页头和路由出口，页面放入 `views`，路由由 Vue Router 管理，共享状态交给 Pinia。
2. **新数据库缺少昵称。** 对照题目的用户模型检查建表语句时，发现 `users` 缺少 `nickname`。我要求直接修正[建表 SQL](backend/app/schema.sql) 和初始化数据，并用空库验证首次登录和刷新页面都能返回昵称。
3. **本地登录返回 403。** 联调时发现 Vite 代理改变了请求的 Host，导致后端来源检查失败。将[代理配置](frontend/vite.config.ts)中的 `changeOrigin` 设为 `false`，保留原始 Host，再验证登录和审核流程。

## 验证方式

激活后端虚拟环境后，在项目根目录运行 `python -m pytest -q`。36 项测试全部通过，覆盖重复报名、并发审核、权限收回、同步回滚和每日统计等场景。每个业务用例使用独立的 SQLite 测试库。

在 `frontend` 目录运行 `npm run build` 检查类型和构建，用 Edge 验证桌面和手机布局。Docker 使用独立数据卷验证首次初始化和重启后的数据保留。

[设计与取舍](DESIGN.md) · [运行及复现步骤](README.md) · [业务测试](backend/tests/test_api.py) · [接口文档测试](backend/tests/test_openapi.py)
