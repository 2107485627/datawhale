# Datawhale 助教招募

Vue 3 + Pinia 负责页面，FastAPI 负责登录、报名、审核、助教权限与活动同步。Docker 和本地开发可以任选一种方式启动，各自使用独立的 SQLite 数据库。

## 验收演示

[演示视频（MP4，2 分 44 秒）](docs/demo/Datawhale-demo.mp4) · [完整截图（ZIP，31 张）](docs/demo/Datawhale-screenshots.zip)

演示使用独立 Docker 数据卷，从空库启动。视频由浏览器实测的关键画面剪辑而成，配有中文字幕。深色画面整理了启动日志和接口返回结果。截图包按以下五个章节分组。

| 时间 | 场景 | 观察重点 |
| --- | --- | --- |
| 00:00 | 从零启动 | 构建镜像、新建数据卷、两个服务通过健康检查 |
| 00:09 | 报名与改报 | Alice 跨岗重复申请被拒，撤回后改报，再申请另一场活动 |
| 00:57 | 审核与名额 | Alice 占用最后一个名额，Bob 仍待审核，超额审批返回 409 |
| 01:39 | 推送与幂等 | 创建活动 5，重复推送，更新截止时间并保留原报名编号，缺签返回 401 |
| 02:12 | 按活动收权 | Erin 在同一会话访问工作台，依次得到 200、403、403，已通过记录保留 |

## Docker 一键启动

安装 Docker Desktop 并使用 Linux 容器。Windows 用户直接双击项目根目录里的 [start.cmd](start.cmd)。脚本会在需要时尝试启动 Docker Desktop，等待前后端就绪后显示登录地址。首次构建需要联网下载镜像和依赖，无需单独安装 Python、Node.js 或手动执行 seed。

也可以先启动 Docker，在含 [compose.yaml](compose.yaml) 的项目根目录执行同一条启动命令。

```powershell
docker compose up -d --build --wait
```

打开 [登录页](http://127.0.0.1:8080/login)，用 `alice / alice123` 体验学习者报名，或用 `admin / admin123` 审核。后端的 [接口文档](http://127.0.0.1:8000/docs) 使用 8000 端口。端口仅绑定本机，演示账号和默认密钥仅供本地使用。

首次启动会向 Docker 数据卷自动写入 4 场活动、6 个岗位、6 个账号和 Erin 的通过记录。下次启动保留报名记录和原有的活动截止时间。Docker 不会导入或覆盖本地的 `backend/datawhale.sqlite3`。

```powershell
# 查看状态和最近的启动日志
docker compose ps
docker compose logs --tail 30

# 在容器内推送示例活动
docker compose exec backend python -m scripts.push scripts/activity.json

# 停止并移除容器，保留数据库
docker compose down
```

需要保留数据时请勿给 `down` 添加 `-v`，它会删除数据卷。再次双击脚本即可重新启动。

如果 8000 或 8080 已被占用，在 PowerShell 中指定其他端口即可。此时用 [18080 登录页](http://127.0.0.1:18080/login) 和 [18000 接口文档](http://127.0.0.1:18000/docs)。

```powershell
$env:API_PORT = "18000"
$env:WEB_PORT = "18080"
docker compose up -d --build --wait
```

## 本地启动

在 Windows PowerShell 中打开两个终端，都从项目根目录开始。已验证 Python 3.12.4 和 Node.js 24.14.0。本地开发默认使用 `backend/datawhale.sqlite3`。

**终端一启动 FastAPI**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

服务首次启动时根据 [schema.sql](backend/app/schema.sql) 建表，用户表包含必填的昵称字段 `nickname`。打开 [接口文档](http://127.0.0.1:8000/docs) 可查看接口参数。

**终端二初始化数据并启动 Vue**

```powershell
cd backend
.\.venv\Scripts\python.exe -m scripts.seed
cd ../frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173
```

访问 [登录页面](http://127.0.0.1:5173/login)。后续启动只需要运行两个服务。初始化会通过签名接口写入 4 场活动和 6 个岗位，并创建 6 个本地账号与 Erin 的已通过记录。重复运行会保留原数据与截止时间。

## 试用账号

| 登录账号 | 昵称 | 密码 | 可验证的操作 |
| --- | --- | --- | --- |
| alice | Alice | alice123 | 报名、撤回、改报、查看审核结果 |
| bob | Bob | bob123 | 与 Alice 竞争同一个岗位 |
| carol | Carol | carol123 | 被拒绝后改报 |
| dave | Dave | dave123 | 其他活动与权限检查 |
| erin | Erin | erin123 | 在“我的报名”直接进入 llm-universe 助教平台 |
| admin | 管理员 | admin123 | 筛选、查看表单、审核、统计及导出名单 |

以上账号仅用于本机演示。[初始化脚本](backend/scripts/seed.py) 创建缺少的账号，数据库保存 Argon2id 哈希。请使用虚构表单内容。不同账号可以退出后切换，也可以用普通窗口与隐私窗口分别登录。同一浏览器的普通标签页共享 Cookie。

## 自动化测试

安装后端依赖后，在项目根目录执行以下命令。测试通过 FastAPI 的 TestClient 调用接口，自动创建临时 SQLite 数据库，无需提前启动服务或运行 seed。

```powershell
.\backend\.venv\Scripts\python.exe -m pytest -q
```

[测试用例](backend/tests/test_api.py) 覆盖昵称初始化、登录与会话、重复报名和改报（R1）、名额限制（R2）、报名截止（R3）、助教权限收回（R4）、撤回与审核冲突（R5）、同步验签和去重（R6）。其中 `test_last_seat` 用两个管理员会话同时审核两份报名，验证只有一份通过，另一份仍待审核，剩余名额为 0。

## 演示步骤

1. Alice 在活动 1 提交专业助教报名，撤回再改报运营助教。她还能报活动 2 的运营岗位。撤回历史可查。
2. Bob 也报活动 1 的运营岗位。管理员在“待审核”中打开 Alice 的记录并通过。Bob 仍待审核，名额显示为 0。Alice 再次打开“我的报名”后，活动 1 出现助教平台按钮。
3. 在 `backend` 目录运行下面的推送命令两次，第一次创建活动 5，第二次返回 `duplicate: true`。修改 [示例事件](backend/scripts/activity.json) 中的截止时间时，将 `eventId` 改为 `demo-5-update`，将 `activity.version` 从 1 改成 2，保留活动和岗位编号，再运行一次。脚本每次都会重新签名。
4. Erin 可以访问 [活动 2 工作台](http://127.0.0.1:5173/activities/2/workbench)，访问 [活动 1 工作台](http://127.0.0.1:5173/activities/1/workbench) 会被拒绝。活动结束后，再次访问工作台时权限会自动失效。

```powershell
.\.venv\Scripts\python.exe -m scripts.push scripts/activity.json
```

## 每日报名趋势

管理员登录后，在“活动统计”点击任意活动卡片，查看该活动近 7 天（含今天）的每日提交次数和合计。日期按北京时间划分，无人报名的日期显示 0。下方报名列表可以单独筛选和翻页。

例如，Alice 今天报名后撤回并改报，Bob 今天报名一次。图表中今天有 3 次提交，卡片显示 2 份有效报名。审核通过或拒绝后，之前的提交次数保持不变。

管理员可通过 `GET /api/admin/stats?activityId=1` 查看活动 1 的 `dailyTrend`。省略 `activityId` 可获取所有活动的统计。[自动化测试](backend/tests/test_api.py) 覆盖跨年、北京时间零点、补零、改报、审核及按活动筛选。

以下截图使用临时数据库中的示例报名记录，实际趋势取决于本机的报名历史。

[桌面端趋势图](docs/screenshots/daily-trend.png) · [手机端趋势图](docs/screenshots/daily-trend-mobile.png)

## 导出报名名单

使用管理员账号登录，在“报名列表”选择活动和状态，点击“导出名单”。浏览器会下载 `signups.csv`，可用 Excel 打开。默认筛选“待审核”，需要完整名单时选择“全部活动”和“全部状态”。导出包含所有匹配记录，不受分页影响。没有匹配记录时，文件只包含中文表头。

文件包含姓名、微信号、身份、学校、活动名称、报名岗位、报名状态和报名时间（北京时间）。请妥善保管含有联系方式的文件。

[桌面端导出](docs/screenshots/export.png) · [手机端导出](docs/screenshots/export-mobile.png)

## 验证活动列表缓存

登录学习者账号后，打开浏览器开发者工具的“网络”面板，保持“禁用缓存”未勾选。从“招募活动”切换到“我的报名”，再返回“招募活动”。列表内容未变时，`GET /api/activities` 会携带 `If-None-Match`，后端返回 304，页面继续显示缓存中的活动。

在另一个窗口用管理员账号通过一条报名，再次进入“招募活动”。剩余名额发生变化，后端会返回 200、最新列表和新的 `ETag`。在项目根目录运行 `.\backend\.venv\Scripts\python.exe -m pytest -q -k "etag or cacheable"` 可以单独验证缓存规则。

## 验证站内通知

用普通窗口登录 Alice，用隐私窗口登录管理员。Alice 提交报名后，页头铃铛会立即显示未读数。管理员通过或拒绝报名后，Alice 的页面每 30 秒自动查询通知，也可以点击铃铛立即查看。收到新通知时，已打开的“我的报名”会同步刷新审核状态。点击“全部已读”后刷新页面，通知记录仍在，未读角标消失。

已有数据库在后端重启时自动创建通知表。只有新提交的报名和新的审核结果会产生通知。

## 验证活动版本

完成上面的更新后，访问 [活动 5 详情](http://127.0.0.1:8000/api/activities/5) 可以看到 `version` 为 2。把示例文件的 `eventId` 换成尚未使用的 `demo-5-late`，把 `activity.version` 设为 1，再次推送。接口会返回 HTTP 409，活动数据保持不变。

```json
{"code":"VERSION_CONFLICT","message":"请使用比当前版本更高的活动版本号","latestVersion":2}
```

同一事件重试时，保持 `eventId` 不变。每次发布新的活动内容时，换用新事件编号，并将该活动的版本号加 1。题目原始格式允许省略版本号，此时服务端按接收顺序编号，无法识别迟到的旧数据。

## 实际页面

以下截图来自在独立数据库副本上完成的浏览器测试。

[招募活动](docs/screenshots/api-activities.png) · [管理员列表](docs/screenshots/api-admin-mobile.png) · [报名审核](docs/screenshots/api-review.png) · [审核通过后的助教入口](docs/screenshots/api-approved-mobile.png) · [助教平台](docs/screenshots/api-workbench.png)

[桌面端通知](docs/screenshots/notifications.png) · [手机端通知](docs/screenshots/notifications-mobile.png)

## 构建与配置

在 `frontend` 目录运行 `npm run build` 可检查类型并生成 `dist/` 目录。

- `DATABASE_PATH` 指定数据库路径。需要全新演示时，在两个终端启动前将它设为同一新文件的绝对路径，随后重新初始化。
- `SYNC_SECRET` 是同步服务和推送脚本共用的环境变量。未配置时使用任务约定的本地开发密钥。部署到其他环境前需要替换密钥、演示账号并配置 HTTPS。
- [后端设计](DESIGN.md) 说明业务规则、接口与并发处理。[前端说明](frontend/README.md) 列出页面、路由和状态管理。[AI 使用说明](AI_USAGE.md) 记录协作与验证过程。
