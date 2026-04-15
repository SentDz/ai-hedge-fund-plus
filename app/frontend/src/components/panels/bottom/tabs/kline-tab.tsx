import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { useLayoutContext } from '@/contexts/layout-context';
import { cn } from '@/lib/utils';
import { api } from '@/services/api';
import type {
  KlineCandle,
  MarketSearchItem,
  RealtimeQuoteItem,
} from '@/services/types';
import {
  CandlestickSeries,
  ColorType,
  HistogramSeries,
  createChart,
  type CandlestickData,
  type HistogramData,
  type IChartApi,
  type ISeriesApi,
  type Time,
} from 'lightweight-charts';
import { Search } from 'lucide-react';
import { useTheme } from 'next-themes';
import { useEffect, useRef, useState } from 'react';
import { loadKlineChartData } from './kline-tab-utils';

interface KlineTabProps {
  className?: string;
}

type RangeOption = '1M' | '3M' | '6M' | '1Y';

const RANGE_OPTIONS: RangeOption[] = ['1M', '3M', '6M', '1Y'];

function getDateWindow(range: RangeOption) {
  const endDate = new Date();
  const startDate = new Date(endDate);

  switch (range) {
    case '1M':
      startDate.setMonth(startDate.getMonth() - 1);
      break;
    case '3M':
      startDate.setMonth(startDate.getMonth() - 3);
      break;
    case '6M':
      startDate.setMonth(startDate.getMonth() - 6);
      break;
    case '1Y':
      startDate.setFullYear(startDate.getFullYear() - 1);
      break;
  }

  const formatDate = (value: Date) => value.toISOString().slice(0, 10);

  return {
    startDate: formatDate(startDate),
    endDate: formatDate(endDate),
  };
}

function formatPrice(value?: number | null) {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return '--';
  }

  return value.toFixed(2);
}

function formatNumber(value?: number | null) {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return '--';
  }

  return value.toLocaleString();
}

function SearchResults({
  items,
  onSelect,
}: {
  items: MarketSearchItem[];
  onSelect: (item: MarketSearchItem) => void;
}) {
  if (items.length === 0) {
    return null;
  }

  return (
    <div className="absolute left-0 right-0 top-full z-20 mt-2 overflow-hidden rounded-md border bg-panel shadow-lg">
      {items.map((item) => (
        <button
          key={`${item.symbol}-${item.market}`}
          type="button"
          className="flex w-full items-center justify-between px-3 py-2 text-left text-sm transition-colors hover:bg-accent"
          onClick={() => onSelect(item)}
        >
          <div>
            <div className="font-medium">{item.symbol}</div>
            <div className="text-xs text-muted-foreground">{item.name}</div>
          </div>
          <span className="text-xs text-muted-foreground">{item.market}</span>
        </button>
      ))}
    </div>
  );
}

export function KlineTab({ className }: KlineTabProps) {
  const { resolvedTheme } = useTheme();
  const { selectedMarketSymbol, setSelectedMarketSymbol } = useLayoutContext();
  const [query, setQuery] = useState('');
  const [searchResults, setSearchResults] = useState<MarketSearchItem[]>([]);
  const [candles, setCandles] = useState<KlineCandle[]>([]);
  const [quote, setQuote] = useState<RealtimeQuoteItem | null>(null);
  const [activeRange, setActiveRange] = useState<RangeOption>('6M');
  const [isSearchLoading, setIsSearchLoading] = useState(false);
  const [isChartLoading, setIsChartLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [rangeNotice, setRangeNotice] = useState<string | null>(null);
  const [displayedRangeLabel, setDisplayedRangeLabel] = useState<string | null>(null);
  const chartContainerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candleSeriesRef = useRef<ISeriesApi<'Candlestick', Time> | null>(null);
  const volumeSeriesRef = useRef<ISeriesApi<'Histogram', Time> | null>(null);

  useEffect(() => {
    const trimmedQuery = query.trim();
    if (trimmedQuery.length < 2) {
      setSearchResults([]);
      setIsSearchLoading(false);
      return;
    }

    let isCancelled = false;
    const timeoutId = window.setTimeout(async () => {
      try {
        setIsSearchLoading(true);
        const response = await api.searchStocks(trimmedQuery);
        if (!isCancelled) {
          setSearchResults(response.items.slice(0, 8));
        }
      } catch (searchError) {
        if (!isCancelled) {
          console.error('Failed to search stocks:', searchError);
          setSearchResults([]);
        }
      } finally {
        if (!isCancelled) {
          setIsSearchLoading(false);
        }
      }
    }, 250);

    return () => {
      isCancelled = true;
      window.clearTimeout(timeoutId);
    };
  }, [query]);

  useEffect(() => {
    if (!chartContainerRef.current) {
      return;
    }

    const chart = createChart(chartContainerRef.current, {
      autoSize: true,
      layout: {
        background: {
          color: 'transparent',
          type: ColorType.Solid,
        },
        textColor: resolvedTheme === 'light' ? '#111827' : '#e5e7eb',
        attributionLogo: false,
      },
      grid: {
        vertLines: {
          color: resolvedTheme === 'light' ? '#e5e7eb' : '#1f2937',
        },
        horzLines: {
          color: resolvedTheme === 'light' ? '#e5e7eb' : '#1f2937',
        },
      },
      rightPriceScale: {
        borderVisible: false,
      },
      timeScale: {
        borderVisible: false,
      },
      crosshair: {
        vertLine: {
          labelVisible: false,
        },
      },
    });

    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor: '#22c55e',
      downColor: '#ef4444',
      wickUpColor: '#22c55e',
      wickDownColor: '#ef4444',
      borderVisible: false,
    });
    candleSeries.priceScale().applyOptions({
      scaleMargins: {
        top: 0.12,
        bottom: 0.28,
      },
    });

    const volumeSeries = chart.addSeries(HistogramSeries, {
      color: '#60a5fa',
      priceFormat: {
        type: 'volume',
      },
    });
    volumeSeries.priceScale().applyOptions({
      scaleMargins: {
        top: 0.78,
        bottom: 0,
      },
    });

    const resizeObserver = new ResizeObserver(() => {
      chart.timeScale().fitContent();
    });
    resizeObserver.observe(chartContainerRef.current);

    chartRef.current = chart;
    candleSeriesRef.current = candleSeries;
    volumeSeriesRef.current = volumeSeries;

    return () => {
      resizeObserver.disconnect();
      chart.remove();
      chartRef.current = null;
      candleSeriesRef.current = null;
      volumeSeriesRef.current = null;
    };
  }, [resolvedTheme]);

  useEffect(() => {
    if (!selectedMarketSymbol) {
      setCandles([]);
      setQuote(null);
      setError(null);
      setRangeNotice(null);
      setDisplayedRangeLabel(null);
      return;
    }

    let isCancelled = false;
    const { startDate, endDate } = getDateWindow(activeRange);

    const loadMarketData = async () => {
      try {
        setIsChartLoading(true);
        setError(null);
        setQuote(null);
        setRangeNotice(null);

        const result = await loadKlineChartData({
          symbol: selectedMarketSymbol,
          startDate,
          endDate,
          getKline: api.getKline,
          getRealtimeQuotes: api.getRealtimeQuotes,
          onQuote: (nextQuote) => {
            if (!isCancelled) {
              setQuote(nextQuote);
            }
          },
          onQuoteError: (quoteError) => {
            if (!isCancelled) {
              console.error('Failed to load realtime quote:', quoteError);
            }
          },
        });

        if (isCancelled) {
          return;
        }

        setCandles(result.candles);
        setDisplayedRangeLabel(result.rangeLabel);
        if (result.usedFallbackRange) {
          setRangeNotice(`当前区间暂无数据，已自动回退并展示 ${result.rangeLabel} 的最近可用 K 线。`);
        } else {
          setRangeNotice(null);
        }
        if (result.candles.length === 0) {
          setError(`当前没有可用的 K 线数据。请确认股票代码正确，并尽量使用 6 位 A 股代码，例如 300750 或 600519。`);
        }
      } catch (klineError) {
        if (isCancelled) {
          return;
        }

        setCandles([]);
        setQuote(null);
        setDisplayedRangeLabel(null);
        setRangeNotice(null);
        setError(
          klineError instanceof Error
            ? klineError.message
            : `Failed to load K-line data for ${selectedMarketSymbol}.`,
        );
        console.error('Failed to load K-line data:', klineError);
      } finally {
        if (!isCancelled) {
          setIsChartLoading(false);
        }
      }
    };

    void loadMarketData();

    return () => {
      isCancelled = true;
    };
  }, [activeRange, selectedMarketSymbol]);

  useEffect(() => {
    if (!candleSeriesRef.current || !volumeSeriesRef.current) {
      return;
    }

    const candleData: CandlestickData<Time>[] = candles.map((candle) => ({
      time: candle.time.slice(0, 10),
      open: candle.open,
      high: candle.high,
      low: candle.low,
      close: candle.close,
    }));
    const volumeData: HistogramData<Time>[] = candles.map((candle) => ({
      time: candle.time.slice(0, 10),
      value: candle.volume,
      color: candle.close >= candle.open ? '#22c55e66' : '#ef444466',
    }));

    candleSeriesRef.current.setData(candleData);
    volumeSeriesRef.current.setData(volumeData);
    chartRef.current?.timeScale().fitContent();
  }, [candles]);

  const handleSymbolSubmit = () => {
    const trimmedQuery = query.trim();
    if (!trimmedQuery) {
      return;
    }

    setSelectedMarketSymbol(trimmedQuery.toUpperCase());
    setSearchResults([]);
  };

  const handleSearchSelection = (item: MarketSearchItem) => {
    setQuery(item.symbol);
    setSelectedMarketSymbol(item.symbol.toUpperCase());
    setSearchResults([]);
  };

  const quoteChange =
    quote?.price !== null &&
    quote?.price !== undefined &&
    quote?.previous_close !== null &&
    quote?.previous_close !== undefined
      ? quote.price - quote.previous_close
      : null;
  const quoteChangePercent =
    quoteChange !== null && quote?.previous_close
      ? (quoteChange / quote.previous_close) * 100
      : null;

  return (
    <div className={cn('flex h-full flex-col gap-4 overflow-y-auto', className)}>
      <div className="relative flex gap-2">
        <div className="relative flex-1">
          <Input
            value={query}
            placeholder="Search CN symbol or enter ticker"
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                handleSymbolSubmit();
              }
            }}
          />
          <SearchResults items={searchResults} onSelect={handleSearchSelection} />
        </div>
        <Button
          type="button"
          variant="outline"
          className="gap-2"
          onClick={handleSymbolSubmit}
        >
          <Search className="h-4 w-4" />
          Load
        </Button>
      </div>

      <div className="flex flex-wrap gap-2">
        {RANGE_OPTIONS.map((range) => (
          <Button
            key={range}
            type="button"
            variant={range === activeRange ? 'default' : 'outline'}
            size="sm"
            onClick={() => setActiveRange(range)}
          >
            {range}
          </Button>
        ))}
        {isSearchLoading && (
          <span className="self-center text-xs text-muted-foreground">Searching...</span>
        )}
      </div>

      {selectedMarketSymbol ? (
        <>
          <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_320px]">
            <Card className="min-h-[420px] bg-transparent">
              <CardHeader className="pb-3">
                <CardTitle className="flex items-center justify-between gap-3">
                  <div className="flex flex-col">
                    <span>{selectedMarketSymbol}</span>
                    {displayedRangeLabel && (
                      <span className="text-xs font-normal text-muted-foreground">
                        区间：{displayedRangeLabel}
                      </span>
                    )}
                  </div>
                  {isChartLoading && (
                    <span className="text-xs font-normal text-muted-foreground">Refreshing...</span>
                  )}
                </CardTitle>
              </CardHeader>
              <CardContent className="h-[360px]">
                <div ref={chartContainerRef} className="h-full w-full" />
              </CardContent>
            </Card>

            <div className="grid gap-4">
              <Card className="bg-transparent">
                <CardHeader className="pb-3">
                  <CardTitle className="text-base">Realtime snapshot</CardTitle>
                </CardHeader>
                <CardContent className="grid grid-cols-2 gap-3 text-sm">
                  <div>
                    <div className="text-xs text-muted-foreground">Last</div>
                    <div className="text-lg font-semibold">{formatPrice(quote?.price)}</div>
                  </div>
                  <div>
                    <div className="text-xs text-muted-foreground">Change</div>
                    <div
                      className={cn(
                        'text-lg font-semibold',
                        quoteChange !== null && quoteChange >= 0 ? 'text-green-500' : 'text-red-500',
                      )}
                    >
                      {quoteChange === null
                        ? '--'
                        : `${quoteChange >= 0 ? '+' : ''}${quoteChange.toFixed(2)}`}
                    </div>
                    <div className="text-xs text-muted-foreground">
                      {quoteChangePercent === null
                        ? '--'
                        : `${quoteChangePercent >= 0 ? '+' : ''}${quoteChangePercent.toFixed(2)}%`}
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-muted-foreground">Open</div>
                    <div>{formatPrice(quote?.open)}</div>
                  </div>
                  <div>
                    <div className="text-xs text-muted-foreground">Prev close</div>
                    <div>{formatPrice(quote?.previous_close)}</div>
                  </div>
                  <div>
                    <div className="text-xs text-muted-foreground">High</div>
                    <div>{formatPrice(quote?.high)}</div>
                  </div>
                  <div>
                    <div className="text-xs text-muted-foreground">Low</div>
                    <div>{formatPrice(quote?.low)}</div>
                  </div>
                  <div className="col-span-2">
                    <div className="text-xs text-muted-foreground">Volume</div>
                    <div>{formatNumber(quote?.volume)}</div>
                  </div>
                </CardContent>
              </Card>

              <Card className="bg-transparent">
                <CardHeader className="pb-3">
                  <CardTitle className="text-base">Context</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2 text-sm text-muted-foreground">
                  <p>The active symbol is shared with the output panel.</p>
                  <p>Clicking a ticker in execution results will open this tab for that symbol.</p>
                </CardContent>
              </Card>
            </div>
          </div>

          {error && (
            <Card className="border-red-500/40 bg-transparent">
              <CardContent className="pt-6 text-sm text-red-400">{error}</CardContent>
            </Card>
          )}

          {rangeNotice && (
            <Card className="border-sky-500/40 bg-transparent">
              <CardContent className="pt-6 text-sm text-sky-400">{rangeNotice}</CardContent>
            </Card>
          )}
        </>
      ) : (
        <Card className="bg-transparent">
          <CardContent className="flex min-h-[240px] items-center justify-center text-sm text-muted-foreground">
            Search a CN symbol or click any ticker from the output panel to load its K-line chart.
          </CardContent>
        </Card>
      )}
    </div>
  );
}
