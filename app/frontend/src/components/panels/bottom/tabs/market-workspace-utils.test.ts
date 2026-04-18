import { describe, expect, it, vi } from 'vitest';

import type {
  CompanyNewsResponse,
  KlineResponse,
} from '@/services/types';
import { loadMarketWorkspaceData } from './market-workspace-utils';

describe('loadMarketWorkspaceData', () => {
  it('loads the market workspace with K line and company news only', async () => {
    const getKline = vi.fn<() => Promise<KlineResponse>>().mockResolvedValue({
      symbol: '600519.SH',
      interval: '5m',
      adjust: null,
      source: 'cn_akshare',
      candles: [
        {
          time: '2026-04-18 09:35:00',
          open: 1680,
          high: 1688,
          low: 1678,
          close: 1686,
          volume: 325000,
        },
      ],
    });
    const getCompanyNews = vi.fn<() => Promise<CompanyNewsResponse>>().mockResolvedValue({
      symbol: '600519.SH',
      start_date: '2026-04-01',
      end_date: '2026-04-18',
      limit: 6,
      items: [
        {
          ticker: '600519.SH',
          title: 'K line sidebar keeps only real company news',
          author: 'Reporter',
          source: 'Example News',
          date: '2026-04-18 09:30:00',
          url: 'https://example.com/news/1',
          sentiment: 'positive',
        },
      ],
    });

    const result = await loadMarketWorkspaceData({
      symbol: '600519',
      startDate: '2026-04-01',
      endDate: '2026-04-18',
      interval: '5m',
      getKline,
      getCompanyNews,
    });

    expect(getKline).toHaveBeenCalledWith('600519.SH', '2026-04-01', '2026-04-18', '5m');
    expect(getCompanyNews).toHaveBeenCalledWith('600519.SH', '2026-04-01', '2026-04-18', 6);
    expect(result.symbol).toBe('600519.SH');
    expect(result.interval).toBe('5m');
    expect(result.companyNews.items[0]?.title).toBe('K line sidebar keeps only real company news');
    expect('quote' in result).toBe(false);
  });

  it('rejects invalid CN tickers before requesting market workspace data', async () => {
    const getKline = vi.fn<() => Promise<KlineResponse>>();
    const getCompanyNews = vi.fn<() => Promise<CompanyNewsResponse>>();

    await expect(
      loadMarketWorkspaceData({
        symbol: '30075',
        startDate: '2026-04-01',
        endDate: '2026-04-18',
        getKline,
        getCompanyNews,
      }),
    ).rejects.toThrow();

    expect(getKline).not.toHaveBeenCalled();
    expect(getCompanyNews).not.toHaveBeenCalled();
  });

  it('keeps the K line view available when company news fails', async () => {
    const getKline = vi.fn<() => Promise<KlineResponse>>().mockResolvedValue({
      symbol: '600519.SH',
      interval: '1d',
      adjust: 'qfq',
      source: 'cn_akshare',
      candles: [
        {
          time: '2026-04-18',
          open: 1680,
          high: 1688,
          low: 1678,
          close: 1686,
          volume: 325000,
        },
      ],
    });
    const getCompanyNews = vi.fn<() => Promise<CompanyNewsResponse>>().mockRejectedValue(
      new Error('company news unavailable'),
    );

    const result = await loadMarketWorkspaceData({
      symbol: '600519',
      startDate: '2026-04-01',
      endDate: '2026-04-18',
      getKline,
      getCompanyNews,
    });

    expect(result.candles).toHaveLength(1);
    expect(result.companyNews.error).toContain('company news unavailable');
    expect(result.companyNews.items).toEqual([]);
  });
});
