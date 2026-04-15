import { describe, expect, it, vi } from 'vitest';

import type {
  KlineResponse,
  RealtimeQuotesResponse,
} from '@/services/types';
import { loadKlineChartData } from './kline-tab-utils';

describe('loadKlineChartData', () => {
  it('returns candles even when realtime quotes never resolve', async () => {
    const getKline = vi.fn<() => Promise<KlineResponse>>().mockResolvedValue({
      symbol: '600519.SH',
      interval: '1d',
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
    });
  });

  it('falls back to the latest historical window when the requested range is empty', async () => {
    const getKline = vi
      .fn<() => Promise<KlineResponse>>()
      .mockResolvedValueOnce({
        symbol: '600519.SH',
        interval: '1d',
        candles: [],
      })
      .mockResolvedValueOnce({
        symbol: '600519.SH',
        interval: '1d',
        candles: [
          {
            time: '2025-04-15',
            open: 1496.68,
            high: 1509.21,
            low: 1489.93,
            close: 1502.46,
            volume: 2148928,
          },
        ],
      });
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
    ).resolves.toMatchObject({
      candles: [
        {
          time: '2025-04-15',
          close: 1502.46,
        },
      ],
      rangeLabel: '2024-10-01 至 2025-04-15',
      usedFallbackRange: true,
    });

    expect(getKline).toHaveBeenNthCalledWith(1, '600519', '2025-10-01', '2026-04-15', '1d');
    expect(getKline).toHaveBeenNthCalledWith(2, '600519', '2024-10-01', '2025-04-15', '1d');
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
    ).rejects.toThrow('A股代码需为6位数字');

    expect(getKline).not.toHaveBeenCalled();
    expect(getRealtimeQuotes).not.toHaveBeenCalled();
  });
});
