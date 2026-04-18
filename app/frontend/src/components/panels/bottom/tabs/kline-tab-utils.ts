import type {
  KlineCandle,
  KlineResponse,
  RealtimeQuoteItem,
  RealtimeQuotesResponse,
} from '@/services/types';

const CN_SYMBOL_PATTERN = /^(?:\d{6}(?:\.(?:SH|SZ|BJ|SS))?)$/i;

type GetKline = (
  symbol: string,
  startDate: string,
  endDate: string,
  interval?: string,
) => Promise<KlineResponse>;

type GetRealtimeQuotes = (symbols: string[]) => Promise<RealtimeQuotesResponse>;

interface LoadKlineChartDataOptions {
  symbol: string;
  startDate: string;
  endDate: string;
  interval?: string;
  getKline: GetKline;
  getRealtimeQuotes: GetRealtimeQuotes;
  onQuote?: (quote: RealtimeQuoteItem | null) => void;
  onQuoteError?: (error: unknown) => void;
}

interface LoadKlineChartDataResult {
  candles: KlineCandle[];
  quote: RealtimeQuoteItem | null;
  rangeLabel: string;
  source: string | null;
  interval: string;
}

function createRangeLabel(startDate: string, endDate: string) {
  return `${startDate} 至 ${endDate}`;
}

function validateCnSymbol(symbol: string) {
  const normalizedSymbol = symbol.trim().toUpperCase();
  if (CN_SYMBOL_PATTERN.test(normalizedSymbol)) {
    return normalizedSymbol;
  }

  throw new Error('A股代码需为6位数字，例如 300750 或 600519。');
}

export async function loadKlineChartData({
  symbol,
  startDate,
  endDate,
  interval = '1d',
  getKline,
  getRealtimeQuotes,
  onQuote,
  onQuoteError,
}: LoadKlineChartDataOptions): Promise<LoadKlineChartDataResult> {
  const normalizedSymbol = validateCnSymbol(symbol);
  const response = await getKline(normalizedSymbol, startDate, endDate, interval);

  void Promise.resolve()
    .then(() => getRealtimeQuotes([normalizedSymbol]))
    .then((quoteResponse) => {
      onQuote?.(quoteResponse.quotes[normalizedSymbol] ?? null);
    })
    .catch((error) => {
      onQuote?.(null);
      onQuoteError?.(error);
    });

  return {
    candles: response.candles,
    quote: null,
    rangeLabel: createRangeLabel(startDate, endDate),
    source: response.source ?? null,
    interval: response.interval,
  };
}
