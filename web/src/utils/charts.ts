import type { EChartsCoreOption } from 'echarts/core'
import { use } from 'echarts/core'
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

import type { CategoryStat, TopBook, TrendPoint } from '@/api/modules/stats'
import { ITEM_TYPE_LABEL } from '@/constants/dict'

/**
 * 图表能力按需注册（只注册用到的三种图 + 网格/提示/图例），避免把整个 ECharts 打进包里。
 * 新增图表类型时在这里补 use([...])，不要在页面里各自注册。
 */
use([LineChart, PieChart, BarChart, GridComponent, LegendComponent, TooltipComponent, CanvasRenderer])

const AXIS_TEXT = '#909399'
const SPLIT_LINE = '#ebeef5'
const PRIMARY = '#409eff'
const SUCCESS = '#67c23a'

/** 借还趋势：近 N 天每日借出/归还双折线。 */
export function buildTrendOption(points: TrendPoint[]): EChartsCoreOption {
  const dates = points.map((p) => p.date.slice(5))
  return {
    grid: { left: 8, right: 16, top: 36, bottom: 8, containLabel: true },
    tooltip: { trigger: 'axis' },
    legend: { data: ['借出', '归还'], right: 0, top: 0, itemWidth: 12, itemHeight: 8 },
    xAxis: {
      type: 'category',
      data: dates,
      boundaryGap: false,
      axisLine: { lineStyle: { color: SPLIT_LINE } },
      axisLabel: { color: AXIS_TEXT },
      axisTick: { show: false },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      axisLabel: { color: AXIS_TEXT },
      splitLine: { lineStyle: { color: SPLIT_LINE } },
    },
    series: [
      {
        name: '借出',
        type: 'line',
        smooth: true,
        symbolSize: 4,
        data: points.map((p) => p.borrowed),
        itemStyle: { color: PRIMARY },
        areaStyle: { color: 'rgba(64, 158, 255, 0.12)' },
      },
      {
        name: '归还',
        type: 'line',
        smooth: true,
        symbolSize: 4,
        data: points.map((p) => p.returned),
        itemStyle: { color: SUCCESS },
        areaStyle: { color: 'rgba(103, 194, 58, 0.12)' },
      },
    ],
  }
}

/** 分类借阅占比：环形饼图（按 item_type）。 */
export function buildCategoryPieOption(stats: CategoryStat[]): EChartsCoreOption {
  return {
    tooltip: { trigger: 'item', formatter: '{b}<br/>{c} 次（{d}%）' },
    legend: { bottom: 0, itemWidth: 12, itemHeight: 8 },
    series: [
      {
        name: '借阅分类',
        type: 'pie',
        radius: ['45%', '68%'],
        center: ['50%', '46%'],
        avoidLabelOverlap: true,
        itemStyle: { borderColor: '#fff', borderWidth: 2 },
        label: { formatter: '{b} {d}%' },
        data: stats.map((item) => ({
          name: ITEM_TYPE_LABEL[item.item_type] ?? item.item_type,
          value: item.borrow_count,
        })),
      },
    ],
  }
}

/** 热门图书 TOP N：横向条形（数值大的在上）。 */
export function buildTopBooksOption(books: TopBook[]): EChartsCoreOption {
  // ECharts 类目轴自下而上，先反转，保证借阅次数最多的排在最上面
  const ordered = [...books].reverse()
  return {
    grid: { left: 8, right: 48, top: 8, bottom: 8, containLabel: true },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    xAxis: {
      type: 'value',
      minInterval: 1,
      axisLabel: { color: AXIS_TEXT },
      splitLine: { lineStyle: { color: SPLIT_LINE } },
    },
    yAxis: {
      type: 'category',
      data: ordered.map((book) => book.title),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: {
        color: '#606266',
        width: 120,
        overflow: 'truncate',
      },
    },
    series: [
      {
        name: '借阅次数',
        type: 'bar',
        barMaxWidth: 18,
        data: ordered.map((book) => book.borrow_count),
        itemStyle: { color: PRIMARY, borderRadius: [0, 4, 4, 0] },
        label: { show: true, position: 'right', color: AXIS_TEXT },
      },
    ],
  }
}
