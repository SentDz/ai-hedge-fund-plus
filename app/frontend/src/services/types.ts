// Shared types for API requests and responses
export enum ModelProvider {
  OPENAI = 'OpenAI',
  ANTHROPIC = 'Anthropic',
  GROQ = 'Groq',
  OLLAMA = 'Ollama',
}

export interface AgentModelConfig {
  agent_id: string;
  model_id?: number;
  model_name?: string;
  model_provider?: string;
}

export interface GraphNode {
  id: string;
  type?: string;
  data?: any;
  position?: { x: number; y: number };
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  type?: string;
  data?: any;
}

export interface PortfolioPosition {
  ticker: string;
  quantity: number;
  trade_price: number;
}

// Base interface for shared fields between HedgeFundRequest and BacktestRequest
export interface BaseHedgeFundRequest {
  tickers: string[];
  graph_nodes: GraphNode[];
  graph_edges: GraphEdge[];
  agent_models?: AgentModelConfig[];
  model_name?: string;
  model_provider?: ModelProvider;
  margin_requirement?: number;
  portfolio_positions?: PortfolioPosition[];
}

export interface HedgeFundRequest extends BaseHedgeFundRequest {
  end_date?: string;
  start_date?: string;
  initial_cash?: number;
}

export interface BacktestRequest extends BaseHedgeFundRequest {
  start_date: string;
  end_date: string;
  initial_capital?: number;
}

export interface BacktestDayResult {
  date: string;
  portfolio_value: number;
  cash: number;
  decisions: Record<string, any>;
  executed_trades: Record<string, number>;
  analyst_signals: Record<string, any>;
  current_prices: Record<string, number>;
  long_exposure: number;
  short_exposure: number;
  gross_exposure: number;
  net_exposure: number;
  long_short_ratio: number | null;
}

export interface BacktestPerformanceMetrics {
  sharpe_ratio?: number;
  sortino_ratio?: number;
  max_drawdown?: number;
  max_drawdown_date?: string;
  long_short_ratio?: number;
  gross_exposure?: number;
  net_exposure?: number;
}

export interface KlineCandle {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface KlineResponse {
  symbol: string;
  interval: string;
  adjust?: string | null;
  source?: string | null;
  candles: KlineCandle[];
}

export interface MarketSearchItem {
  symbol: string;
  name: string;
  market: string;
}

export interface MarketSearchResponse {
  items: MarketSearchItem[];
}

export interface RealtimeQuoteItem {
  symbol: string;
  price?: number | null;
  open?: number | null;
  high?: number | null;
  low?: number | null;
  previous_close?: number | null;
  volume?: number | null;
  source?: string | null;
}

export interface RealtimeQuotesResponse {
  quotes: Record<string, RealtimeQuoteItem>;
}

export interface FinancialMetricItem {
  ticker: string;
  report_period: string;
  period: string;
  currency: string;
  market_cap?: number | null;
  enterprise_value?: number | null;
  price_to_earnings_ratio?: number | null;
  price_to_book_ratio?: number | null;
  price_to_sales_ratio?: number | null;
  enterprise_value_to_ebitda_ratio?: number | null;
  enterprise_value_to_revenue_ratio?: number | null;
  free_cash_flow_yield?: number | null;
  peg_ratio?: number | null;
  gross_margin?: number | null;
  operating_margin?: number | null;
  net_margin?: number | null;
  return_on_equity?: number | null;
  return_on_assets?: number | null;
  return_on_invested_capital?: number | null;
  asset_turnover?: number | null;
  inventory_turnover?: number | null;
  receivables_turnover?: number | null;
  days_sales_outstanding?: number | null;
  operating_cycle?: number | null;
  working_capital_turnover?: number | null;
  current_ratio?: number | null;
  quick_ratio?: number | null;
  cash_ratio?: number | null;
  operating_cash_flow_ratio?: number | null;
  debt_to_equity?: number | null;
  debt_to_assets?: number | null;
  interest_coverage?: number | null;
  revenue_growth?: number | null;
  earnings_growth?: number | null;
  book_value_growth?: number | null;
  earnings_per_share_growth?: number | null;
  free_cash_flow_growth?: number | null;
  operating_income_growth?: number | null;
  ebitda_growth?: number | null;
  payout_ratio?: number | null;
  earnings_per_share?: number | null;
  book_value_per_share?: number | null;
  free_cash_flow_per_share?: number | null;
}

export interface FinancialMetricsResponse {
  symbol: string;
  end_date: string;
  period: string;
  limit: number;
  items: FinancialMetricItem[];
}

export interface CompanyNewsItem {
  ticker: string;
  title: string;
  author?: string | null;
  source: string;
  date: string;
  url: string;
  sentiment?: string | null;
}

export interface CompanyNewsResponse {
  symbol: string;
  start_date?: string | null;
  end_date: string;
  limit: number;
  items: CompanyNewsItem[];
}

export interface InsiderTradeItem {
  ticker: string;
  issuer?: string | null;
  name?: string | null;
  title?: string | null;
  is_board_director?: boolean | null;
  transaction_date?: string | null;
  transaction_shares?: number | null;
  transaction_price_per_share?: number | null;
  transaction_value?: number | null;
  shares_owned_before_transaction?: number | null;
  shares_owned_after_transaction?: number | null;
  security_title?: string | null;
  filing_date: string;
}

export interface InsiderTradesResponse {
  symbol: string;
  start_date?: string | null;
  end_date: string;
  limit: number;
  items: InsiderTradeItem[];
}
