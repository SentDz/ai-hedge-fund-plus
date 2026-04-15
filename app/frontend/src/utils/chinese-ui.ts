const labelMap: Record<string, string> = {
  "Start Nodes": "开始节点",
  "Analysts": "分析师",
  "Swarms": "策略模板",
  "End Nodes": "结束节点",
  "Portfolio Input": "组合输入",
  "Stock Input": "股票输入",
  "Portfolio Manager": "组合经理",
  "Data Wizards": "数据分析组合",
  "Market Mavericks": "市场大师组合",
  "Value Investors": "价值投资组合",
};

export function zhLabel(label: string): string {
  return labelMap[label] ?? label;
}
