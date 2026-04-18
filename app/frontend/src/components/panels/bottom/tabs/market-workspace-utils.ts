import type {
  CompanyNewsItem,
  CompanyNewsResponse,
  KlineCandle,
  KlineResponse,
} from '@/services/types';

const CN_SYMBOL_PATTERN = /^(?:\d{6}(?:\.(?:SH|SZ|BJ|SS))?)$/i;

type GetKline = (
  symbol: string,
  startDate: string,
  endDate: string,
  interval?: string,
) => Promise<KlineResponse>;

type GetCompanyNews = (
  symbol: string,
  startDate: string,
  endDate: string,
  limit?: number,
) => Promise<CompanyNewsResponse>;

interface MarketPanelState<T> {
  items: T[];
  error: string | null;
}

export interface LoadMarketWorkspaceDataOptions {
  symbol: string;
  startDate: string;
  endDate: string;
  interval?: string;
  getKline: GetKline;
  getCompanyNews: GetCompanyNews;
}

export interface LoadMarketWorkspaceDataResult {
  symbol: string;
  interval: string;
  adjust?: string | null;
  source?: string | null;
  candles: KlineCandle[];
  rangeLabel: string;
  companyNews: MarketPanelState<CompanyNewsItem>;
}

export function validateCnSymbol(symbol: string) {
  const normalizedSymbol = symbol.trim().toUpperCase();
  if (CN_SYMBOL_PATTERN.test(normalizedSymbol)) {
    if (normalizedSymbol.includes('.')) {
      return normalizedSymbol;
    }

    return normalizedSymbol.startsWith('6') ? `${normalizedSymbol}.SH` : `${normalizedSymbol}.SZ`;
  }

  throw new Error('A 股代码需为 6 位数字，例如 300750 或 600519。');
}

function createRangeLabel(startDate: string, endDate: string) {
  return `${startDate} 至 ${endDate}`;
}

function resolvePanelState<T>(
  result: PromiseSettledResult<{ items: T[] }>,
  fallbackMessage: string,
): MarketPanelState<T> {
  if (result.status === 'fulfilled') {
    return {
      items: result.value.items,
      error: null,
    };
  }

  return {
    items: [],
    error: result.reason instanceof Error ? result.reason.message : fallbackMessage,
  };
}

export async function loadMarketWorkspaceData({
  symbol,
  startDate,
  endDate,
  interval = '1d',
  getKline,
  getCompanyNews,
}: LoadMarketWorkspaceDataOptions): Promise<LoadMarketWorkspaceDataResult> {
  const normalizedSymbol = validateCnSymbol(symbol);

  const [klineResult, companyNewsResult] = await Promise.allSettled([
    getKline(normalizedSymbol, startDate, endDate, interval),
    getCompanyNews(normalizedSymbol, startDate, endDate, 6),
  ]);

  if (klineResult.status !== 'fulfilled') {
    throw klineResult.reason;
  }

  return {
    symbol: normalizedSymbol,
    interval: klineResult.value.interval,
    adjust: klineResult.value.adjust ?? null,
    source: klineResult.value.source ?? null,
    candles: klineResult.value.candles,
    rangeLabel: createRangeLabel(startDate, endDate),
    companyNews: resolvePanelState(companyNewsResult, '公司新闻暂时不可用。'),
  };
}
