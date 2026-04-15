import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import { useNodeContext } from '@/contexts/node-context';
import { formatTimeFromTimestamp } from '@/utils/date-utils';
import { formatContent } from '@/utils/text-utils';
import { AlignJustify, Copy, Loader2 } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';

interface AgentOutputDialogProps {
  isOpen: boolean;
  onOpenChange: (open: boolean) => void;
  name: string;
  nodeId: string;
  flowId: string | null;
}

export function AgentOutputDialog({
  isOpen,
  onOpenChange,
  name,
  nodeId,
  flowId,
}: AgentOutputDialogProps) {
  const { getAgentNodeDataForFlow } = useNodeContext();

  const agentNodeData = getAgentNodeDataForFlow(flowId);
  const nodeData = agentNodeData[nodeId] || {
    status: 'IDLE',
    ticker: null,
    message: '',
    messages: [],
    lastUpdated: 0,
  };

  const messages = nodeData.messages || [];
  const nodeStatus = nodeData.status;

  const [copySuccess, setCopySuccess] = useState(false);
  const [selectedTicker, setSelectedTicker] = useState<string | null>(null);
  const initialFocusRef = useRef<HTMLDivElement>(null);

  const allAnalysis = messages
    .sort((a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime())
    .reduce<Record<string, string>>((acc, msg) => {
      if (msg.analysis && Object.keys(msg.analysis).length > 0) {
        const validDecisions = Object.entries(msg.analysis)
          .filter(([_, value]) => value !== null && value !== undefined)
          .reduce((obj, [key, value]) => {
            obj[key] = value;
            return obj;
          }, {} as Record<string, string>);

        if (Object.keys(validDecisions).length > 0) {
          return { ...acc, ...validDecisions };
        }
      }
      return acc;
    }, {});

  const tickersWithDecisions = Object.keys(allAnalysis);

  useEffect(() => {
    setSelectedTicker(null);
  }, [nodeId]);

  useEffect(() => {
    if (
      tickersWithDecisions.length > 0 &&
      (!selectedTicker || !tickersWithDecisions.includes(selectedTicker))
    ) {
      setSelectedTicker(tickersWithDecisions[0]);
    }
  }, [tickersWithDecisions, selectedTicker]);

  const selectedDecision =
    selectedTicker && allAnalysis[selectedTicker] ? allAnalysis[selectedTicker] : null;

  const copyToClipboard = () => {
    if (selectedDecision) {
      navigator.clipboard
        .writeText(selectedDecision)
        .then(() => {
          setCopySuccess(true);
          setTimeout(() => setCopySuccess(false), 2000);
        })
        .catch((err) => {
          console.error('Failed to copy text: ', err);
        });
    }
  };

  return (
    <Dialog
      open={isOpen}
      onOpenChange={onOpenChange}
      defaultOpen={false}
      modal={true}
    >
      <DialogTrigger asChild>
        <div
          className="flex cursor-pointer items-center justify-end border-t border-border p-3 hover:bg-accent/50"
          onClick={() => onOpenChange(true)}
        >
          <div className="flex items-center gap-1">
            <div className="text-subtitle text-muted-foreground">输出</div>
            <AlignJustify className="h-3.5 w-3.5 text-muted-foreground" />
          </div>
        </div>
      </DialogTrigger>
      <DialogContent
        className="sm:max-w-[900px]"
        autoFocus={false}
        onOpenAutoFocus={(e) => e.preventDefault()}
      >
        <DialogHeader>
          <DialogTitle>{name}</DialogTitle>
        </DialogHeader>

        <div className="grid grid-cols-2 gap-6 pt-4" ref={initialFocusRef} tabIndex={-1}>
          <div>
            <h3 className="mb-3 font-medium text-primary">日志</h3>
            <div className="h-[400px] overflow-y-auto rounded-lg border border-border p-3">
              {messages.length > 0 ? (
                <div className="space-y-3 p-3">
                  {messages
                    .sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime())
                    .map((msg, idx) => (
                      <div key={idx} className="border-l-2 border-primary pl-3 text-sm">
                        <div className="text-foreground">
                          {msg.ticker && <span>[{msg.ticker}] </span>}
                          {msg.message}
                        </div>
                        <div className="text-muted-foreground">
                          {formatTimeFromTimestamp(msg.timestamp)}
                        </div>
                      </div>
                    ))}
                </div>
              ) : (
                <div className="flex h-full items-center justify-center text-muted-foreground">
                  暂无日志
                </div>
              )}
            </div>
          </div>

          <div>
            <div className="mb-3 flex items-center justify-between">
              <h3 className="font-medium text-primary">分析</h3>
              <div className="flex items-center gap-2">
                {tickersWithDecisions.length > 0 && (
                  <div className="flex items-center gap-1">
                    <span className="text-xs font-medium text-muted-foreground">股票:</span>
                    <select
                      className="cursor-pointer rounded border border-border bg-background p-1 text-xs"
                      value={selectedTicker || ''}
                      onChange={(e) => setSelectedTicker(e.target.value)}
                      autoFocus={false}
                    >
                      {tickersWithDecisions.map((ticker) => (
                        <option key={ticker} value={ticker}>
                          {ticker}
                        </option>
                      ))}
                    </select>
                  </div>
                )}
              </div>
            </div>
            <div className="h-[400px] overflow-y-auto rounded-lg border border-border p-3">
              {tickersWithDecisions.length > 0 ? (
                <div className="rounded-lg p-3 text-sm leading-relaxed">
                  {selectedTicker && (
                    <div className="mb-3 flex items-center justify-between">
                      <div className="font-medium text-muted-foreground">
                        Summary for {selectedTicker}
                      </div>
                      {selectedDecision && (
                        <button
                          onClick={copyToClipboard}
                          className="flex items-center gap-1.5 rounded p-1.5 text-xs text-muted-foreground transition-colors hover:bg-accent"
                          title="Copy to clipboard"
                        >
                          <Copy className="h-3.5 w-3.5" />
                          <span className="font-medium">
                            {copySuccess ? 'Copied!' : 'Copy'}
                          </span>
                        </button>
                      )}
                    </div>
                  )}
                  {selectedDecision ? (
                    (() => {
                      const { isJson, formattedContent } = formatContent(selectedDecision);

                      if (isJson) {
                        return (
                          <div className="overflow-auto rounded-md text-xs">
                            <SyntaxHighlighter
                              language="json"
                              style={vscDarkPlus}
                              customStyle={{
                                margin: 0,
                                padding: '0.75rem',
                                fontSize: '0.875rem',
                                lineHeight: 1.5,
                                whiteSpace: 'pre-wrap',
                                wordWrap: 'break-word',
                                overflowWrap: 'break-word',
                              }}
                              showLineNumbers={false}
                              wrapLines={true}
                              wrapLongLines={true}
                            >
                              {formattedContent as string}
                            </SyntaxHighlighter>
                          </div>
                        );
                      }

                      return (formattedContent as string[]).map((paragraph, idx) => (
                        <p key={idx} className="mb-3 last:mb-0">
                          {paragraph}
                        </p>
                      ));
                    })()
                  ) : nodeStatus === 'IN_PROGRESS' ? (
                    <div className="flex h-full items-center justify-center text-muted-foreground">
                      <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                      Analysis in progress...
                    </div>
                  ) : (
                    <div className="flex h-full items-center justify-center text-muted-foreground">
                      No analysis available for {selectedTicker}
                    </div>
                  )}
                </div>
              ) : nodeStatus === 'IN_PROGRESS' ? (
                <div className="flex h-full items-center justify-center text-muted-foreground">
                  <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                  Analysis in progress...
                </div>
              ) : nodeStatus === 'COMPLETE' ? (
                <div className="flex h-full items-center justify-center text-muted-foreground">
                  Analysis completed with no results
                </div>
              ) : nodeStatus === 'ERROR' ? (
                <div className="flex h-full items-center justify-center text-muted-foreground">
                  Analysis failed
                </div>
              ) : (
                <div className="flex h-full items-center justify-center text-muted-foreground">
                  No analysis available
                </div>
              )}
            </div>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
