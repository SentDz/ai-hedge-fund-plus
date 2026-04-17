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

  it('falls back to the original label when no translation exists', () => {
    expect(zhLabel('Untranslated Label')).toBe('Untranslated Label');
  });
});
