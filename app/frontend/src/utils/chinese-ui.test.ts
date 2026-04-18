import { describe, expect, it } from 'vitest';

import { zhLabel } from './chinese-ui';

describe('zhLabel', () => {
  it('localizes key sidebar headings', () => {
    expect(zhLabel('Components')).toBe('组件库');
    expect(zhLabel('Start Nodes')).toBe('开始节点');
  });

  it('localizes analyst names for display', () => {
    expect(zhLabel('Warren Buffett')).toBe('沃伦·巴菲特');
    expect(zhLabel('Technical Analyst')).toBe('技术分析师');
  });

  it('localizes output panel role names', () => {
    expect(zhLabel('Portfolio Manager')).toBe('组合经理');
    expect(zhLabel('Risk Management')).toBe('风险管理');
    expect(zhLabel('Output')).toBe('输出');
  });

  it('falls back to the original label when no translation exists', () => {
    expect(zhLabel('Untranslated Label')).toBe('Untranslated Label');
  });
});
