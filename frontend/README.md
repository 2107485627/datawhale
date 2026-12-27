# Vue 前端

项目使用 Vue 3、Vue Router、Pinia、Axios、TypeScript 和 Vite。前端从 FastAPI 读取活动和报名数据。首次运行先按 [根目录启动说明](../README.md) 启动后端并初始化数据库。

## 页面

| 地址 | 页面 | 操作 |
| --- | --- | --- |
| `/login` | [LoginView.vue](src/views/LoginView.vue) | 登录后按账号身份跳转 |
| `/activities` | [ActivitiesView.vue](src/views/ActivitiesView.vue) | 浏览活动并打开 [报名表](src/components/SignupDialog.vue) |
| `/me/applications` | [MySignupsView.vue](src/views/MySignupsView.vue) | 查看个人记录、撤回、改报或进入助教平台 |
| `/admin/applications` | [AdminSignupsView.vue](src/views/AdminSignupsView.vue) | 查看统计、筛选报名、查看表单、审核和导出 CSV 名单 |
| `/activities/:id/workbench` | [WorkbenchView.vue](src/views/WorkbenchView.vue) | 根据服务端返回结果显示活动与助教岗位 |

## 代码位置

- [main.ts](src/main.ts) 注册 Pinia 和路由。[App.vue](src/App.vue) 只显示公共页头与路由出口。
- [router/index.ts](src/router/index.ts) 管理跳转。刷新后由 [session.ts](src/stores/session.ts) 请求当前用户，浏览器自动发送会话 Cookie。
- [signup.ts](src/stores/signup.ts) 负责加载学习者报名记录、提交和撤回。判断有效报名使用活动编号。
- [Notification.vue](src/components/Notification.vue) 显示学习者的通知铃铛，每 30 秒刷新一次。[通知状态](src/stores/notification.ts) 计算未读数，通过 [通知接口](src/api/notification.ts) 读取消息、标记全部已读。
- [SignupTrend.vue](src/components/SignupTrend.vue) 在管理员页面展示所选活动近 7 天的报名趋势。点击活动卡片可以切换图表，筛选报名列表不会改变选中的活动。
- [api/request.ts](src/api/request.ts) 创建 Axios 实例，统一配置 `/api` 前缀、10 秒超时、Cookie 和错误提示。
- [auth.ts](src/api/auth.ts) 负责登录和退出，[activities.ts](src/api/activities.ts) 负责活动和助教平台，[signup.ts](src/api/signup.ts) 负责个人报名，[admin.ts](src/api/admin.ts) 负责审核和统计。
- [api/types.ts](src/api/types.ts) 描述接口数据，[utils/format.ts](src/utils/format.ts) 处理中文显示和北京时间。
- `src/styles/` 存放页面样式。表单输入、弹窗开关和列表筛选条件保留在组件内。

## 运行

```sh
npm ci
npm run dev
npm run build
```

在 `frontend` 目录运行。构建命令另开终端执行。Vite 将 `/api` 代理到本地 8000 端口。外部同步脚本直接请求后端，签名密钥只由后端和脚本使用。
