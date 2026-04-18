import { afterEach, describe, expect, it, vi } from 'vitest';

import { marketDataApi } from './market-data-api';

describe('marketDataApi', () => {
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('times out K-line requests instead of waiting forever', async () => {
    vi.useFakeTimers();

    const fetchMock = vi.fn((_input: RequestInfo | URL, init?: RequestInit) => {
      return new Promise<Response>((_resolve, reject) => {
        init?.signal?.addEventListener('abort', () => {
          const error = new Error('Aborted');
          error.name = 'AbortError';
          reject(error);
        });
      });
    });

    vi.stubGlobal('fetch', fetchMock);

    const request = expect(
      marketDataApi.getKline('300750.SZ', '2026-04-01', '2026-04-18', '1d'),
    ).rejects.toThrow('请求超时');

    await vi.advanceTimersByTimeAsync(15000);

    await request;
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it('requests realtime quotes from the quotes alias endpoint', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        quotes: {
          '300750.SZ': {
            symbol: '300750.SZ',
            price: 444.2,
          },
        },
      }),
    });

    vi.stubGlobal('fetch', fetchMock);

    await marketDataApi.getRealtimeQuotes(['300750.SZ']);

    expect(fetchMock).toHaveBeenCalledWith(
      'http://localhost:8000/market/quotes?symbols=300750.SZ',
      expect.objectContaining({ signal: expect.any(AbortSignal) }),
    );
  });
});
