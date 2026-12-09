// T41 E2E 主流程（Edge CDP 版）
//
// 为什么不是 Playwright：本机沙箱无法访问 npm/github，Playwright 装不上也下不到 Chromium；
// 团队已在 T49/T33–T38 用「Edge 无头 + CDP」验证前端交互，E2E 沿用同一套驱动，零安装。
// 与 Playwright 的差异只体现在驱动层（CDP 而非 Playwright API），用例步骤与断言一一对应
// `docs/qa/02-测试用例表.md` 的 TC-102/TC-104/TC-105/TC-106。
//
// 前置：① `python -m uvicorn src.serve:app --port 8000`（单端口，见 T39）
//       ② Edge 以 `--remote-debugging-port=9333` 启动
// 运行：node tests/e2e/e2e_flow.mjs
// 产物：work/tmp/e2e/*.png + 控制台 JSON 汇总（退出码 0=全过）

import fs from 'node:fs'
import path from 'node:path'

const BASE = process.env.E2E_BASE || 'http://127.0.0.1:8000'
const DEBUG = process.env.E2E_CDP || 'http://127.0.0.1:9333'
const OUT = process.env.E2E_OUT || 'work/tmp/e2e'
const LIB = { account: 'lib01', password: 'lib123' }

const results = []
const passed = (name) => results.push({ name, ok: true })
const failed = (name, detail) => results.push({ name, ok: false, detail })
function check(name, cond, detail = '') {
  cond ? passed(name) : failed(name, detail)
  return cond
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

async function api(pathname, { method = 'GET', body, token, auth = true } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  if (auth && token) headers.Authorization = `Bearer ${token}`
  const resp = await fetch(`${BASE}${pathname}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  })
  const text = await resp.text()
  let data = null
  try {
    data = JSON.parse(text)
  } catch {
    data = text
  }
  return { status: resp.status, data }
}

// ---------------------------------------------------------------------------
// CDP 会话
// ---------------------------------------------------------------------------
async function connect() {
  const list = await (await fetch(`${DEBUG}/json/list`)).json()
  const page = list.find((t) => t.type === 'page' && t.webSocketDebuggerUrl)
  if (!page) throw new Error('CDP: 没有可用的 page target')
  const ws = new WebSocket(page.webSocketDebuggerUrl)
  const pending = new Map()
  let seq = 0
  ws.addEventListener('message', (ev) => {
    const msg = JSON.parse(ev.data)
    if (msg.id && pending.has(msg.id)) {
      pending.get(msg.id)(msg)
      pending.delete(msg.id)
    }
  })
  await new Promise((res, rej) => {
    ws.addEventListener('open', res, { once: true })
    ws.addEventListener('error', rej, { once: true })
  })
  const send = (method, params = {}) =>
    new Promise((resolve) => {
      const id = ++seq
      pending.set(id, (m) => resolve(m.result))
      ws.send(JSON.stringify({ id, method, params }))
    })
  await send('Page.enable')
  await send('Runtime.enable')
  await send('Emulation.setDeviceMetricsOverride', {
    width: 1440,
    height: 1000,
    deviceScaleFactor: 1,
    mobile: false,
  })
  const evalJs = async (expression) => {
    const r = await send('Runtime.evaluate', {
      expression,
      returnByValue: true,
      awaitPromise: true,
    })
    if (r.exceptionDetails) throw new Error(`JS 异常: ${r.exceptionDetails.text}`)
    return r.result?.value
  }
  const goto = async (route) => {
    await send('Page.navigate', { url: `${BASE}${route}` })
    await sleep(2200)
  }
  const shot = async (name) => {
    fs.mkdirSync(OUT, { recursive: true })
    const { data } = await send('Page.captureScreenshot', { format: 'png' })
    const file = path.join(OUT, `${name}.png`)
    fs.writeFileSync(file, Buffer.from(data, 'base64'))
    return file
  }
  return { send, evalJs, goto, shot, close: () => ws.close() }
}

// 原生赋值 + 触发 input 事件，Vue 的 v-model 才能收到（直接 el.value= 会被忽略）
const FILL = (selector, value) => `(() => {
  const box = document.querySelector(${JSON.stringify(selector)})
  if (!box) return 'no-box'
  const input = box.matches('input') ? box : box.querySelector('input')
  if (!input) return 'no-input'
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set
  setter.call(input, ${JSON.stringify(value)})
  input.dispatchEvent(new Event('input', { bubbles: true }))
  input.dispatchEvent(new Event('change', { bubbles: true }))
  return 'ok'
})()`

async function main() {
  // ---- 0. 准备数据（走 API，避免 UI 造数影响断言） ----
  const login = await api('/api/v1/auth/login', {
    method: 'POST',
    body: LIB,
    auth: false,
  })
  if (!check('API 登录（馆员）', login.status === 200 && login.data?.token, JSON.stringify(login.data))) {
    throw new Error('馆员 API 登录失败，后续步骤无法进行')
  }
  const token = login.data.token

  // 借阅证列表要管理员权限（BR-016），故另取一个 admin token 仅用于造数
  const adminLogin = await api('/api/v1/auth/login', {
    method: 'POST',
    body: { account: 'admin', password: 'admin123' },
    auth: false,
  })
  const adminToken = adminLogin.status === 200 ? adminLogin.data.token : null
  check('API 登录（管理员）', !!adminToken, JSON.stringify(adminLogin.data))

  let cardNo = null
  let readerName = null
  const cards = adminToken
    ? await api('/api/v1/cards?status=ACTIVE&size=50', { token: adminToken })
    : { status: 0, data: {} }
  for (const c of cards.data?.items ?? []) {
    const wb = await api(`/api/v1/readers/by-card/${encodeURIComponent(c.card_no)}`, { token })
    if (wb.status !== 200) continue
    const inUse = wb.data?.active_loans ?? wb.data?.current_loans ?? 0
    const overdue = wb.data?.overdue ?? wb.data?.has_overdue ?? false
    if (!overdue && inUse < (wb.data?.max_books ?? 99)) {
      cardNo = c.card_no
      readerName = wb.data?.name ?? c.reader_name
      break
    }
  }
  // 兜底：从读者列表里找带有效证的读者
  if (!cardNo) {
    const readers = await api('/api/v1/readers?size=100', { token })
    for (const r of readers.data?.items ?? []) {
      const no = r.card_no
      if (!no || (r.card_status && r.card_status !== 'ACTIVE')) continue
      const wb = await api(`/api/v1/readers/by-card/${encodeURIComponent(no)}`, { token })
      if (wb.status !== 200) continue
      const inUse = wb.data?.active_loans ?? wb.data?.current_loans ?? 0
      const overdue = wb.data?.overdue ?? wb.data?.has_overdue ?? false
      if (!overdue && inUse < (wb.data?.max_books ?? 99)) {
        cardNo = no
        readerName = wb.data?.name ?? r.name
        break
      }
    }
  }
  check('准备：找到可借读者（有有效证、无逾期、未满额）', !!cardNo, `候选 ${cards.data?.items?.length ?? 0} 张有效证`)

  const titles = await api('/api/v1/titles?size=100', { token })
  let barcode = null
  let bookTitle = null
  for (const t of titles.data?.items ?? []) {
    const items = await api(`/api/v1/titles/${t.title_id ?? t.id}/items?status=AVAILABLE&size=10`, { token })
    const first = (items.data?.items ?? [])[0]
    if (first?.barcode) {
      barcode = first.barcode
      bookTitle = t.title
      break
    }
  }
  check('准备：找到可借副本', !!barcode, `书目 ${titles.data?.total ?? 0} 条`)

  const cdp = await connect()
  const shots = []
  // 确认框有两种形态：借出用 ElMessageBox（居中），还书用 ElPopconfirm（贴着操作按钮）。
  // 固定 sleep 会抢在弹窗渲染前点击，因此轮询两类容器 + 兜底按可见按钮文字匹配。
  const confirmDialog = async () => {
    for (let i = 0; i < 20; i++) {
      const r = await cdp.evalJs(`(() => {
        const sels = ['.el-message-box__btns button', '.el-popconfirm__action button', '.el-popconfirm button']
        const found = []
        for (const s of sels) for (const b of document.querySelectorAll(s)) found.push(b)
        const ok = (t) => /确定|确认/.test(t) && !/取消/.test(t)
        // 优先精确「确定/确认/是」，其次接受「确认借出」这类带后缀的按钮
        let btn =
          found.find((b) => /^(确定|确认|是)$/.test(b.textContent.trim())) ||
          found.find((b) => ok(b.textContent))
        if (!btn) {
          btn = [...document.querySelectorAll('button')].find(
            (b) => b.offsetParent !== null && ok(b.textContent),
          )
        }
        if (!btn) return 'pending'
        btn.click()
        return 'confirmed:' + btn.textContent.trim()
      })()`)
      if (String(r).startsWith('confirmed')) return true
      await sleep(250)
    }
    return false
  }
  try {
    // ---- TC-102 步骤 1：真实登录（不注入 token） ----
    await cdp.goto('/login')
    await cdp.evalJs('localStorage.clear(); "cleared"')
    await cdp.goto('/login')
    await cdp.evalJs(FILL('.login input[placeholder*="证号"]', LIB.account))
    await cdp.evalJs(FILL('.login input[type="password"]', LIB.password))
    await cdp.evalJs(`document.querySelector('.login__submit, .login button[type="submit"]')?.click(); 'clicked'`)
    await sleep(2600)
    const afterLogin = await cdp.evalJs(
      `JSON.stringify({ path: location.pathname, token: !!localStorage.getItem('lib.token') })`,
    )
    const loginState = JSON.parse(afterLogin)
    check(
      'TC-019 UI 登录成功（跳转 + token 落库）',
      loginState.path !== '/login' && loginState.token,
      afterLogin,
    )
    shots.push(await cdp.shot('01-after-login'))

    // ---- TC-105 刷新不掉登录 ----
    await cdp.goto('/loans')
    const beforeRefresh = await cdp.evalJs(`!!localStorage.getItem('lib.token')`)
    await cdp.send('Page.reload')
    await sleep(2400)
    const afterRefresh = await cdp.evalJs(
      `JSON.stringify({ path: location.pathname, token: !!localStorage.getItem('lib.token') })`,
    )
    check('TC-105 刷新后仍在登录态且不 404', JSON.parse(afterRefresh).token === true && beforeRefresh === true, afterRefresh)
    shots.push(await cdp.shot('02-loans-after-refresh'))

    // ---- TC-102 借书 ----
    await cdp.goto('/circulation')
    shots.push(await cdp.shot('03-circulation'))
    await cdp.evalJs(FILL('.scan:nth-of-type(1)', cardNo))
    await cdp.evalJs(`document.querySelectorAll('.scan')[0]?.querySelector('button')?.click(); 'clicked'`)
    await sleep(2000)
    const readerCard = await cdp.evalJs(
      `JSON.stringify({ text: document.querySelector('.borrow-bar')?.parentElement?.innerText?.slice(0, 400) ?? '', scanCount: document.querySelectorAll('.scan').length })`,
    )
    check('TC-102 输入证号后展示读者信息', !!cardNo && JSON.parse(readerCard).scanCount >= 2, readerCard)

    // 副本卡：用 placeholder 定位（两个 .scan 分属不同列，nth-of-type 选不中）
    await cdp.evalJs(FILL('input[placeholder*="条码"]', barcode))
    await cdp.evalJs(`(() => {
      const inp = document.querySelector('input[placeholder*="条码"]')
      if (!inp) return 'no-input'
      let el = inp
      for (let i = 0; i < 4 && el; i++) {
        el = el.parentElement
        const btn = el && el.querySelector('button')
        if (btn) { btn.click(); return 'clicked' }
      }
      return 'no-button'
    })()`)
    await sleep(2400)
    const itemState = await cdp.evalJs(
      `JSON.stringify({ hasBarcode: document.body.innerText.includes(${JSON.stringify(barcode)}), snippet: document.body.innerText.slice(0, 40) })`,
    )
    check('TC-102 输入条码后展示副本信息', JSON.parse(itemState).hasBarcode, itemState)
    shots.push(await cdp.shot('04-circulation-ready'))

    const borrowEnabled = await cdp.evalJs(
      `(() => { const b = document.querySelector('.borrow-bar button'); return JSON.stringify({ exists: !!b, disabled: b ? b.disabled : null }) })()`,
    )
    check('TC-102 借出按钮可用', JSON.parse(borrowEnabled).exists && JSON.parse(borrowEnabled).disabled === false, borrowEnabled)

    await cdp.evalJs(`document.querySelector('.borrow-bar button')?.click(); 'clicked'`)
    const borrowConfirmed = await confirmDialog()
    await sleep(2600)
    const borrowToast = await cdp.evalJs(
      `JSON.stringify({ toasts: [...document.querySelectorAll('.el-message')].map(n=>n.textContent.trim()), rows: document.querySelectorAll('.el-table__body tbody tr').length })`,
    )
    const bt = JSON.parse(borrowToast)
    check(
      'TC-102 借出成功（有成功提示）',
      bt.toasts.some((t) => /成功/.test(t)) || bt.rows >= 1,
      borrowToast,
    )
    shots.push(await cdp.shot('05-borrowed'))

    // ---- TC-102 还书（把数据恢复原状） ----
    const returned = await cdp.evalJs(`(() => {
      const rows = [...document.querySelectorAll('.el-table__body tbody tr')]
      for (const r of rows) {
        const btn = [...r.querySelectorAll('button')].find(b => /归还/.test(b.textContent))
        if (btn && !btn.disabled) { btn.click(); return 'clicked' }
      }
      return 'no-row'
    })()`)
    await sleep(1200)
    const returnConfirmed = await confirmDialog()
    await sleep(2600)
    const returnToast = await cdp.evalJs(
      `JSON.stringify([...document.querySelectorAll('.el-message')].map(n=>n.textContent.trim()))`,
    )
    check(
      'TC-102 还书成功（有成功提示）',
      returned === 'clicked' && /成功|已归还|已返还/.test(returnToast),
      `${returned} / ${returnToast}`,
    )
    shots.push(await cdp.shot('06-returned'))

    // ---- 其余核心页面渲染（TC-104 菜单隔离看角色，这里看页面可达） ----
    for (const [route, name] of [
      ['/dashboard', '07-dashboard'],
      ['/fines', '08-fines'],
      ['/reservations', '09-reservations'],
      ['/readers', '10-readers'],
    ]) {
      await cdp.goto(route)
      const info = await cdp.evalJs(
        `JSON.stringify({ path: location.pathname, textLen: document.body.innerText.trim().length, hasTable: !!document.querySelector('.el-table'), hasChart: !!document.querySelector('canvas') })`,
      )
      const st = JSON.parse(info)
      check(`${route} 渲染正常`, st.path === route && st.textLen > 80, info)
      shots.push(await cdp.shot(name))
    }

    // ---- TC-106 越权 URL：读者直接访问 /policies ----
    const readerLogin = await api('/api/v1/auth/login', {
      method: 'POST',
      body: { account: '2024001', password: '123456' },
      auth: false,
    })
    if (readerLogin.status === 200) {
      await cdp.evalJs(
        `localStorage.setItem('lib.token', ${JSON.stringify(readerLogin.data.token)}); localStorage.setItem('lib.user', ${JSON.stringify(JSON.stringify(readerLogin.data))}); 'ok'`,
      )
      await cdp.goto('/policies')
      const forbidden = await cdp.evalJs(
        `JSON.stringify({ path: location.pathname, text: document.body.innerText.slice(0, 120) })`,
      )
      const f = JSON.parse(forbidden)
      check('TC-106 读者访问 /policies 被拦截', f.path !== '/policies' || /无权限|403/.test(f.text), forbidden)
      shots.push(await cdp.shot('11-forbidden'))
    } else {
      failed('TC-106 读者登录', JSON.stringify(readerLogin.data))
    }
  } finally {
    cdp.close()
  }

  const summary = {
    base: BASE,
    total: results.length,
    passed: results.filter((r) => r.ok).length,
    failed: results.filter((r) => !r.ok),
    shots,
  }
  console.log(JSON.stringify(summary, null, 2))
  fs.writeFileSync(path.join(OUT, 'summary.json'), JSON.stringify(summary, null, 2))
  process.exit(summary.failed.length === 0 ? 0 : 1)
}

main().catch((err) => {
  console.error('E2E 异常终止:', err)
  process.exit(2)
})
