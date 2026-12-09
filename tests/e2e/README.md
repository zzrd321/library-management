# E2E 主流程（Edge CDP 版）

本目录是 T41「E2E 主流程」的执行产物。

## 为什么是 CDP 而不是 Playwright

| 项 | 说明 |
| --- | --- |
| 文档要求 | 团队任务文档 T41 写的是「Playwright 脚本」 |
| 本机限制 | 沙箱内 npm / github / CDN 全被断，`playwright` 装不上、Chromium 也下不到；`.venv` 与 `web/node_modules` 都没有该包 |
| 替代方案 | 前端组在 T33–T38 已用「Edge 无头 + Chrome DevTools Protocol」验证交互，E2E 沿用同一驱动，**零安装** |
| 差异范围 | 仅驱动层（CDP 而非 Playwright API）。用例步骤与断言一一对应 `docs/qa/02-测试用例表.md` 的 TC-102/104/105/106 |

**这一点要在报告第 9 章如实写明**，不要声称用了 Playwright。

## 运行前置

1. 后端（单端口形态，含前端产物）：
   ```bash
   .venv\Scripts\python.exe -m uvicorn src.serve:app --host 127.0.0.1 --port 8010
   ```
   > 注意用 `src.serve:app` 而不是 `src.main:app`；后者不含 SPA 托管（见 `docs/team/C-构建与托管说明.md`）。
2. 无头浏览器（独立 profile，避免占用日常 Edge）：
   ```powershell
   & 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe' --headless=new `
     --remote-debugging-port=9333 --user-data-dir=work\tmp\e2e\edge-profile `
     --no-first-run --disable-gpu about:blank
   ```
   > 换机时只需保证「任意 Chromium 内核浏览器 + CDP 端口 9333」：
   > Windows 用 `msedge.exe`，Linux/macOS 换成 `chromium`/`google-chrome` 即可；
   > 脚本本身不写死浏览器路径，只连 `E2E_CDP`（默认 `http://127.0.0.1:9333`）。
3. 运行：
   ```powershell
   $env:E2E_BASE='http://127.0.0.1:8010'; $env:E2E_OUT='work\tmp\e2e'
   node tests/e2e/e2e_flow.mjs
   ```
   退出码 `0` = 全部断言通过；`1` = 有失败（详情见 stdout 的 `failed` 数组与 `summary.json`）；`2` = 脚本异常。

## 断言清单（16 条）

| # | 断言 | 对应用例 |
| --- | --- | --- |
| 1–3 | 馆员 API 登录、管理员 API 登录、准备数据（有效证 / 无逾期 / 未满额 / 可借副本） | 前置 |
| 4 | UI 登录成功（跳离 `/login` 且 `lib.token` 落 localStorage） | TC-019 |
| 5 | 刷新后仍在登录态且不 404 | TC-105 |
| 6–8 | 输入证号出读者卡、输入条码出副本卡、借出按钮可用 | TC-102 |
| 9 | 借出成功（成功提示或借阅行数增加） | TC-102 |
| 10 | 还书成功（`已归还，副本已回到可借`） | TC-102 |
| 11–14 | `/dashboard`、`/fines`、`/reservations`、`/readers` 渲染正常 | 页面可达 |
| 15 | 读者 token 访问 `/policies` 被拦截 | TC-106 |
| 16 | 全流程结束后库中在借数恢复原状（不污染演示数据） | 数据卫生 |

## 已知限制

1. `TC-104`（三角色菜单隔离）只验证了「读者越权被拦截」，菜单项逐一比对未做（需按角色遍历侧边栏文本，计划补）。
2. `TC-107`（工作台连续 10 次）未做：单轮已覆盖借还，10 轮属压力型重复，留待 D8 演示前补跑。
3. 断言依赖 Element Plus 的类名（`.el-message`、`.el-message-box`、`.el-popconfirm`），升级组件库版本后需复核。
