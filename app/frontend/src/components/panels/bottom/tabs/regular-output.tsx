import { useEffect, useState } from 'react';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { useLayoutContext } from '@/contexts/layout-context';
import { cn } from '@/lib/utils';

import {
  getActionColor,
  getActionLabel,
  getAnalystSignals,
  getDecisionEntries,
  getDecisionTickers,
  getDisplayName,
  getSignalColor,
  getSignalLabel,
  getStatusIcon,
  getStatusLabel,
  getTickerDecision,
  localizeRuntimeMessage,
} from './output-tab-utils';
import { ReasoningContent } from './reasoning-content';

function TickerButton({ ticker }: { ticker: string }) {
  const { openMarketSymbol } = useLayoutContext();

  return (
    <button
      type="button"
      className="font-medium text-cyan-500 transition-colors hover:text-cyan-400 hover:underline"
      onClick={() => openMarketSymbol(ticker)}
    >
      {ticker}
    </button>
  );
}

function ProgressSection({ sortedAgents }: { sortedAgents: [string, any][] }) {
  if (sortedAgents.length === 0) return null;

  return (
    <Card className="mb-4 bg-transparent">
      <CardHeader>
        <CardTitle className="text-lg">执行进度</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-1">
          {sortedAgents.map(([agentId, data]) => {
            const { icon: StatusIcon, color } = getStatusIcon(data.status);
            const displayName = getDisplayName(agentId);
            const message = data.message
              ? localizeRuntimeMessage(data.message)
              : getStatusLabel(data.status);

            return (
              <div key={agentId} className="flex items-center gap-2">
                <StatusIcon className={cn('h-4 w-4 flex-shrink-0', color)} />
                <span className="font-medium">{displayName}</span>
                {data.ticker && <span>[<TickerButton ticker={data.ticker} />]</span>}
                <span className={cn('flex-1', color)}>{message}</span>
                {data.timestamp && (
                  <span className="text-xs text-muted-foreground">
                    {new Date(data.timestamp).toLocaleTimeString()}
                  </span>
                )}
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}

function SummarySection({ outputData }: { outputData: any }) {
  const decisions = getDecisionEntries(outputData);

  if (decisions.length === 0) return null;

  return (
    <Card className="mb-4 bg-transparent">
      <CardHeader>
        <CardTitle className="text-lg">决策摘要</CardTitle>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>股票代码</TableHead>
              <TableHead>操作</TableHead>
              <TableHead>数量</TableHead>
              <TableHead>置信度</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {decisions.map(([ticker, decision]) => (
              <TableRow key={ticker}>
                <TableCell className="font-medium">
                  <TickerButton ticker={ticker} />
                </TableCell>
                <TableCell>
                  <span className={cn('font-medium', getActionColor(decision.action || ''))}>
                    {getActionLabel(decision.action || 'UNKNOWN')}
                  </span>
                </TableCell>
                <TableCell>{decision.quantity || 0}</TableCell>
                <TableCell>{decision.confidence?.toFixed(1) || 0}%</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}

function AnalysisResultsSection({ outputData }: { outputData: any }) {
  const { setSelectedMarketSymbol } = useLayoutContext();
  const [selectedTicker, setSelectedTicker] = useState<string>('');

  const tickers = getDecisionTickers(outputData);
  const analystSignals = getAnalystSignals(outputData);

  useEffect(() => {
    if (tickers.length > 0 && !selectedTicker) {
      setSelectedTicker(tickers[0]);
    }
  }, [tickers, selectedTicker]);

  useEffect(() => {
    if (selectedTicker) {
      setSelectedMarketSymbol(selectedTicker);
    }
  }, [selectedTicker, setSelectedMarketSymbol]);

  if (!outputData) return null;
  if (tickers.length === 0) return null;

  return (
    <Card className="bg-transparent">
      <CardHeader>
        <CardTitle className="text-lg">分析详情</CardTitle>
      </CardHeader>
      <CardContent>
        <Tabs value={selectedTicker} onValueChange={setSelectedTicker} className="w-full">
          <TabsList className="mb-4 flex space-x-1 rounded-lg bg-muted p-1">
            {tickers.map((ticker) => (
              <TabsTrigger
                key={ticker}
                value={ticker}
                className="flex flex-1 items-center justify-center gap-2 rounded-md px-4 py-2.5 text-sm font-medium text-primary transition-colors hover:text-primary hover-bg data-[state=active]:active-bg data-[state=active]:text-blue-500 data-[state=active]:shadow-sm"
              >
                {ticker}
              </TabsTrigger>
            ))}
          </TabsList>

          {tickers.map((ticker) => {
            const decision = getTickerDecision(outputData, ticker);

            if (!decision) {
              return null;
            }

            return (
              <TabsContent key={ticker} value={ticker} className="space-y-4">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>分析师</TableHead>
                      <TableHead>信号</TableHead>
                      <TableHead>置信度</TableHead>
                      <TableHead>依据</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {Object.entries(analystSignals)
                      .filter(([agent, signals]: [string, any]) => (
                        ticker in signals && !agent.includes('risk_management')
                      ))
                      .sort(([agentA], [agentB]) => agentA.localeCompare(agentB))
                      .map(([agent, signals]: [string, any]) => {
                        const signal = signals[ticker];
                        const signalType = signal.signal?.toUpperCase() || 'UNKNOWN';
                        const signalColor = getSignalColor(signalType);

                        return (
                          <TableRow key={agent}>
                            <TableCell className="font-medium">{getDisplayName(agent)}</TableCell>
                            <TableCell>
                              <span className={cn('font-medium', signalColor)}>
                                {getSignalLabel(signalType)}
                              </span>
                            </TableCell>
                            <TableCell>{signal.confidence || 0}%</TableCell>
                            <TableCell className="max-w-md">
                              <ReasoningContent content={signal.reasoning} />
                            </TableCell>
                          </TableRow>
                        );
                      })}
                  </TableBody>
                </Table>

                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>字段</TableHead>
                      <TableHead>值</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    <TableRow>
                      <TableCell className="font-medium">操作</TableCell>
                      <TableCell>
                        <span className={cn('font-medium', getActionColor(decision.action || ''))}>
                          {getActionLabel(decision.action || 'UNKNOWN')}
                        </span>
                      </TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">数量</TableCell>
                      <TableCell>{decision.quantity || 0}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">置信度</TableCell>
                      <TableCell>{decision.confidence?.toFixed(1) || 0}%</TableCell>
                    </TableRow>
                    {decision.reasoning && (
                      <TableRow>
                        <TableCell className="font-medium">依据</TableCell>
                        <TableCell className="max-w-md">
                          <ReasoningContent content={decision.reasoning} />
                        </TableCell>
                      </TableRow>
                    )}
                  </TableBody>
                </Table>
              </TabsContent>
            );
          })}
        </Tabs>
      </CardContent>
    </Card>
  );
}

export function RegularOutput({
  sortedAgents,
  outputData,
}: {
  sortedAgents: [string, any][];
  outputData: any;
}) {
  return (
    <>
      <ProgressSection sortedAgents={sortedAgents} />
      <SummarySection outputData={outputData} />
      <AnalysisResultsSection outputData={outputData} />
    </>
  );
}
