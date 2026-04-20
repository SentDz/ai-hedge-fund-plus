import { describe, expect, it } from 'vitest';

import {
  getActionLabel,
  getAnalystSignals,
  getDecisionEntries,
  getDecisionTickers,
  getDisplayName,
  getSignalLabel,
  getStatusLabel,
  getTickerDecision,
  localizeReasoningText,
  localizeRuntimeMessage,
} from './output-tab-utils';

describe('output-tab-utils localization', () => {
  it('localizes analyst display names derived from agent ids', () => {
    expect(getDisplayName('warren_buffett_agent_ab12cd')).toBe('沃伦·巴菲特');
    expect(getDisplayName('technical_analyst_agent')).toBe('技术分析师');
  });

  it('localizes portfolio, risk, and output display names', () => {
    expect(getDisplayName('portfolio_manager_ab12cd')).toBe('组合经理');
    expect(getDisplayName('risk_management_agent_ab12cd')).toBe('风险管理');
    expect(getDisplayName('output')).toBe('输出');
  });

  it('localizes decision action labels', () => {
    expect(getActionLabel('BUY')).toBe('买入');
    expect(getActionLabel('SHORT')).toBe('做空');
    expect(getActionLabel('UNKNOWN')).toBe('未知');
  });

  it('localizes signal and status labels', () => {
    expect(getSignalLabel('BULLISH')).toBe('看多');
    expect(getSignalLabel('NEUTRAL')).toBe('中性');
    expect(getStatusLabel('IN_PROGRESS')).toBe('进行中');
    expect(getStatusLabel('ERROR')).toBe('错误');
  });

  it('localizes runtime progress messages shown in the output panel', () => {
    expect(localizeRuntimeMessage('Processing analyst signals')).toBe('正在处理分析师信号');
    expect(localizeRuntimeMessage('Fetching price data and calculating volatility')).toBe(
      '正在获取价格数据并计算波动率',
    );
    expect(localizeRuntimeMessage('Total portfolio value: 12345.67')).toBe(
      '组合总价值：12345.67',
    );
    expect(localizeRuntimeMessage('Price: 18.20, Ann. Vol: 24.5%')).toBe(
      '价格：18.20，年化波动率：24.5%',
    );
    expect(localizeRuntimeMessage('Adj. limit: 12.0%, Available: $5000')).toBe(
      '调整后限额：12.0%，可用金额：5000 美元',
    );
    expect(localizeRuntimeMessage('Done')).toBe('已完成');
  });

  it('localizes known short English reasoning fallbacks', () => {
    expect(localizeReasoningText('Neutral signal with low confidence; no position change.')).toBe(
      '中性信号且置信度较低，暂不调整仓位。',
    );
    expect(localizeReasoningText('No valid trade available')).toBe('当前没有有效的交易机会');
    expect(localizeReasoningText('Default decision: hold')).toBe('默认决策：持有');
  });
  it('gracefully handles missing or invalid output payloads', () => {
    const invalidOutput = {
      decisions: null,
      analyst_signals: null,
    };

    expect(getDecisionEntries(invalidOutput)).toEqual([]);
    expect(getDecisionTickers(invalidOutput)).toEqual([]);
    expect(getTickerDecision(invalidOutput, 'AAPL')).toBeNull();
    expect(getAnalystSignals(invalidOutput)).toEqual({});
  });
});
