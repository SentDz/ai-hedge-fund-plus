import { useLayoutContext } from '@/contexts/layout-context';
import { useResizable } from '@/hooks/use-resizable';
import { cn } from '@/lib/utils';
import { CandlestickChart, FileText, X } from 'lucide-react';
import { ReactNode, useEffect } from 'react';
import { Button } from '../../ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../ui/tabs';
import { KlineTab, OutputTab } from './tabs';

interface BottomPanelProps {
  children?: ReactNode;
  isCollapsed: boolean;
  onCollapse: () => void;
  onExpand: () => void;
  onToggleCollapse: () => void;
  onHeightChange?: (height: number) => void;
}

export function BottomPanel({
  isCollapsed,
  onToggleCollapse,
  onHeightChange,
}: BottomPanelProps) {
  const { currentBottomTab, setBottomPanelTab } = useLayoutContext();

  const { height, isDragging, elementRef, startResize } = useResizable({
    defaultHeight: 300,
    minHeight: 200,
    maxHeight: window.innerHeight,
    side: 'bottom',
  });

  useEffect(() => {
    onHeightChange?.(height);
  }, [height, onHeightChange]);

  if (isCollapsed) {
    return null;
  }

  return (
    <div
      ref={elementRef}
      className={cn(
        'bg-panel relative flex flex-col border-t',
        isDragging ? 'select-none' : '',
      )}
      style={{
        height: `${height}px`,
      }}
    >
      {!isDragging && (
        <div
          className="absolute top-0 left-0 right-0 z-10 h-1 cursor-ns-resize transition-all duration-150 hover-bg"
          onMouseDown={startResize}
        />
      )}

      <div className="flex items-center justify-between border-b px-4 py-2">
        <Tabs value={currentBottomTab} onValueChange={setBottomPanelTab} className="flex-1">
          <div className="flex items-center justify-between">
            <TabsList className="h-auto border-none bg-transparent p-0">
              <TabsTrigger
                value="output"
                className="flex items-center gap-2 px-3 py-1.5 text-sm text-muted-foreground data-[state=active]:active-item"
              >
                <FileText size={14} />
                杈撳嚭
              </TabsTrigger>
              <TabsTrigger
                value="kline"
                className="flex items-center gap-2 px-3 py-1.5 text-sm text-muted-foreground data-[state=active]:active-item"
              >
                <CandlestickChart size={14} />
                K 绾
              </TabsTrigger>
            </TabsList>

            <Button
              variant="ghost"
              size="icon"
              onClick={onToggleCollapse}
              className="h-6 w-6 text-primary hover-bg"
              aria-label="鍏抽棴闈㈡澘"
            >
              <X size={14} />
            </Button>
          </div>
        </Tabs>
      </div>

      <div className="flex-1 min-h-0 overflow-hidden">
        <Tabs value={currentBottomTab} className="h-full">
          <TabsContent value="output" className="m-0 h-full p-4">
            <OutputTab className="h-full" />
          </TabsContent>
          <TabsContent value="kline" className="m-0 h-full p-4">
            <KlineTab className="h-full" />
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
