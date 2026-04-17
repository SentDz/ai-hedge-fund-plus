import { CheckCircle, Clock, MoreHorizontal, XCircle } from 'lucide-react';
import { extractBaseAgentKey } from '@/data/node-mappings';
import { zhLabel } from '@/utils/chinese-ui';

// Helper function to detect if content is JSON
export function isJsonString(str: string): boolean {
  try {
    const parsed = JSON.parse(str);
    return typeof parsed === 'object' && parsed !== null;
  } catch {
    return false;
  }
}

// Helper function to get display name for agent
export function getDisplayName(agentName: string): string {
  const name = extractBaseAgentKey(agentName.replace("_agent", ""));

  // Replace remaining underscores with spaces and title case
  const englishName = name.replace(/_/g, " ").replace(/\b\w/g, l => l.toUpperCase());
  return zhLabel(englishName);
}

export function getStatusLabel(status: string): string {
  switch (status.toUpperCase()) {
    case 'IN_PROGRESS':
      return '进行中';
    case 'COMPLETE':
      return '已完成';
    case 'ERROR':
      return '错误';
    case 'IDLE':
      return '空闲';
    default:
      return status;
  }
}

// Helper function to get status icon and color
export function getStatusIcon(status: string) {
  switch (status.toLowerCase()) {
    case 'complete':
      return { icon: CheckCircle, color: 'text-green-500' };
    case 'error':
      return { icon: XCircle, color: 'text-red-500' };
    case 'in_progress':
      return { icon: MoreHorizontal, color: 'text-yellow-500' };
    default:
      return { icon: Clock, color: 'text-muted-foreground' };
  }
}

// Helper function to get signal color
export function getSignalColor(signal: string): string {
  switch (signal.toUpperCase()) {
    case 'BULLISH':
      return 'text-green-500';
    case 'BEARISH':
      return 'text-red-500';
    case 'NEUTRAL':
      return 'text-primary';
    default:
      return 'text-muted-foreground';
  }
}

export function getSignalLabel(signal: string): string {
  switch (signal.toUpperCase()) {
    case 'BULLISH':
      return '看多';
    case 'BEARISH':
      return '看空';
    case 'NEUTRAL':
      return '中性';
    default:
      return '未知';
  }
}

// Helper function to get action color
export function getActionColor(action: string): string {
  switch (action.toUpperCase()) {
    case 'BUY':
    case 'COVER':
      return 'text-green-500';
    case 'SELL':
    case 'SHORT':
      return 'text-red-500';
    case 'HOLD':
      return 'text-primary';
    default:
      return 'text-muted-foreground';
  }
}

export function getActionLabel(action: string): string {
  switch (action.toUpperCase()) {
    case 'BUY':
      return '买入';
    case 'SELL':
      return '卖出';
    case 'HOLD':
      return '持有';
    case 'SHORT':
      return '做空';
    case 'COVER':
      return '回补';
    default:
      return '未知';
  }
}

// Helper function to sort agents in display order
export function sortAgents(agents: [string, any][]): [string, any][] {
  return agents.sort(([agentA, dataA], [agentB, dataB]) => {
    // First, sort by agent type priority (Risk Management and Portfolio Management at bottom)
    const getPriority = (agentName: string) => {
      if (agentName.includes("risk_management")) return 3;
      if (agentName.includes("portfolio_management")) return 4;
      return 1;
    };
    
    const priorityA = getPriority(agentA);
    const priorityB = getPriority(agentB);
    
    // If different priorities, sort by priority
    if (priorityA !== priorityB) {
      return priorityA - priorityB;
    }
    
    // If same priority, sort by timestamp (ascending - oldest first)
    const timestampA = dataA.timestamp ? new Date(dataA.timestamp).getTime() : 0;
    const timestampB = dataB.timestamp ? new Date(dataB.timestamp).getTime() : 0;
    
    if (timestampA !== timestampB) {
      return timestampA - timestampB;
    }
    
    // If no timestamp difference, sort alphabetically
    return agentA.localeCompare(agentB);
  });
} 
