# C · 通用组件使用说明（T31）

| 项 | 内容 |
| --- | --- |
| 交付方 | C（前端基础） |
| 接收方 | **D**（业务页面主用方）、E（E2E 选择器约定） |
| 对应任务 | T31 通用组件（前驱 T29 脚手架） |
| 交付版本 | v1.0 · 2026-11-29 |
| 演示地址 | `http://127.0.0.1:5173/dev/components`（源码 `web/src/views/DevComponentsView.vue`） |

---

## 0. 使用方式（不用写 import）

`web/vite.config.ts` 已配 `unplugin-vue-components`，**组件按目录自动注册**，D 的页面里直接写标签即可：

```vue
<PageHeader title="读者管理" subtitle="共 50 位读者">
  <template #actions><el-button type="primary" @click="openCreate">新增读者</el-button></template>
</PageHeader>

<ProTable :columns="columns" :fetch="fetcher" :query-schema="querySchema" row-key="id">
  <template #card_status="{ row }"><StatusTag domain="card_status" :value="row.card_status" /></template>
  <template #actions="{ row }">
    <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
  </template>
</ProTable>
```

只有**类型**需要显式 import：

```ts
import type { ProTableFetcher, QueryField, FormField, ProTableColumn } from '@/components/types'
```

---

## 1. StatusTag —— 状态唯一出口

```vue
<StatusTag domain="card_status" :value="row.card_status" />
<StatusTag domain="loan_status" :value="row.status" :overdue="row.is_overdue" />  <!-- 逾期优先显示红 -->
```

| Props | 类型 | 说明 |
| --- | --- | --- |
| `domain` | `'card_status' \| 'item_status' \| 'loan_status' \| 'reservation_status' \| 'fine_status'` | 必填，决定映射表 |
| `value` | `string` | 后端枚举原值（大小写不敏感） |
| `overdue` | `boolean` | 传后端 `is_overdue`，为 true 时强制红色“逾期” |
| `size` | `'small' \| 'default' \| 'large'` | 默认 `small` |

映射表在 `web/src/constants/status.ts`（**唯一事实来源**，与 D 的 §1.4 一致）：

| 域 | 取值 → 文案（颜色） |
| --- | --- |
| `card_status` | ACTIVE 正常(绿) / LOST 挂失(橙) / FROZEN 冻结(橙) / CANCELLED 已注销(灰) |
| `item_status` | AVAILABLE 可借(绿) / BORROWED 在借(蓝) / RESERVED 预约保留(蓝) / UNAVAILABLE 停用(灰) |
| `loan_status` | ACTIVE 在借(蓝) / RETURNED 已归还(灰)；逾期由 `overdue` 派生 |
| `reservation_status` | WAITING 排队中(蓝) / READY 已到书(橙) / CANCELLED 已取消(灰) / FULFILLED 已借出(绿) |
| `fine_status` | UNPAID 未缴(红) / PAID 已缴(绿) |

**约定**：页面里禁止 `row.status === 'ACTIVE' ? '正常' : ...` 这类中文判断；未知取值会原样显示为灰色，便于发现契约漂移。

---

## 2. ProTable —— 分页表格

| Props | 类型 | 默认 | 说明 |
| --- | --- | --- | --- |
| `columns` | `ProTableColumn[]` | — | 列定义（prop/label/width/minWidth/align/fixed/sortable/formatter） |
| `fetch` | `(params: {page,size,...filters}) => Promise<{items,total}>` | — | 数据源，**B 的 `Page<T>` 可直接返回** |
| `querySchema` | `QueryField[]` | 无 | 传入则自动渲染查询表单（查询/重置内置） |
| `rowKey` | `string` | `'id'` | 行唯一键 |
| `defaultSize` | `number` | `20` | 每页条数（与后端默认一致） |
| `immediate` | `boolean` | `true` | 挂载即加载；父级要手动控制时传 false |
| `selectable` | `boolean` | `false` | 多选列 |
| `emptyText` | `string` | `'暂无数据'` | 空态文案 |

**插槽**：列插槽名 = 列的 `prop`（如 `#card_status="{ row, value, index }"`）；操作列固定 `#actions="{ row }"`；工具栏 `#toolbar`。

**实例方法**（`ref` 调用）：`reload()` 回到第 1 页重查、`refresh()` 保留页码重查、`clearSelection()`。

示例（真实接口）：

```ts
import { http } from '@/api/client'
import type { ProTableFetcher, QueryField } from '@/components/types'

const fetcher: ProTableFetcher = (params) => http.get('/readers', { params })
const querySchema: QueryField[] = [
  { prop: 'keyword', label: '关键词', type: 'input', placeholder: '学号 / 姓名' },
  { prop: 'category', label: '读者类型', type: 'select', options: [...] },
]
```

**分页契约**：请求 `page`（从 1 开始）、`size`（默认 20）；响应 `{items, total, page, size}`。空结果 `total=0`，表格显示空态而不是报错。

---

## 3. QueryForm —— 查询表单

ProTable 内部已用；独立使用：

```vue
<QueryForm :fields="fields" :query="query" :loading="loading" @search="onSearch" @reset="onReset" />
```

字段类型：`input` / `select` / `date` / `daterange` / `number`。回车即查询；「重置」清空条件并触发 `reset`。

---

## 4. FormDrawer —— 新增/编辑抽屉

```vue
<FormDrawer
  v-model="drawerOpen"
  :title="drawerTitle"
  :fields="formFields"
  :model="drawerModel"
  :rules="formRules"
  :submitting="submitting"
  @submit="submitForm"
/>
```

| Props | 说明 |
| --- | --- |
| `modelValue` | `v-model` 控制开合 |
| `fields` | `{ prop, label, type, options?, placeholder?, rows?, disabled?, props? }[]`，type 支持 input/textarea/number/select/switch/date/datetime |
| `model` | 初始值（编辑时传整行，新增传默认值） |
| `rules` | Element Plus `FormRules`，提交前自动校验，失败不提交 |
| `submitting` | 提交中置 loading，**防重复提交** |

`@submit` 回传**当前表单副本**（不是引用），校验通过才会触发。成功/失败后由页面决定是否关闭。

---

## 5. ConfirmButton —— 二次确认

```vue
<ConfirmButton
  :title="`确认注销借阅证 ${row.card_no}？`"
  text="注销"
  type="warning"
  :on-confirm="() => cancelCard(row)"
  success-message="已注销"
/>
```

- `title` **必须包含对象标识**（证号/条码/姓名），避免误操作。
- `onConfirm` 返回 Promise 时按钮自动 loading 并禁用，天然防连点。
- 失败提示由 `http` 拦截器统一弹出，这里只负责态恢复。
- `success-message=""` 可关闭成功提示（当页面自己提示时）。

---

## 6. PageHeader / EmptyState

```vue
<PageHeader title="借还工作台" subtitle="输入证号或条码开始">
  <template #actions>...</template>
  <template #extra>...状态标签...</template>
</PageHeader>

<EmptyState description="暂无预约记录"><el-button>去检索</el-button></EmptyState>
```

---

## 6.1 ChartCard —— 图表容器（T32 支援，已交付）

```vue
<script setup lang="ts">
import { buildTrendOption } from '@/utils/charts'
import { fetchTrend } from '@/api/modules/stats'

const option = computed(() => buildTrendOption(points.value))
</script>

<ChartCard
  :option="option"
  :height="320"
  :loading="loading"
  :empty="!loading && points.length === 0"
  empty-text="近段时间没有借还记录"
/>
```

| Props | 类型 | 说明 |
| --- | --- | --- |
| `option` | `EChartsCoreOption` | 必填，由 `build*Option` 生成 |
| `height` | `number \| string` | 默认 300（px） |
| `loading` | `boolean` | 覆盖层「加载中」 |
| `empty` | `boolean` | 空态（内部用 `EmptyState`，与表格口径一致） |
| `emptyText` | `string` | 空态文案 |

**现成的三个构造器**（`web/src/utils/charts.ts`，已按需注册 Line/Pie/Bar，页面**不要** import echarts）：

| 构造器 | 入参 | 用于 |
| --- | --- | --- |
| `buildTrendOption` | `TrendPoint[]` | 借还趋势双折线（仪表盘上部） |
| `buildCategoryPieOption` | `CategoryStat[]` | 分类借阅占比环形饼图 |
| `buildTopBooksOption` | `TopBook[]` | 热门图书 TOP10 横向条形（自动把榜首排最上） |

数据接口在 `web/src/api/modules/stats.ts`（`fetchOverview/fetchTrend/fetchTopBooks/fetchCategories/fetchOverdue`），**READER 访问返回 403**，仪表盘路由要声明 `meta.roles: ['librarian', 'admin']`。

现成示例：`/dev/charts`（[DevChartsView.vue](../../library-management-ai/web/src/views/DevChartsView.vue)），D 的仪表盘可整段复用，只改卡片布局。

## 7. 格式化工具（禁止各页面各写一套）

```ts
import { formatMoney, formatYuan, formatDate, formatDateTime, formatText } from '@/utils/format'
```

| 函数 | 输入 | 输出 |
| --- | --- | --- |
| `formatMoney` | `12.5` | `12.50` |
| `formatYuan` | `12.5` | `¥12.50` |
| `formatDate` | `2024-09-01T10:00:00` | `2024-09-01` |
| `formatDateTime` | 同上 | `2024-09-01 10:00` |
| `formatText` | `null` | `—` |

金额后端对外即为「元」，这里只做两位小数展示，**不做单位换算**。

---

## 8. 三条硬约定

1. **状态**：只经 `StatusTag`，映射只改 `constants/status.ts`。
2. **金额/日期**：只经 `utils/format.ts`。
3. **分页**：只经 `ProTable`，请求 `page`/`size`，响应 `{items,total,page,size}`；不要自造 `pageNum`/`page_size`。

## 8.1 登录态与布局（T30 已交付）

```ts
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
auth.role        // 'reader' | 'librarian' | 'admin'
auth.isLoggedIn  // token 是否存在
auth.isReader    // 常用判断
auth.user        // { id, role, name, account, staffNo, readerId, readerNo, readerCategory, cardNo, cardStatus }
```

新增页面（D 的 T33–T38）：

```ts
// router/index.ts，BasicLayout 的 children 里
{ path: 'readers', name: 'readers', component: () => import('@/views/ReadersView.vue'),
  meta: { title: '读者管理', roles: ['librarian', 'admin'] } }
```

```ts
// config/menu.ts，把对应项的 pending: true 删掉，菜单灰标即消失
{ path: '/readers', title: '读者管理', roles: ['librarian', 'admin'] }
```

守卫已处理：未登录 → `/login?redirect=原地址`；首屏用 `GET /auth/me` 校正身份；`meta.roles` 不含当前角色 → `/403`；token 过期由 401 回调清会话并跳登录。

## 9. 尚未交付（别等错）

| 项 | 归属 | 状态 |
| --- | --- | --- |
| `ChartCard`（图表容器） | C | **T32 支援 已完成**（提交 `7a9aba2`，演示 `/dev/charts`） |
| 登录页/主布局/角色菜单 | C | **T30 已完成**（真实接口 `/auth/login`、`/auth/me`，角色菜单与守卫可用） |
| 构建托管（SPA fallback） | C | T39，等 D 的 T38 |

## 10. 反馈

组件缺能力或有 bug，直接找 C（提 issue，写清：页面、期望 props、复现步骤），**不要自己改组件库**——避免 D 与 C 各改一份。接口契约变化请先通知 C，否则组件层要返工。
