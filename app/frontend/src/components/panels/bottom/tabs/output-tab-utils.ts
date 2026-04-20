import { CheckCircle, Clock, MoreHorizontal, XCircle } from 'lucide-react';

import { extractBaseAgentKey } from '@/data/node-mappings';
import { zhLabel } from '@/utils/chinese-ui';

const runtimeMessageMap: Record<string, string> = {
  'Aggregating signals': '正在汇总信号',
  'Analyzing activism potential': '正在分析激进投资潜力',
  'Analyzing antifragility': '正在分析反脆弱性',
  'Analyzing balance sheet': '正在分析资产负债表',
  'Analyzing balance sheet and capital structure': '正在分析资产负债表和资本结构',
  'Analyzing book value growth': '正在分析账面价值增长',
  'Analyzing business predictability': '正在分析业务可预测性',
  'Analyzing business quality': '正在分析企业质量',
  'Analyzing cash flow': '正在分析现金流',
  'Analyzing cash yield and valuation': '正在分析现金收益率与估值',
  'Analyzing competitive moat': '正在分析竞争护城河',
  'Analyzing consistency': '正在分析稳定性',
  'Analyzing contrarian sentiment': '正在分析逆向情绪',
  'Analyzing convexity': '正在分析凸性',
  'Analyzing disruptive potential': '正在分析颠覆式创新潜力',
  'Analyzing downside protection': '正在分析下行保护',
  'Analyzing earnings stability': '正在分析盈利稳定性',
  'Analyzing financial health': '正在分析财务健康状况',
  'Analyzing financial strength': '正在分析财务实力',
  'Analyzing fragility': '正在分析脆弱性',
  'Analyzing fundamentals': '正在分析基本面',
  'Analyzing Graham valuation': '正在分析格雷厄姆估值',
  'Analyzing growth': '正在分析增长',
  'Analyzing growth & momentum': '正在分析增长与动量',
  'Analyzing growth & quality': '正在分析增长与质量',
  'Analyzing growth and reinvestment': '正在分析增长与再投资',
  'Analyzing innovation-driven growth': '正在分析创新驱动增长',
  'Analyzing insider activity': '正在分析内幕活动',
  'Analyzing management actions': '正在分析管理层行为',
  'Analyzing management efficiency & leverage': '正在分析管理效率与杠杆',
  'Analyzing management quality': '正在分析管理层质量',
  'Analyzing margins & stability': '正在分析利润率与稳定性',
  'Analyzing moat strength': '正在分析护城河强度',
  'Analyzing price data': '正在分析价格数据',
  'Analyzing pricing power': '正在分析定价能力',
  'Analyzing profitability': '正在分析盈利能力',
  'Analyzing risk profile': '正在分析风险画像',
  'Analyzing risk-reward': '正在分析风险收益比',
  'Analyzing sentiment': '正在分析市场情绪',
  'Analyzing skin in the game': '正在分析利益绑定程度',
  'Analyzing tail risk': '正在分析尾部风险',
  'Analyzing trading patterns': '正在分析交易模式',
  'Analyzing valuation (Fisher style)': '正在分析费雪风格估值',
  'Analyzing valuation (focus on PEG)': '正在分析估值（侧重 PEG）',
  'Analyzing valuation ratios': '正在分析估值比率',
  'Analyzing value': '正在分析价值',
  'Analyzing volatility': '正在分析波动率',
  'Analyzing volatility regime': '正在分析波动率区间',
  'Assessing potential to double': '正在评估翻倍潜力',
  'Assessing relative valuation': '正在评估相对估值',
  'Calculating final signal': '正在计算最终信号',
  'Calculating intrinsic value': '正在计算内在价值',
  'Calculating intrinsic value & margin of safety': '正在计算内在价值与安全边际',
  'Calculating intrinsic value (DCF)': '正在计算内在价值（DCF）',
  'Calculating mean reversion': '正在计算均值回归信号',
  'Calculating momentum': '正在计算动量',
  'Calculating Munger-style valuation': '正在计算芒格式估值',
  'Calculating trend signals': '正在计算趋势信号',
  'Calculating valuation & high-growth scenario': '正在计算估值与高增长情景',
  'Calculating volatility- and correlation-adjusted limits': '正在计算波动率与相关性调整后的限额',
  'Calculating WACC and enhanced DCF': '正在计算 WACC 和增强 DCF',
  'Combining signals': '正在汇总信号',
  Done: '已完成',
  'Failed: All valuation methods zero': '失败：所有估值方法结果均为 0',
  'Failed: Insufficient financial line items': '失败：财务项目不足',
  'Failed: Market cap unavailable': '失败：市值不可用',
  'Failed: No financial metrics found': '失败：未找到财务指标',
  'Failed: No price data found': '失败：未找到价格数据',
  'Failed: No valid price data': '失败：没有有效的价格数据',
  'Failed: Not enough financial metrics': '失败：财务指标不足',
  'Fetching company news': '正在获取公司新闻',
  'Fetching financial data': '正在获取财务数据',
  'Fetching financial line items': '正在获取财务报表项目',
  'Fetching financial metrics': '正在获取财务指标',
  'Fetching insider trades': '正在获取内幕交易数据',
  'Fetching line items': '正在获取财务项目',
  'Fetching market cap': '正在获取市值',
  'Fetching price data': '正在获取价格数据',
  'Fetching price data and calculating volatility': '正在获取价格数据并计算波动率',
  'Fetching recent price data for momentum': '正在获取近期价格数据以分析动量',
  'Gathering comprehensive line items': '正在整理完整财务项目',
  'Gathering financial line items': '正在整理财务报表项目',
  'Generating Ben Graham analysis': '正在生成本杰明·格雷厄姆分析',
  'Generating Bill Ackman analysis': '正在生成比尔·阿克曼分析',
  'Generating Cathie Wood analysis': '正在生成凯茜·伍德分析',
  'Generating Charlie Munger analysis': '正在生成查理·芒格分析',
  'Generating Damodaran analysis': '正在生成达摩达兰分析',
  'Generating Jhunjhunwala analysis': '正在生成琼琼瓦拉分析',
  'Generating LLM output': '正在生成 LLM 输出',
  'Generating Nassim Taleb analysis': '正在生成纳西姆·塔勒布分析',
  'Generating Pabrai analysis': '正在生成帕布莱分析',
  'Generating Peter Lynch analysis': '正在生成彼得·林奇分析',
  'Generating Phil Fisher-style analysis': '正在生成菲利普·费雪风格分析',
  'Generating Stanley Druckenmiller analysis': '正在生成斯坦利·德鲁肯米勒分析',
  'Generating trading decisions': '正在生成交易决策',
  'Generating Warren Buffett analysis': '正在生成沃伦·巴菲特分析',
  'Getting market cap': '正在获取市值',
  'Performing Druckenmiller-style valuation': '正在进行德鲁肯米勒风格估值',
  'Processing analyst signals': '正在处理分析师信号',
  'Scanning for black swan signals': '正在扫描黑天鹅信号',
  'Statistical analysis': '正在进行统计分析',
  'Warning: Insufficient price data': '警告：价格数据不足',
  'Warning: No price data found': '警告：未找到价格数据',
};

const reasoningTextMap: Record<string, string> = {
  'Neutral signal with low confidence; no position change.': '中性信号且置信度较低，暂不调整仓位。',
  'No valid trade available': '当前没有有效的交易机会',
  'Default decision: hold': '默认决策：持有',
  'Parsing error; defaulting to neutral': '解析失败；默认返回中性结论',
};

const runtimeMessagePatterns: Array<{
  pattern: RegExp;
  translate: (...matches: string[]) => string;
}> = [
  {
    pattern: /^Analyzing sentiment for (\d+) articles$/,
    translate: (count) => `正在分析 ${count} 篇文章的情绪`,
  },
  {
    pattern: /^Analyzing sentiment for article (\d+) of (\d+)$/,
    translate: (index, total) => `正在分析第 ${index}/${total} 篇文章的情绪`,
  },
  {
    pattern: /^Price: ([^,]+), Ann\. Vol: (.+)$/,
    translate: (price, volatility) => `价格：${price}，年化波动率：${volatility}`,
  },
  {
    pattern: /^Total portfolio value: (.+)$/,
    translate: (value) => `组合总价值：${value}`,
  },
  {
    pattern: /^Adj\. limit: (.+), Available: \$(.+)$/,
    translate: (limit, available) => `调整后限额：${limit}，可用金额：${available} 美元`,
  },
  {
    pattern: /^Processing (.+) \((\d+)\/(\d+)\)$/,
    translate: (date, current, total) => `正在处理 ${date}（${current}/${total}）`,
  },
  {
    pattern: /^Completed (.+) - Portfolio: \$(.+)$/,
    translate: (date, portfolioValue) => `已完成 ${date}，组合价值：${portfolioValue} 美元`,
  },
];

export function isJsonString(str: string): boolean {
  try {
    const parsed = JSON.parse(str);
    return typeof parsed === 'object' && parsed !== null;
  } catch {
    return false;
  }
}

function isRecord(value: unknown): value is Record<string, any> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

export function getDecisionEntries(outputData: any): [string, any][] {
  return isRecord(outputData?.decisions) ? Object.entries(outputData.decisions) : [];
}

export function getDecisionTickers(outputData: any): string[] {
  return getDecisionEntries(outputData).map(([ticker]) => ticker);
}

export function getTickerDecision(outputData: any, ticker: string): Record<string, any> | null {
  if (!isRecord(outputData?.decisions)) {
    return null;
  }

  const decision = outputData.decisions[ticker];
  return isRecord(decision) ? decision : null;
}

export function getAnalystSignals(outputData: any): Record<string, any> {
  return isRecord(outputData?.analyst_signals) ? outputData.analyst_signals : {};
}

export function getDisplayName(agentName: string): string {
  const name = extractBaseAgentKey(agentName.replace('_agent', ''));
  const englishName = name.replace(/_/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
  return zhLabel(englishName);
}

export function getStatusLabel(status: string): string {
  switch (status.toUpperCase()) {
    case 'IN_PROGRESS':
      return '进行中';
    case 'COMPLETE':
      return '已完成';
    case 'ERROR':
      return '错误';
    case 'IDLE':
      return '空闲';
    default:
      return status;
  }
}

export function localizeRuntimeMessage(message?: string | null): string {
  if (!message) {
    return '';
  }

  const exactMatch = runtimeMessageMap[message];
  if (exactMatch) {
    return exactMatch;
  }

  for (const { pattern, translate } of runtimeMessagePatterns) {
    const matches = message.match(pattern);
    if (matches) {
      return translate(...matches.slice(1));
    }
  }

  return message;
}

export function localizeReasoningText(content?: string | null): string {
  if (!content) {
    return '';
  }

  return reasoningTextMap[content] ?? content;
}

export function getStatusIcon(status: string) {
  switch (status.toLowerCase()) {
    case 'complete':
      return { icon: CheckCircle, color: 'text-green-500' };
    case 'error':
      return { icon: XCircle, color: 'text-red-500' };
    case 'in_progress':
      return { icon: MoreHorizontal, color: 'text-yellow-500' };
    default:
      return { icon: Clock, color: 'text-muted-foreground' };
  }
}

export function getSignalColor(signal: string): string {
  switch (signal.toUpperCase()) {
    case 'BULLISH':
      return 'text-green-500';
    case 'BEARISH':
      return 'text-red-500';
    case 'NEUTRAL':
      return 'text-primary';
    default:
      return 'text-muted-foreground';
  }
}

export function getSignalLabel(signal: string): string {
  switch (signal.toUpperCase()) {
    case 'BULLISH':
      return '看多';
    case 'BEARISH':
      return '看空';
    case 'NEUTRAL':
      return '中性';
    default:
      return '未知';
  }
}

export function getActionColor(action: string): string {
  switch (action.toUpperCase()) {
    case 'BUY':
    case 'COVER':
      return 'text-green-500';
    case 'SELL':
    case 'SHORT':
      return 'text-red-500';
    case 'HOLD':
      return 'text-primary';
    default:
      return 'text-muted-foreground';
  }
}

export function getActionLabel(action: string): string {
  switch (action.toUpperCase()) {
    case 'BUY':
      return '买入';
    case 'SELL':
      return '卖出';
    case 'HOLD':
      return '持有';
    case 'SHORT':
      return '做空';
    case 'COVER':
      return '回补';
    default:
      return '未知';
  }
}

export function sortAgents(agents: [string, any][]): [string, any][] {
  return agents.sort(([agentA, dataA], [agentB, dataB]) => {
    const getPriority = (agentName: string) => {
      if (agentName.includes('risk_management')) return 3;
      if (agentName.includes('portfolio_management')) return 4;
      return 1;
    };

    const priorityA = getPriority(agentA);
    const priorityB = getPriority(agentB);

    if (priorityA !== priorityB) {
      return priorityA - priorityB;
    }

    const timestampA = dataA.timestamp ? new Date(dataA.timestamp).getTime() : 0;
    const timestampB = dataB.timestamp ? new Date(dataB.timestamp).getTime() : 0;

    if (timestampA !== timestampB) {
      return timestampA - timestampB;
    }

    return agentA.localeCompare(agentB);
  });
}
