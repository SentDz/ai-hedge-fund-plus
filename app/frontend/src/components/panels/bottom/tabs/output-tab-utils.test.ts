import { describe, expect, it } from 'vitest';

import {
  getActionLabel,
  getDisplayName,
  getSignalLabel,
  getStatusLabel,
} from './output-tab-utils';

describe('output-tab-utils localization', () => {
  it('localizes analyst display names derived from agent ids', () => {
    expect(getDisplayName('warren_buffett_agent_ab12cd')).toBe('沃伦·巴菲特');
    expect(getDisplayName('technical_analyst_agent')).toBe('技术分析师');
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
});
