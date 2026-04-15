import { useFlowContext } from '@/contexts/flow-context';
import { useNodeContext } from '@/contexts/node-context';
import { cn } from '@/lib/utils';
import { useEffect, useState } from 'react';
import { BacktestOutput } from './backtest-output';
import { sortAgents } from './output-tab-utils';
import { RegularOutput } from './regular-output';

interface OutputTabProps {
  className?: string;
}

export function OutputTab({ className }: OutputTabProps) {
  const { currentFlowId } = useFlowContext();
  const { getAgentNodeDataForFlow, getOutputNodeDataForFlow } = useNodeContext();
  const [, setUpdateTrigger] = useState(0);

  const agentData = getAgentNodeDataForFlow(currentFlowId?.toString() || null);
  const outputData = getOutputNodeDataForFlow(currentFlowId?.toString() || null);

  useEffect(() => {
    const interval = setInterval(() => {
      setUpdateTrigger((prev) => prev + 1);
    }, 1000);

    return () => clearInterval(interval);
  }, []);

  const isBacktestRun = agentData && agentData['backtest'];
  const sortedAgents = sortAgents(
    Object.entries(agentData).filter(([agentId]) => agentId !== 'backtest'),
  );

  return (
    <div className={cn('h-full overflow-y-auto font-mono text-sm', className)}>
      {isBacktestRun && (
        <BacktestOutput agentData={agentData} outputData={outputData} />
      )}

      {!isBacktestRun && (
        <RegularOutput sortedAgents={sortedAgents} outputData={outputData} />
      )}

      {!outputData && sortedAgents.length === 0 && !isBacktestRun && (
        <div className="py-8 text-center text-muted-foreground">
          暂无输出内容。运行一次分析后，这里会显示进度和结果。
        </div>
      )}
    </div>
  );
}
