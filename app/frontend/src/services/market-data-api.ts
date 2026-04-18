import type {
  CompanyNewsResponse,
  KlineResponse,
  MarketSearchResponse,
  RealtimeQuotesResponse,
} from '@/services/types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

async function fetchJson<T>(url: string, timeoutMs?: number): Promise<T> {
  const controller = new AbortController();
  const timeoutId =
    timeoutMs !== undefined
      ? globalThis.setTimeout(() => controller.abort(), timeoutMs)
      : null;

  try {
    const response = await fetch(url, { signal: controller.signal });
    if (!response.ok) {
      throw new Error(await parseErrorDetail(response));
    }

    return response.json();
  } catch (error) {
    if ((error as Error).name === 'AbortError') {
      throw new Error('请求超时');
    }
    throw error;
  } finally {
    if (timeoutId !== null) {
      globalThis.clearTimeout(timeoutId);
    }
  }
}

async function parseErrorDetail(response: Response): Promise<string> {
  try {
    const payload = await response.json();
    if (payload && typeof payload.detail === 'string' && payload.detail.trim()) {
      return payload.detail;
    }
  } catch {
    // Ignore JSON parsing failures and fall back to HTTP status.
  }
  return `请求失败（${response.status}）`;
}

export const marketDataApi = {
  searchStocks(query: string): Promise<MarketSearchResponse> {
    const params = new URLSearchParams({ query });
    return fetchJson<MarketSearchResponse>(
      `${API_BASE_URL}/market/stock-search?${params.toString()}`,
      4000,
    );
  },

  getKline(
    symbol: string,
    startDate: string,
    endDate: string,
    interval = '1d',
  ): Promise<KlineResponse> {
    const params = new URLSearchParams({
      symbol,
      start_date: startDate,
      end_date: endDate,
      interval,
    });
    return fetchJson<KlineResponse>(
      `${API_BASE_URL}/market/kline?${params.toString()}`,
      15000,
    );
  },

  getRealtimeQuotes(symbols: string[]): Promise<RealtimeQuotesResponse> {
    const params = new URLSearchParams({ symbols: symbols.join(',') });
    return fetchJson<RealtimeQuotesResponse>(
      `${API_BASE_URL}/market/quotes?${params.toString()}`,
      30000,
    );
  },

  getCompanyNews(
    symbol: string,
    startDate: string,
    endDate: string,
    limit = 6,
  ): Promise<CompanyNewsResponse> {
    const params = new URLSearchParams({
      symbol,
      start_date: startDate,
      end_date: endDate,
      limit: String(limit),
    });
    return fetchJson<CompanyNewsResponse>(
      `${API_BASE_URL}/market/company-news?${params.toString()}`,
      10000,
    );
  },
};
