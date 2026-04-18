import { describe, expect, it } from 'vitest';

import type { KlineCandle } from '@/services/types';
import { toCandlestickData, toVolumeData } from './kline-chart-utils';

describe('kline-chart-utils', () => {
  it('keeps day candles on a date-only axis', () => {
    const candles: KlineCandle[] = [
      {
        time: '2026-04-18',
        open: 1680,
        high: 1688,
        low: 1678,
        close: 1686,
        volume: 325000,
      },
    ];

    expect(toCandlestickData(candles)[0]?.time).toBe('2026-04-18');
    expect(toVolumeData(candles)[0]?.time).toBe('2026-04-18');
  });

  it('keeps minute candles on a timestamp axis instead of collapsing to the same day', () => {
    const candles: KlineCandle[] = [
      {
        time: '2026-04-18 09:35:00',
        open: 1680,
        high: 1688,
        low: 1678,
        close: 1686,
        volume: 325000,
      },
      {
        time: '2026-04-18 09:40:00',
        open: 1686,
        high: 1689,
        low: 1682,
        close: 1684,
        volume: 280000,
      },
    ];

    const chartData = toCandlestickData(candles);

    expect(typeof chartData[0]?.time).toBe('number');
    expect(chartData[1]?.time).toBeGreaterThan(chartData[0]?.time as number);
  });
});
