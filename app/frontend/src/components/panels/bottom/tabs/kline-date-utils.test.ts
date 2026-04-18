import { describe, expect, it } from 'vitest';

import { formatLocalDate, getDateWindow } from './kline-date-utils';

describe('formatLocalDate', () => {
  it('keeps the local calendar date instead of slicing a UTC ISO string', () => {
    const date = new Date(2026, 3, 17, 0, 30, 0);

    expect(formatLocalDate(date)).toBe('2026-04-17');
  });
});

describe('getDateWindow', () => {
  it('uses the local day for the end date', () => {
    const now = new Date(2026, 3, 17, 0, 30, 0);

    expect(getDateWindow('1M', now)).toMatchObject({
      endDate: '2026-04-17',
    });
  });
});
