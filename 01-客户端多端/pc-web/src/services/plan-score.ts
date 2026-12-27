/** 将规则引擎的五项原始得分转换为展示比例，不参与方案排名。 */
const dimensions = [
  ['fitness', '体能匹配', 25], ['time', '时间匹配', 25], ['season', '季节匹配', 15],
  ['risk', '风险可控', 20], ['support', '补给支援', 15],
] as const

export function scoreBars(scores?: Partial<Record<typeof dimensions[number][0], number>> | null) {
  return dimensions.map(([key, label, max]) => {
    const value = scores?.[key]
    // 缺失与真实零分含义不同。仅限制绘图宽度，保留服务端原始值供核对。
    const valid = typeof value === 'number' && Number.isFinite(value)
    return { key, label, text: valid ? value + '/' + max : '暂无数据',
      percent: valid ? Math.min(100, Math.max(0, value / max * 100)) : 0 }
  })
}
