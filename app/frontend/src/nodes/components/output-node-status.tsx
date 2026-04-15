import { cn } from '@/lib/utils';
import { getStatusColor } from '../utils';

interface OutputNodeStatusProps {
  isProcessing: boolean;
  isAnyAgentRunning: boolean;
  isOutputAvailable: boolean;
  isConnected: boolean;
  onViewOutput?: () => void;
  processingText?: string;
  completingText?: string;
  availableText?: string;
  idleText?: string;
}

export function OutputNodeStatus({
  isProcessing,
  isAnyAgentRunning,
  isOutputAvailable,
  onViewOutput,
  processingText = '处理中',
  completingText = '收尾中',
  availableText = '查看输出',
  idleText = '空闲',
}: OutputNodeStatusProps) {
  const isLocallyProcessing = isProcessing;
  const isGloballyProcessing = !isProcessing && isAnyAgentRunning;
  const hasGradientAnimation = isLocallyProcessing || isGloballyProcessing;
  const isClickable = isOutputAvailable && !isLocallyProcessing && !isGloballyProcessing;

  let displayText: string;
  if (isLocallyProcessing) {
    displayText = processingText;
  } else if (isGloballyProcessing) {
    displayText = completingText;
  } else if (isOutputAvailable) {
    displayText = availableText;
  } else {
    displayText = idleText;
  }

  const status = hasGradientAnimation ? 'IN_PROGRESS' : 'IDLE';

  return (
    <div
      className={cn(
        'rounded border border-status p-2 text-xs text-foreground transition-colors',
        hasGradientAnimation ? 'gradient-animation' : getStatusColor(status),
        isClickable && 'cursor-pointer bg-primary text-primary-foreground hover:bg-primary/80',
        !isOutputAvailable && !hasGradientAnimation && 'opacity-50',
      )}
      onClick={isClickable ? onViewOutput : undefined}
    >
      {hasGradientAnimation ? (
        <div className="flex items-center justify-center gap-2">
          <span className="capitalize">{displayText}</span>
        </div>
      ) : (
        <span className="capitalize">{displayText}</span>
      )}
    </div>
  );
}
