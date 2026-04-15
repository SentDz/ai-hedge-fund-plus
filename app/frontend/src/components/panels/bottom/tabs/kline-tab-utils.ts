import type {
  KlineCandle,
  KlineResponse,
  RealtimeQuoteItem,
  RealtimeQuotesResponse,
} from '@/services/types';

const CN_SYMBOL_PATTERN = /^(?:\d{6}(?:\.(?:SH|SZ|BJ|SS))?)$/i;
const MAX_FALLBACK_YEARS = 3;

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
  usedFallbackRange: boolean;
}

function formatDate(date: Date) {
  return date.toISOString().slice(0, 10);
}

function shiftDateByYears(dateString: string, years: number) {
  const [year, month, day] = dateString.split('-').map(Number);
  const date = new Date(Date.UTC(year, month - 1, day));
  date.setUTCFullYear(date.getUTCFullYear() - years);
  return formatDate(date);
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

async function findFirstAvailableCandleRange({
  symbol,
  startDate,
  endDate,
  interval,
  getKline,
}: {
  symbol: string;
  startDate: string;
  endDate: string;
  interval: string;
  getKline: GetKline;
}) {
  for (let yearsBack = 0; yearsBack <= MAX_FALLBACK_YEARS; yearsBack += 1) {
    const rangeStartDate =
      yearsBack === 0 ? startDate : shiftDateByYears(startDate, yearsBack);
    const rangeEndDate =
      yearsBack === 0 ? endDate : shiftDateByYears(endDate, yearsBack);

    const response = await getKline(symbol, rangeStartDate, rangeEndDate, interval);
    if (response.candles.length > 0 || yearsBack === MAX_FALLBACK_YEARS) {
      return {
        candles: response.candles,
        rangeLabel: createRangeLabel(rangeStartDate, rangeEndDate),
        usedFallbackRange: yearsBack > 0 && response.candles.length > 0,
      };
    }
  }

  return {
    candles: [],
    rangeLabel: createRangeLabel(startDate, endDate),
    usedFallbackRange: false,
  };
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
  const klineResult = await findFirstAvailableCandleRange({
    symbol: normalizedSymbol,
    startDate,
    endDate,
    interval,
    getKline,
  });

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
    candles: klineResult.candles,
    quote: null,
    rangeLabel: klineResult.rangeLabel,
    usedFallbackRange: klineResult.usedFallbackRange,
  };
}
