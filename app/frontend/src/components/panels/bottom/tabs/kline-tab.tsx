import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { useLayoutContext } from '@/contexts/layout-context';
import { cn } from '@/lib/utils';
import { marketDataApi } from '@/services/market-data-api';
import type {
  CompanyNewsItem,
  KlineCandle,
  MarketSearchItem,
} from '@/services/types';
import {
  CandlestickSeries,
  ColorType,
  HistogramSeries,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type Time,
} from 'lightweight-charts';
import { Search } from 'lucide-react';
import { useTheme } from 'next-themes';
import { useEffect, useRef, useState } from 'react';
import { getDateWindow } from './kline-date-utils';
import { toCandlestickData, toVolumeData } from './kline-chart-utils';
import { loadMarketWorkspaceData } from './market-workspace-utils';

interface KlineTabProps {
  className?: string;
}

type RangeOption = '1M' | '3M' | '6M' | '1Y';
type IntervalOption = '1d' | '1w' | '1M' | '1m' | '5m' | '15m' | '30m' | '60m';

interface PanelState<T> {
  items: T[];
  error: string | null;
}

const RANGE_OPTIONS: Array<{ label: string; value: RangeOption }> = [
  { label: '近1月', value: '1M' },
  { label: '近3月', value: '3M' },
  { label: '近6月', value: '6M' },
  { label: '近1年', value: '1Y' },
];

const INTERVAL_OPTIONS: Array<{ label: string; value: IntervalOption }> = [
  { label: '1日', value: '1d' },
  { label: '1周', value: '1w' },
  { label: '1月', value: '1M' },
  { label: '1分', value: '1m' },
  { label: '5分', value: '5m' },
  { label: '15分', value: '15m' },
  { label: '30分', value: '30m' },
  { label: '60分', value: '60m' },
];

function formatDateTime(value?: string | null) {
  if (!value) {
    return '--';
  }

  return value.replace('T', ' ');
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

function PanelMessage({
  message,
  tone = 'muted',
}: {
  message: string;
  tone?: 'muted' | 'error';
}) {
  return (
    <div
      className={cn(
        'rounded-md border px-3 py-2 text-sm',
        tone === 'error'
          ? 'border-red-500/40 text-red-400'
          : 'border-dashed text-muted-foreground',
      )}
    >
      {message}
    </div>
  );
}

function CompanyNewsPanel({ state }: { state: PanelState<CompanyNewsItem> }) {
  if (state.error) {
    return <PanelMessage message={state.error} tone="error" />;
  }

  if (state.items.length === 0) {
    return <PanelMessage message="暂无公司新闻数据。" />;
  }

  return (
    <div className="space-y-3">
      {state.items.map((item) => (
        <a
          key={`${item.url}-${item.date}`}
          href={item.url}
          target="_blank"
          rel="noreferrer"
          className="block rounded-md border px-3 py-3 text-sm transition-colors hover:bg-accent/50"
        >
          <div className="font-medium leading-6">{item.title}</div>
          <div className="mt-2 flex flex-wrap gap-2 text-xs text-muted-foreground">
            <span>{item.source}</span>
            <span>{item.author || '未知作者'}</span>
            <span>{formatDateTime(item.date)}</span>
            {item.sentiment && <span>情绪：{item.sentiment}</span>}
          </div>
        </a>
      ))}
    </div>
  );
}

export function KlineTab({ className }: KlineTabProps) {
  const { resolvedTheme } = useTheme();
  const { selectedMarketSymbol, setSelectedMarketSymbol } = useLayoutContext();
  const [query, setQuery] = useState('');
  const [searchResults, setSearchResults] = useState<MarketSearchItem[]>([]);
  const [selectedMarketInfo, setSelectedMarketInfo] = useState<MarketSearchItem | null>(null);
  const [candles, setCandles] = useState<KlineCandle[]>([]);
  const [activeRange, setActiveRange] = useState<RangeOption>('6M');
  const [activeInterval, setActiveInterval] = useState<IntervalOption>('1d');
  const [isSearchLoading, setIsSearchLoading] = useState(false);
  const [isWorkspaceLoading, setIsWorkspaceLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [displayedRangeLabel, setDisplayedRangeLabel] = useState<string | null>(null);
  const [marketSource, setMarketSource] = useState<string | null>(null);
  const [companyNews, setCompanyNews] = useState<PanelState<CompanyNewsItem>>({
    items: [],
    error: null,
  });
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
        const response = await marketDataApi.searchStocks(trimmedQuery);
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
        timeVisible: true,
        secondsVisible: false,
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
      setError(null);
      setDisplayedRangeLabel(null);
      setMarketSource(null);
      setCompanyNews({ items: [], error: null });
      return;
    }

    setQuery(selectedMarketSymbol);

    let isCancelled = false;
    const { startDate, endDate } = getDateWindow(activeRange);

    const loadWorkspace = async () => {
      try {
        setIsWorkspaceLoading(true);
        setError(null);

        const result = await loadMarketWorkspaceData({
          symbol: selectedMarketSymbol,
          startDate,
          endDate,
          interval: activeInterval,
          getKline: marketDataApi.getKline,
          getCompanyNews: marketDataApi.getCompanyNews,
        });

        if (isCancelled) {
          return;
        }

        setCandles(result.candles);
        setDisplayedRangeLabel(result.rangeLabel);
        setMarketSource(result.source ?? null);
        setCompanyNews(result.companyNews);

        if (result.candles.length === 0) {
          setError('当前暂无可用的 K 线数据。请确认股票代码正确，并重试。');
        }
      } catch (workspaceError) {
        if (isCancelled) {
          return;
        }

        setCandles([]);
        setDisplayedRangeLabel(null);
        setMarketSource(null);
        setCompanyNews({ items: [], error: null });
        setError(
          workspaceError instanceof Error
            ? workspaceError.message
            : `加载 ${selectedMarketSymbol} 的市场数据失败。`,
        );
        console.error('Failed to load market workspace:', workspaceError);
      } finally {
        if (!isCancelled) {
          setIsWorkspaceLoading(false);
        }
      }
    };

    void loadWorkspace();

    return () => {
      isCancelled = true;
    };
  }, [activeInterval, activeRange, selectedMarketSymbol]);

  useEffect(() => {
    if (!candleSeriesRef.current || !volumeSeriesRef.current) {
      return;
    }

    candleSeriesRef.current.setData(toCandlestickData(candles));
    volumeSeriesRef.current.setData(toVolumeData(candles));
    chartRef.current?.timeScale().fitContent();
  }, [candles]);

  const handleSymbolSubmit = () => {
    const trimmedQuery = query.trim();
    if (!trimmedQuery) {
      return;
    }

    setSelectedMarketInfo(null);
    setSelectedMarketSymbol(trimmedQuery.toUpperCase());
    setSearchResults([]);
  };

  const handleSearchSelection = (item: MarketSearchItem) => {
    setQuery(item.symbol);
    setSelectedMarketInfo(item);
    setSelectedMarketSymbol(item.symbol.toUpperCase());
    setSearchResults([]);
  };

  const activeMarketInfo =
    selectedMarketInfo?.symbol.toUpperCase() === selectedMarketSymbol?.toUpperCase()
      ? selectedMarketInfo
      : null;

  return (
    <div className={cn('flex h-full flex-col gap-4 overflow-y-auto', className)}>
      <div className="relative flex gap-2">
        <div className="relative flex-1">
          <Input
            value={query}
            placeholder="搜索股票代码，或直接输入 A 股代码"
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                handleSymbolSubmit();
              }
            }}
          />
          <SearchResults items={searchResults} onSelect={handleSearchSelection} />
        </div>
        <Button type="button" variant="outline" className="gap-2" onClick={handleSymbolSubmit}>
          <Search className="h-4 w-4" />
          加载
        </Button>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {RANGE_OPTIONS.map((range) => (
          <Button
            key={range.value}
            type="button"
            variant={range.value === activeRange ? 'default' : 'outline'}
            size="sm"
            onClick={() => setActiveRange(range.value)}
          >
            {range.label}
          </Button>
        ))}
        {isSearchLoading && (
          <span className="self-center text-xs text-muted-foreground">搜索中...</span>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {INTERVAL_OPTIONS.map((interval) => (
          <Button
            key={interval.value}
            type="button"
            variant={interval.value === activeInterval ? 'default' : 'outline'}
            size="sm"
            onClick={() => setActiveInterval(interval.value)}
          >
            {interval.label}
          </Button>
        ))}
      </div>

      {selectedMarketSymbol ? (
        <>
          <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_300px]">
            <Card className="min-h-[480px] bg-transparent">
              <CardHeader className="pb-3">
                <CardTitle className="flex items-start justify-between gap-4">
                  <div className="space-y-1">
                    <div className="text-lg font-semibold">
                      {activeMarketInfo?.name || 'A 股市场工作台'}
                    </div>
                    <div className="text-sm text-muted-foreground">
                      {selectedMarketSymbol}
                      {activeMarketInfo?.market ? ` / ${activeMarketInfo.market}` : ''}
                    </div>
                    {displayedRangeLabel && (
                      <div className="text-xs font-normal text-muted-foreground">
                        区间：{displayedRangeLabel}
                      </div>
                    )}
                    {marketSource && (
                      <div className="text-xs font-normal text-muted-foreground">
                        K 线数据源：{marketSource}
                      </div>
                    )}
                  </div>
                  {isWorkspaceLoading && (
                    <span className="text-xs font-normal text-muted-foreground">加载中...</span>
                  )}
                </CardTitle>
              </CardHeader>
              <CardContent className="h-[400px]">
                <div ref={chartContainerRef} className="h-full w-full" />
              </CardContent>
            </Card>

            <div className="grid gap-4">
              <Card className="bg-transparent">
                <CardHeader className="pb-3">
                  <CardTitle className="text-base">公司新闻</CardTitle>
                </CardHeader>
                <CardContent className="max-h-[360px] overflow-y-auto pt-0 pr-1">
                  <CompanyNewsPanel state={companyNews} />
                </CardContent>
              </Card>
            </div>
          </div>

          {error && (
            <Card className="border-red-500/40 bg-transparent">
              <CardContent className="pt-6 text-sm text-red-400">{error}</CardContent>
            </Card>
          )}
        </>
      ) : (
        <Card className="bg-transparent">
          <CardContent className="flex min-h-[260px] items-center justify-center text-sm text-muted-foreground">
            搜索 A 股代码，或点击输出面板中的任意股票代码，在这里查看对应的 K 线和公司新闻。
          </CardContent>
        </Card>
      )}
    </div>
  );
}
