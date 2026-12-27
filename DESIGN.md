# Datawhale 助教招募系统设计

我负责系统的架构设计、技术选型、代码审查和调整。设计时，我把**账号身份、报名状态和活动权限**分开处理。一个学习者可以同时申请多个活动，每个活动独立审核，助教权限只在对应活动中生效。

以演示账号 Erin 为例，她在活动 2 通过审核后，仍用学习者账号登录，从“我的报名”进入活动 2 的助教平台。她在活动 1 没有通过记录，直接访问活动 1 的工作台会收到 403。

[飞书任务原文](https://datawhaler.feishu.cn/docx/Wis5dlvP5o99RtxQMDWcZkFbnae) · [运行与演示](README.md) · [AI 协作分工](AI_USAGE.md) · [本地接口文档](http://127.0.0.1:8000/docs)

## 1. 架构与职责

前端使用 Vue 3、TypeScript、Vue Router、Pinia 和 Axios。后端使用 FastAPI、Pydantic 和 Python 标准库 `sqlite3`。为了方便本地运行和复查业务规则，我选用单文件数据库，将建表约束和查询写成可以直接阅读的 SQL。

### 前端如何分工

- [App.vue](frontend/src/App.vue) 只渲染公共页头和路由出口。[路由配置](frontend/src/router/index.ts) 负责恢复登录态，按身份进入学习者页面或管理员页面。
- [Pinia](frontend/src/stores) 分别管理会话、个人报名和通知。审核列表的筛选条件、页码和当前选中的活动只在[管理员页面](frontend/src/views/AdminSignupsView.vue)使用，保留在组件内。
- [Axios 实例](frontend/src/api/request.ts) 统一设置 `/api` 前缀、超时和 Cookie。[报名接口](frontend/src/api/signup.ts) 负责发送请求，页面根据返回结果显示操作入口。

### 从一次报名看后端三层架构

学习者在报名表选择岗位，前端提交 `POST /api/activities/{activity_id}/applications`。一次请求按下面的顺序执行。

| 层次 | 入口 | 责任 |
| --- | --- | --- |
| 接口层 | [api/signup.py](backend/app/api/signup.py) 的 `submit` | 从会话获取学习者编号，校验岗位、姓名、微信号、身份和学校，按响应模型返回结果 |
| 业务层 | [services/signup.py](backend/app/services/signup.py) 的 `submit` | 开启写事务，检查报名时间和岗位归属，处理重复报名，写入报名成功通知 |
| 数据访问层 | [dao/signup.py](backend/app/dao/signup.py) 的 `insert_signup` | 用参数化 SQL 插入报名，返回新记录编号，遇到唯一性冲突时返回 `None` |

这三个目录按业务使用相同的文件名。修改审核规则查 `admin.py`，工作台权限查 `activities.py`，外部同步查 `sync.py`。业务层决定一次操作包含哪些读写，数据访问层复用同一连接。[db.py](backend/app/db.py) 负责提交或回滚，因此报名和通知要么一起保存，要么一起撤销。

[main.py](backend/app/main.py) 注册路由和异常处理器。业务错误统一返回 `code` 和 `message`，例如重复报名返回 HTTP 409 和 `ACTIVE_EXISTS`。表单格式错误返回 422。

## 2. 数据模型

[建表文件](backend/app/schema.sql) 定义了 7 张表和 1 个视图。一个活动有多个岗位，一个用户可以为不同活动报名，同一活动的多次提交保留各自的记录。

| 表或视图 | 保存的内容 | 关键约束或用途 |
| --- | --- | --- |
| `users` | 登录账号、昵称、密码哈希、账号身份 | `username` 唯一，`nickname` 用于页头展示，报名姓名另存 |
| `sessions` | 令牌摘要、用户编号、过期时间 | 通过摘要查找有效会话，退出时删除对应记录 |
| `activities` | 活动名称、版本、截止时间、开始时间、结束时间 | 每个活动独立记录版本，时间按 Unix 时间戳保存 |
| `roles` | 活动编号、岗位编号、类型、名额 | 活动编号和岗位编号组成主键，同一活动的岗位类型唯一 |
| `signups` | 申请人、活动与岗位、表单、状态、提交及处理时间、审核人 | 用活动和岗位的联合外键保证岗位归属，保留撤回与拒绝历史 |
| `notifications` | 收件人、标题、正文、已读状态、创建时间 | 按当前登录用户读取和标记已读 |
| `sync_events` | 事件编号、活动编号、接收时间 | 事件编号为主键，防止同一事件重复写入 |
| `role_slots` 视图 | 岗位容量与实时余量 | 余量等于总名额减去该岗位已通过人数，列表和审核共用同一计算方式 |

## 3. 报名、审核与助教权限

### 一个人可以改报几次

报名成功后状态为 `pending`。只有待审核记录可以改变状态，处理结果和时间会保留在原记录中。

| 操作 | 操作者 | 结果 | 对名额和后续报名的影响 |
| --- | --- | --- | --- |
| 撤回 | 报名本人 | `withdrawn` | 不占名额，报名期内可重新提交 |
| 拒绝 | 管理员 | `rejected` | 不占名额，报名期内可重新提交 |
| 通过 | 管理员 | `approved` | 占用一个名额，不能撤回或重复报名 |

报名期内，改报次数没有单独的上限，但同一用户在同一活动中最多只能有一条有效报名。每次成功提交都新增一条记录。下面的唯一索引只约束待审核和已通过记录。即使用户同时申请同一活动的两个不同岗位，也只有一条申请能写入。

```sql
CREATE UNIQUE INDEX IF NOT EXISTS one_active_signup
ON signups(user_id, activity_id) WHERE status IN ('pending', 'approved');
```

### 两名管理员同时审核最后一个名额

待审核记录不占名额，满额后仍可提交待审。假设 Alice 和 Bob 正在申请同一岗位的最后一个名额，两名管理员分别点击通过。[审核服务](backend/app/services/admin.py) 为每个请求各开启一个写事务。

1. `BEGIN IMMEDIATE` 先取得写锁，再由 [find_for_review](backend/app/dao/admin.py) 查询报名状态、活动结束时间和岗位余量。
2. 如果 Alice 的审核请求先取得写锁，系统会将她的报名改为已通过，写入通知并提交事务。更新条件包含 `status = 'pending'`，防止覆盖已经处理的结果。
3. Bob 的审核请求随后取得写锁，重新读取到剩余名额为 0，返回 409 和 `ROLE_FULL`，Bob 的报名仍待审核。若等待写锁超过 5 秒，接口返回 503，提示重试。

同一条报名被同时撤回和审核时，也只有一个请求能改变状态。另一个请求返回 409 和 `INVALID_STATE`。这样既避免超额，也避免本人撤回后仍收到通过通知。

### 报名截止和活动结束有什么区别

| 服务端时间 | 新报名 | 审核待审记录 | 已通过者进入本活动工作台 |
| --- | --- | --- | --- |
| 未到截止时间且活动未结束 | 允许 | 允许 | 允许 |
| 已到截止时间，活动尚未结束 | 禁止 | 允许 | 允许 |
| 已到活动结束时间 | 禁止 | 禁止 | 禁止 |

服务端优先判断活动是否结束。截止和结束都在到达对应时刻时生效。只要仍是待审核，报名本人就可以撤回，包括活动结束后。

[我的报名](frontend/src/views/MySignupsView.vue) 根据 `canWorkbench` 显示“助教平台”按钮。审核通过即可进入，无需等到 `startAt`。每次访问 `GET /api/activities/{activity_id}/workbench`，[后端查询](backend/app/dao/activities.py) 都核对当前用户、活动编号、通过状态和最新结束时间。管理员身份本身不授予助教权限。

如果同步把活动结束时间提前到过去，下一次工作台请求就会返回 403。报名历史仍为 `approved`，无需定时清理授权记录。

## 4. 登录与活动同步

### 浏览器会话

[登录服务](backend/app/services/auth.py) 校验密码后生成会话令牌，服务端只保存令牌摘要。浏览器通过 `HttpOnly`、`SameSite=Lax` 的 Cookie 携带令牌，会话有效期为 12 小时。登录和 `GET /api/auth/me` 都返回用户编号、账号、昵称和身份。

后端对每个受保护请求检查身份和权限。未登录返回 401，已登录但没有权限返回 403。浏览器发送带 `Origin` 的 POST 请求时，来源必须与当前站点一致，因此 Vite 和 Nginx 代理均保留原始 Host。

### 外部系统推送活动

外部系统调用 `POST /sync/activities`。我将重复投递和更新顺序分开处理。`eventId` 判断这次推送是否已处理，`activity.version` 判断这份活动数据是否更新。

1. [接口层](backend/app/api/sync.py) 读取原始请求体。`X-Timestamp` 与服务端时间的偏差最多为 300 秒。`X-Signature` 是对“时间戳、英文句点、原始请求体”依次拼接后计算的 HMAC-SHA256 十六进制值。验签通过后解析 JSON，活动时间须带时区。
2. [同步服务](backend/app/services/sync.py) 在写事务内检查 `eventId`。重复事件返回 200、`duplicate: true` 和活动当前版本，不重复写入。
3. 新事件更新已有活动时，显式提供的版本必须更高。例如版本 3 先到，之后收到版本 2，服务端返回 409 和 `latestVersion: 3`。允许跳号。省略版本时，新建默认使用 1，更新自动加 1，此时只能按接收顺序处理。
4. 活动、岗位和事件记录一起提交。已有岗位不能改变类型，缩减后的名额不能小于已通过人数。本次未传的岗位予以保留。任一校验失败都会回滚，修正后可重试该事件。

## 5. 管理统计与扩展功能

### 有效报名与每日报名趋势

管理员需要同时知道当前有多少人报名，以及每天收到了多少次申请。`GET /api/admin/stats` 支持按 `activityId` 筛选，统计覆盖全部记录，未报名的活动也有结果。

假设某活动原先没有报名，Alice 和 Bob 在同一天进行以下操作。

| 操作完成后 | 有效报名 | 待审核 | 已通过 | 当天提交次数 |
| --- | ---: | ---: | ---: | ---: |
| Alice 报名专业助教 | 1 | 1 | 0 | 1 |
| Alice 撤回 | 0 | 0 | 0 | 1 |
| Alice 改报运营助教，Bob 也报名 | 2 | 2 | 0 | 3 |
| 管理员通过 Alice，拒绝 Bob | 1 | 0 | 1 | 3 |

`active` 等于待审核数加已通过数。`total` 包含所有历史记录，接口另列 `withdrawn` 和 `rejected`。`dailyTrend` 按提交时间统计，撤回和审核不会改写过去的提交次数，失败的重复请求也不会增加次数。

[数据访问层](backend/app/dao/admin.py) 按活动和北京时间日期分组。[业务层](backend/app/services/admin.py) 在同一读事务中查询汇总和趋势，补齐含今天在内的最近 7 个自然日，无报名的日期填 0。[趋势图](frontend/src/components/SignupTrend.vue) 切换活动时复用已加载的数据，独立于审核列表的筛选和分页。

### 名单导出

管理员通过 `GET /api/admin/applications/export` 导出当前筛选条件下的完整名单，方便在 Excel 中整理。列表和导出共用 `activityId`、`status` 两个筛选条件，按报名编号倒序排列。导出跨越所有分页，空结果只保留表头。

文件为带 UTF-8 签名的 CSV，状态和岗位显示中文，报名时间采用北京时间。对于表格软件可能识别为公式的文本，导出时在开头加单引号，数据库保留原值。

### 站内通知

报名成功、审核通过或拒绝时，后端在同一事务内保存[通知](backend/app/services/notification.py)，正文保留当时的活动名和岗位。`GET /api/notifications` 读取本人通知，`POST /api/notifications/read` 将本人的通知全部标为已读。

[通知组件](frontend/src/components/Notification.vue) 每 30 秒轮询一次，打开通知框或成功报名时立即刷新，退出后停止轮询并清空缓存。“我的报名”收到新通知后会更新审核结果和助教平台入口。这个方案部署简单，后台审核结果通常要等到下一次轮询才能显示。

### 活动列表缓存

[活动列表接口](backend/app/api/activities.py) 对实际返回的 JSON 字节计算 SHA-256，生成 `ETag`。即使活动版本没有变化，审核通过也会改变岗位余量，到达报名截止时间也会改变列表，因此只比较版本号会漏掉这些变化。

列表使用 `Cache-Control: private, no-cache`。浏览器再次请求时通过 `If-None-Match` 校验，内容相同返回 304 和空响应体，否则返回 200 和完整列表。这样可以节省传输量，服务器仍需查询数据库。其他业务接口默认使用 `no-store`。

## 6. 启动、初始化与部署

本地启动 FastAPI 时，[main.py](backend/app/main.py) 在应用启动阶段调用 `init_db()`。建表语句使用 `IF NOT EXISTS`，重启会保留数据。首次本地演示需要单独运行 [seed.py](backend/scripts/seed.py)。

- 演示活动通过同步接口导入，复用签名、校验和去重逻辑。日常模拟外部推送使用 [push.py](backend/scripts/push.py)。
- 演示账号和 Erin 的已通过记录由初始化脚本直接写入 SQLite，方便首次运行就能检查工作台权限。重复初始化会保留已有账号和报名。

[Docker Compose](compose.yaml) 负责一键启动。后端启动 Uvicorn 前先运行 [init_demo.py](backend/scripts/init_demo.py)，首次通过 `TestClient` 建表并调用 `seed`。导入成功后写入 `datawhale.ready`，标记和数据库都保存在挂载到 `/data` 的命名卷中。重启时两者齐全就跳过数据导入。

后端健康检查通过后启动前端。[Nginx](frontend/nginx.conf) 提供 Vue 构建产物，将 `/api/` 代理至 `backend:8000`。直接刷新页面时返回 `index.html`，由 Vue Router 解析路径。同步脚本直接访问后端端口。

## 7. 设计边界和验证

当前交付面向本地演示。以下取舍决定了系统适用的范围。

- **写入并发。** SQLite 同一时间只允许一个写事务。现有测试验证了两个会话争抢最后一个名额时的结果。大量请求同时写入时可能排队，生产环境的吞吐量仍需单独压测。
- **数据规模。** 通知一次读取本人全部记录，CSV 在内存中生成。演示数据量较小，暂未引入通知分页和流式导出。
- **上线与升级。** 演示账号由脚本创建，未接入真实学习系统或开放自助注册。当前提供新库建表，已有数据库变更字段需要单独迁移。默认演示凭据和同步密钥仅供本地使用。

[业务测试](backend/tests/test_api.py) 使用[独立测试数据库](backend/tests/conftest.py)，[接口文档测试](backend/tests/test_openapi.py) 核对响应模型与错误结构。运行命令见 [README](README.md)。

| 验收规则 | 对应测试 | 重点检查 |
| --- | --- | --- |
| R1 有效报名唯一 | `test_concurrent_signup` | 同一用户并发申请两个岗位，只有一条报名和一条通知 |
| R2 岗位名额 | `test_last_seat` | 两个管理员会话同时审批最后一席，仅一人通过 |
| R3 时间边界 | `test_time_boundaries` | 截止时停止报名，结束前仍可审核 |
| R4 助教权限 | `test_scope_and_revocation` | 禁止跨活动访问，提前结束后权限失效 |
| R5 撤回与审核 | `test_withdraw_vs_approve` | 两个请求只有一个成功，剩余名额与结果一致 |
| R6 活动同步 | `test_sync_and_replay`、`test_sync_out_of_order`、`test_sync_rolls_back` | 验签、重复投递、乱序更新、失败回滚 |
