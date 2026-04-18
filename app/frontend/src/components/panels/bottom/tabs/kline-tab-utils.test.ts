import { describe, expect, it, vi } from 'vitest';

import type { KlineResponse, RealtimeQuotesResponse } from '@/services/types';
import { loadKlineChartData } from './kline-tab-utils';

describe('loadKlineChartData', () => {
  it('returns candles even when realtime quotes never resolve', async () => {
    const getKline = vi.fn<() => Promise<KlineResponse>>().mockResolvedValue({
      symbol: '600519.SH',
      interval: '1d',
      adjust: 'qfq',
      source: 'cn_tushare',
      candles: [
        {
          time: '2026-04-15',
          open: 1440,
          high: 1450,
          low: 1435,
          close: 1446.9,
          volume: 2423261,
        },
      ],
    });
    const getRealtimeQuotes = vi.fn<() => Promise<RealtimeQuotesResponse>>(
      () => new Promise(() => undefined),
    );

    await expect(
      loadKlineChartData({
        symbol: '600519',
        startDate: '2025-10-01',
        endDate: '2026-04-15',
        getKline,
        getRealtimeQuotes,
      }),
    ).resolves.toMatchObject({
      candles: [
        {
          time: '2026-04-15',
          close: 1446.9,
        },
      ],
      source: 'cn_tushare',
      interval: '1d',
    });
  });

  it('does not retry another date range when the approved source path fails', async () => {
    const getKline = vi
      .fn<() => Promise<KlineResponse>>()
      .mockRejectedValue(
        new Error("K-line source 'cn_akshare' is not approved for K-line rendering"),
      );
    const getRealtimeQuotes = vi.fn<() => Promise<RealtimeQuotesResponse>>().mockResolvedValue({
      quotes: {},
    });

    await expect(
      loadKlineChartData({
        symbol: '600519',
        startDate: '2025-10-01',
        endDate: '2026-04-15',
        getKline,
        getRealtimeQuotes,
      }),
    ).rejects.toThrow('not approved');

    expect(getKline).toHaveBeenCalledTimes(1);
  });

  it('rejects invalid CN tickers before requesting candles', async () => {
    const getKline = vi.fn<() => Promise<KlineResponse>>();
    const getRealtimeQuotes = vi.fn<() => Promise<RealtimeQuotesResponse>>();

    await expect(
      loadKlineChartData({
        symbol: '30075',
        startDate: '2025-10-01',
        endDate: '2026-04-15',
        getKline,
        getRealtimeQuotes,
      }),
    ).rejects.toThrow();

    expect(getKline).not.toHaveBeenCalled();
    expect(getRealtimeQuotes).not.toHaveBeenCalled();
  });
});
