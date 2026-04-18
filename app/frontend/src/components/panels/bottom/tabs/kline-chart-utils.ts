import type { KlineCandle } from '@/services/types';
import type { CandlestickData, HistogramData, Time } from 'lightweight-charts';

function toChartTime(value: string): Time {
  if (value.includes(' ')) {
    return Math.floor(new Date(value.replace(' ', 'T')).getTime() / 1000) as Time;
  }

  return value.slice(0, 10) as Time;
}

export function toCandlestickData(candles: KlineCandle[]): CandlestickData<Time>[] {
  return candles.map((candle) => ({
    time: toChartTime(candle.time),
    open: candle.open,
    high: candle.high,
    low: candle.low,
    close: candle.close,
  }));
}

export function toVolumeData(candles: KlineCandle[]): HistogramData<Time>[] {
  return candles.map((candle) => ({
    time: toChartTime(candle.time),
    value: candle.volume,
    color: candle.close >= candle.open ? '#22c55e66' : '#ef444466',
  }));
}
