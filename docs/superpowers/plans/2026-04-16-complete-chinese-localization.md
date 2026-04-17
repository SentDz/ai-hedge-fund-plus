# Complete Chinese Localization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the web app into a fully Chinese experience, including visible UI copy, investor and node labels, and default model output language, without changing core behavior.

**Architecture:** Keep the change at the presentation and prompt-boundary layers. Centralize shared Chinese labels where the app already has mapping utilities, replace remaining hard-coded English and mojibake in frontend components and backend agent metadata, and inject a Simplified Chinese output instruction at the shared LLM call boundary so existing analysis flows keep working.

**Tech Stack:** React, TypeScript, Vitest, FastAPI, Python, LangGraph, LangChain

---

## File Structure

### Create

- `app/frontend/src/utils/chinese-ui.test.ts`
- `app/frontend/src/data/node-mappings.test.ts`
- `tests/test_llm_localization.py`

### Modify

- `src/utils/analysts.py`
- `src/utils/llm.py`
- `src/main.py`
- `app/backend/services/graph.py`
- `app/frontend/src/utils/chinese-ui.ts`
- `app/frontend/src/data/sidebar-components.ts`
- `app/frontend/src/data/node-mappings.ts`
- `app/frontend/src/nodes/index.ts`
- `app/frontend/src/components/layout/top-bar.tsx`
- `app/frontend/src/components/panels/search-box.tsx`
- `app/frontend/src/components/panels/bottom/bottom-panel.tsx`
- `app/frontend/src/components/panels/bottom/tabs/backtest-output.tsx`
- `app/frontend/src/components/panels/bottom/tabs/kline-tab.tsx`
- `app/frontend/src/components/panels/bottom/tabs/reasoning-content.tsx`
- `app/frontend/src/components/panels/bottom/tabs/regular-output.tsx`
- `app/frontend/src/components/panels/left/flow-actions.tsx`
- `app/frontend/src/components/panels/left/flow-context-menu.tsx`
- `app/frontend/src/components/panels/left/flow-create-dialog.tsx`
- `app/frontend/src/components/panels/left/flow-edit-dialog.tsx`
- `app/frontend/src/components/panels/left/flow-item-group.tsx`
- `app/frontend/src/components/panels/left/flow-list.tsx`
- `app/frontend/src/components/panels/right/component-actions.tsx`
- `app/frontend/src/components/panels/right/component-item-group.tsx`
- `app/frontend/src/components/panels/right/component-list.tsx`
- `app/frontend/src/components/settings/settings.tsx`
- `app/frontend/src/components/settings/api-keys.tsx`
- `app/frontend/src/components/settings/appearance.tsx`
- `app/frontend/src/components/settings/models.tsx`
- `app/frontend/src/components/settings/models/cloud.tsx`
- `app/frontend/src/components/settings/models/custom.tsx`
- `app/frontend/src/components/settings/models/ollama.tsx`
- `app/frontend/src/components/tabs/tab-bar.tsx`
- `app/frontend/src/components/tabs/flow-tab-content.tsx`
- `app/frontend/src/components/ui/llm-selector.tsx`
- `app/frontend/src/hooks/use-flow-connection.ts`
- `app/frontend/src/hooks/use-flow-management-tabs.ts`
- `app/frontend/src/hooks/use-flow-management.ts`
- `app/frontend/src/hooks/use-toast-manager.ts`
- `app/frontend/src/nodes/components/agent-node.tsx`
- `app/frontend/src/nodes/components/agent-output-dialog.tsx`
- `app/frontend/src/nodes/components/investment-report-dialog.tsx`
- `app/frontend/src/nodes/components/investment-report-node.tsx`
- `app/frontend/src/nodes/components/json-output-dialog.tsx`
- `app/frontend/src/nodes/components/json-output-node.tsx`
- `app/frontend/src/nodes/components/node-shell.tsx`
- `app/frontend/src/nodes/components/output-node-status.tsx`
- `app/frontend/src/nodes/components/portfolio-manager-node.tsx`
- `app/frontend/src/nodes/components/portfolio-start-node.tsx`
- `app/frontend/src/nodes/components/stock-analyzer-node.tsx`
- `app/frontend/src/services/api.ts`
- `app/frontend/src/services/backtest-api.ts`

## Verification Environment

- Frontend focused tests: `npm run test -- src/utils/chinese-ui.test.ts src/data/node-mappings.test.ts`
- Frontend build: `npm run build`
- Python focused tests: `& .\\.venv\\Scripts\\python.exe -m pytest tests/test_llm_localization.py -v`

### Task 1: Fix Shared Chinese Labels And Investor Metadata

**Files:**
- Modify: `src/utils/analysts.py`
- Modify: `app/frontend/src/utils/chinese-ui.ts`
- Modify: `app/frontend/src/data/sidebar-components.ts`
- Modify: `app/frontend/src/data/node-mappings.ts`
- Modify: `app/frontend/src/nodes/index.ts`
- Create: `app/frontend/src/utils/chinese-ui.test.ts`
- Create: `app/frontend/src/data/node-mappings.test.ts`

- [ ] **Step 1: Write the failing frontend tests for shared Chinese labels**

```ts
import { describe, expect, it } from 'vitest';

import { zhLabel, zhAgentName } from './chinese-ui';

describe('chinese ui labels', () => {
  it('translates shared sidebar group labels', () => {
    expect(zhLabel('Start Nodes')).toBe('起始节点');
    expect(zhLabel('Portfolio Manager')).toBe('组合经理');
  });

  it('translates well-known investor names', () => {
    expect(zhAgentName('Warren Buffett')).toBe('沃伦·巴菲特');
    expect(zhAgentName('Charlie Munger')).toBe('查理·芒格');
  });
});
```

```ts
import { describe, expect, it, vi } from 'vitest';

vi.mock('./agents', () => ({
  getAgents: vi.fn().mockResolvedValue([
    {
      key: 'warren_buffett',
      display_name: '沃伦·巴菲特',
      description: '价值投资代表人物',
      investing_style: '偏好优秀公司与长期复利',
      order: 0,
    },
  ]),
}));

import { getNodeTypeDefinition, clearNodeTypeDefinitionsCache } from './node-mappings';

describe('node mappings localization', () => {
  it('creates localized base nodes and agent nodes', async () => {
    clearNodeTypeDefinitionsCache();
    const baseNode = await getNodeTypeDefinition('组合输入');
    const agentNode = await getNodeTypeDefinition('沃伦·巴菲特');

    expect(baseNode).not.toBeNull();
    expect(agentNode).not.toBeNull();
  });
});
```

- [ ] **Step 2: Run the focused frontend tests to verify they fail**

Run: `npm run test -- src/utils/chinese-ui.test.ts src/data/node-mappings.test.ts`  
Workdir: `app/frontend`  
Expected: FAIL because the helper functions and localized component names do not exist yet

- [ ] **Step 3: Implement the shared Chinese vocabulary and wire it into agent metadata and node definitions**

```ts
// app/frontend/src/utils/chinese-ui.ts
const labelMap: Record<string, string> = {
  'Start Nodes': '起始节点',
  'Analysts': '分析师',
  'Swarms': '策略组合',
  'End Nodes': '结束节点',
  'Portfolio Input': '组合输入',
  'Stock Input': '股票输入',
  'Portfolio Manager': '组合经理',
  'Data Wizards': '数据巫师',
  'Market Mavericks': '市场奇兵',
  'Value Investors': '价值投资者',
};

const agentNameMap: Record<string, string> = {
  'Warren Buffett': '沃伦·巴菲特',
  'Charlie Munger': '查理·芒格',
  'Ben Graham': '本杰明·格雷厄姆',
};

export function zhLabel(label: string): string {
  return labelMap[label] ?? label;
}

export function zhAgentName(name: string): string {
  return agentNameMap[name] ?? name;
}
```

```python
# src/utils/analysts.py
ANALYST_CONFIG = {
    "warren_buffett": {
        "display_name": "沃伦·巴菲特",
        "description": "奥马哈先知",
        "investing_style": "通过价值投资和长期持有，寻找基本面优秀且具备竞争优势的公司。",
        ...
    },
    ...
}
```

```ts
// app/frontend/src/data/sidebar-components.ts
return [
  {
    name: '起始节点',
    items: [
      { name: '组合输入', icon: ChartPie },
      { name: '股票输入', icon: ChartLine },
    ],
  },
  ...
];
```

- [ ] **Step 4: Run the focused frontend tests to verify the shared label layer passes**

Run: `npm run test -- src/utils/chinese-ui.test.ts src/data/node-mappings.test.ts`  
Workdir: `app/frontend`  
Expected: PASS

- [ ] **Step 5: Commit the shared localization layer**

```bash
git add src/utils/analysts.py app/frontend/src/utils/chinese-ui.ts app/frontend/src/utils/chinese-ui.test.ts app/frontend/src/data/sidebar-components.ts app/frontend/src/data/node-mappings.ts app/frontend/src/data/node-mappings.test.ts app/frontend/src/nodes/index.ts
git commit -m "feat: localize shared investor and node labels"
```

### Task 2: Localize Visible Frontend Chrome, Dialogs, Tabs, And Status Copy

**Files:**
- Modify: `app/frontend/src/components/layout/top-bar.tsx`
- Modify: `app/frontend/src/components/panels/search-box.tsx`
- Modify: `app/frontend/src/components/panels/bottom/bottom-panel.tsx`
- Modify: `app/frontend/src/components/panels/bottom/tabs/backtest-output.tsx`
- Modify: `app/frontend/src/components/panels/bottom/tabs/kline-tab.tsx`
- Modify: `app/frontend/src/components/panels/bottom/tabs/reasoning-content.tsx`
- Modify: `app/frontend/src/components/panels/bottom/tabs/regular-output.tsx`
- Modify: `app/frontend/src/components/panels/left/flow-actions.tsx`
- Modify: `app/frontend/src/components/panels/left/flow-context-menu.tsx`
- Modify: `app/frontend/src/components/panels/left/flow-create-dialog.tsx`
- Modify: `app/frontend/src/components/panels/left/flow-edit-dialog.tsx`
- Modify: `app/frontend/src/components/panels/left/flow-item-group.tsx`
- Modify: `app/frontend/src/components/panels/left/flow-list.tsx`
- Modify: `app/frontend/src/components/panels/right/component-actions.tsx`
- Modify: `app/frontend/src/components/panels/right/component-item-group.tsx`
- Modify: `app/frontend/src/components/panels/right/component-list.tsx`
- Modify: `app/frontend/src/components/settings/settings.tsx`
- Modify: `app/frontend/src/components/settings/api-keys.tsx`
- Modify: `app/frontend/src/components/settings/appearance.tsx`
- Modify: `app/frontend/src/components/settings/models.tsx`
- Modify: `app/frontend/src/components/settings/models/cloud.tsx`
- Modify: `app/frontend/src/components/settings/models/custom.tsx`
- Modify: `app/frontend/src/components/settings/models/ollama.tsx`
- Modify: `app/frontend/src/components/tabs/tab-bar.tsx`
- Modify: `app/frontend/src/components/tabs/flow-tab-content.tsx`
- Modify: `app/frontend/src/components/ui/llm-selector.tsx`
- Modify: `app/frontend/src/hooks/use-toast-manager.ts`
- Modify: `app/frontend/src/nodes/components/agent-node.tsx`
- Modify: `app/frontend/src/nodes/components/agent-output-dialog.tsx`
- Modify: `app/frontend/src/nodes/components/investment-report-dialog.tsx`
- Modify: `app/frontend/src/nodes/components/investment-report-node.tsx`
- Modify: `app/frontend/src/nodes/components/json-output-dialog.tsx`
- Modify: `app/frontend/src/nodes/components/json-output-node.tsx`
- Modify: `app/frontend/src/nodes/components/node-shell.tsx`
- Modify: `app/frontend/src/nodes/components/output-node-status.tsx`
- Modify: `app/frontend/src/nodes/components/portfolio-manager-node.tsx`
- Modify: `app/frontend/src/nodes/components/portfolio-start-node.tsx`
- Modify: `app/frontend/src/nodes/components/stock-analyzer-node.tsx`

- [ ] **Step 1: Add one failing test or assertion update for any component-level localization helper you introduce**

```ts
import { describe, expect, it } from 'vitest';

import { formatNodeStatus } from '@/utils/chinese-ui';

describe('formatNodeStatus', () => {
  it('maps node statuses to Chinese labels', () => {
    expect(formatNodeStatus('IDLE')).toBe('空闲');
    expect(formatNodeStatus('IN_PROGRESS')).toBe('运行中');
    expect(formatNodeStatus('COMPLETE')).toBe('已完成');
  });
});
```

- [ ] **Step 2: Run the frontend test command to verify the new status mapping fails first**

Run: `npm run test -- src/utils/chinese-ui.test.ts`  
Workdir: `app/frontend`  
Expected: FAIL because the status formatter is not implemented yet

- [ ] **Step 3: Replace hard-coded English and mojibake with normalized Chinese copy in visible components**

```tsx
// app/frontend/src/components/layout/top-bar.tsx
<Button
  aria-label="切换左侧边栏"
  title="切换左侧边栏 (⌘B)"
>
```

```tsx
// app/frontend/src/components/settings/settings.tsx
const navigationItems = [
  { id: 'api', label: 'API 密钥', description: '管理接口密钥与鉴权信息' },
  { id: 'models', label: '模型', description: '管理本地与云端模型' },
  { id: 'theme', label: '主题', description: '调整主题和显示偏好' },
];
```

```tsx
// app/frontend/src/nodes/components/json-output-node.tsx
data: {
  name: 'JSON 输出',
  description: '查看或导出结构化分析结果',
  status: '空闲',
}
```

```ts
// app/frontend/src/utils/chinese-ui.ts
export function formatNodeStatus(status: string): string {
  const statusMap: Record<string, string> = {
    IDLE: '空闲',
    IN_PROGRESS: '运行中',
    COMPLETE: '已完成',
    ERROR: '出错',
  };
  return statusMap[status] ?? status;
}
```

- [ ] **Step 4: Run the frontend tests and production build to verify the UI layer is still healthy**

Run: `npm run test -- src/utils/chinese-ui.test.ts src/data/node-mappings.test.ts src/data/models.test.ts src/nodes/utils/agent-models.test.ts`  
Workdir: `app/frontend`  
Expected: PASS

Run: `npm run build`  
Workdir: `app/frontend`  
Expected: PASS

- [ ] **Step 5: Commit the component localization pass**

```bash
git add app/frontend/src/components app/frontend/src/hooks/use-toast-manager.ts app/frontend/src/nodes app/frontend/src/utils/chinese-ui.ts
git commit -m "feat: localize frontend chrome and node copy"
```

### Task 3: Localize Streaming Status, Flow Feedback, And User-Facing Error Messages

**Files:**
- Modify: `app/frontend/src/services/api.ts`
- Modify: `app/frontend/src/services/backtest-api.ts`
- Modify: `app/frontend/src/hooks/use-flow-connection.ts`
- Modify: `app/frontend/src/hooks/use-flow-management-tabs.ts`
- Modify: `app/frontend/src/hooks/use-flow-management.ts`

- [ ] **Step 1: Write a failing frontend assertion around localized run-status text**

```ts
import { describe, expect, it } from 'vitest';

import { formatRunMessage } from '@/utils/chinese-ui';

describe('formatRunMessage', () => {
  it('localizes common streaming status messages', () => {
    expect(formatRunMessage('Done')).toBe('已完成');
    expect(formatRunMessage('Connection error')).toBe('连接失败');
  });
});
```

- [ ] **Step 2: Run the focused frontend test to verify it fails**

Run: `npm run test -- src/utils/chinese-ui.test.ts`  
Workdir: `app/frontend`  
Expected: FAIL because run-message localization does not exist yet

- [ ] **Step 3: Normalize user-visible streaming and save/load feedback text**

```ts
// app/frontend/src/services/api.ts
nodeContext.updateAgentNode(flowId, 'output', {
  status: 'COMPLETE',
  message: '分析完成',
});
...
error: error.message || '连接失败',
```

```ts
// app/frontend/src/hooks/use-flow-management.ts
showToast({
  id: 'flow-save',
  type: 'success',
  title: '流程已保存',
  description: '当前流程状态已成功保存。',
});
```

```ts
// app/frontend/src/utils/chinese-ui.ts
export function formatRunMessage(message: string): string {
  const messageMap: Record<string, string> = {
    Done: '已完成',
    'Connection error': '连接失败',
    'Request timed out': '请求超时',
  };
  return messageMap[message] ?? message;
}
```

- [ ] **Step 4: Re-run frontend tests and build after stream-status localization**

Run: `npm run test -- src/utils/chinese-ui.test.ts src/data/node-mappings.test.ts`  
Workdir: `app/frontend`  
Expected: PASS

Run: `npm run build`  
Workdir: `app/frontend`  
Expected: PASS

- [ ] **Step 5: Commit the streaming and feedback localization**

```bash
git add app/frontend/src/services/api.ts app/frontend/src/services/backtest-api.ts app/frontend/src/hooks/use-flow-connection.ts app/frontend/src/hooks/use-flow-management.ts app/frontend/src/hooks/use-flow-management-tabs.ts app/frontend/src/utils/chinese-ui.ts
git commit -m "feat: localize streaming status and flow feedback"
```

### Task 4: Enforce Simplified Chinese Output At The Shared Prompt Boundary

**Files:**
- Create: `tests/test_llm_localization.py`
- Modify: `src/utils/llm.py`
- Modify: `src/main.py`
- Modify: `app/backend/services/graph.py`

- [ ] **Step 1: Write the failing backend test for prompt localization injection**

```python
from langchain_core.messages import HumanMessage, SystemMessage

from src.utils.llm import prepend_chinese_output_instruction


def test_prepend_chinese_output_instruction_adds_system_message():
    prompt = [HumanMessage(content="Make trading decisions based on the provided data.")]

    localized_prompt = prepend_chinese_output_instruction(prompt)

    assert isinstance(localized_prompt[0], SystemMessage)
    assert "简体中文" in localized_prompt[0].content
    assert localized_prompt[1].content == "Make trading decisions based on the provided data."
```

- [ ] **Step 2: Run the focused Python test to verify it fails**

Run: `& .\\.venv\\Scripts\\python.exe -m pytest tests/test_llm_localization.py -v`  
Workdir: `C:\\Users\\YMM\\ai-hedge-fund-plus`  
Expected: FAIL because `prepend_chinese_output_instruction` does not exist yet

- [ ] **Step 3: Add a shared Simplified Chinese instruction helper and apply it before LLM invocation**

```python
# src/utils/llm.py
from langchain_core.messages import BaseMessage, SystemMessage

CHINESE_OUTPUT_INSTRUCTION = (
    "你必须始终使用简体中文输出分析、标题、结论和说明。"
    "保留股票代码、模型名称、JSON 键和值枚举等必要的技术标识。"
    "除非输入本身要求保留英文，否则不要输出英文段落。"
)


def prepend_chinese_output_instruction(prompt):
    if isinstance(prompt, list):
        return [SystemMessage(content=CHINESE_OUTPUT_INSTRUCTION), *prompt]
    if hasattr(prompt, "messages"):
        return [SystemMessage(content=CHINESE_OUTPUT_INSTRUCTION), *prompt.messages]
    return prompt


def call_llm(...):
    ...
    localized_prompt = prepend_chinese_output_instruction(prompt)
    result = llm.invoke(localized_prompt)
```

```python
# app/backend/services/graph.py / src/main.py
HumanMessage(
    content="请基于提供的数据做出交易决策，并使用简体中文输出。",
)
```

- [ ] **Step 4: Run the focused Python test and the frontend build to verify the prompt-boundary change is safe**

Run: `& .\\.venv\\Scripts\\python.exe -m pytest tests/test_llm_localization.py -v`  
Workdir: `C:\\Users\\YMM\\ai-hedge-fund-plus`  
Expected: PASS

Run: `npm run build`  
Workdir: `app/frontend`  
Expected: PASS

- [ ] **Step 5: Commit the Chinese-output constraint**

```bash
git add src/utils/llm.py src/main.py app/backend/services/graph.py tests/test_llm_localization.py
git commit -m "feat: enforce simplified Chinese model output"
```

### Task 5: Run Final Verification Across Localization Touchpoints

**Files:**
- Verify all files changed in Tasks 1-4

- [ ] **Step 1: Run the focused frontend and backend verification suite**

Run: `npm run test -- src/utils/chinese-ui.test.ts src/data/node-mappings.test.ts src/data/models.test.ts src/nodes/utils/agent-models.test.ts`  
Workdir: `app/frontend`  
Expected: PASS

Run: `npm run build`  
Workdir: `app/frontend`  
Expected: PASS

Run: `& .\\.venv\\Scripts\\python.exe -m pytest tests/test_llm_localization.py -v`  
Workdir: `C:\\Users\\YMM\\ai-hedge-fund-plus`  
Expected: PASS

- [ ] **Step 2: Manually spot-check the running app**

Run: `try { (Invoke-WebRequest -UseBasicParsing http://127.0.0.1:5173 -TimeoutSec 5).StatusCode } catch { Write-Output $_.Exception.Message; exit 1 }`  
Workdir: `C:\\Users\\YMM\\ai-hedge-fund-plus`  
Expected: `200`

Run: `try { (Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/docs -TimeoutSec 5).StatusCode } catch { Write-Output $_.Exception.Message; exit 1 }`  
Workdir: `C:\\Users\\YMM\\ai-hedge-fund-plus`  
Expected: `200`

- [ ] **Step 3: Commit the verification pass**

```bash
git add app/frontend/src tests/test_llm_localization.py
git commit -m "test: verify complete Chinese localization flow"
```

## Self-Review

- Spec coverage:
  frontend fixed copy is covered by Tasks 1-3, investor/domain translation is covered by Task 1, mojibake cleanup is covered by Tasks 1-3, and the Simplified Chinese model output constraint is covered by Task 4.
- Placeholder scan:
  no placeholder markers or abstract “add tests later” steps remain.
- Type consistency:
  the shared helper names `zhLabel`, `zhAgentName`, `formatNodeStatus`, `formatRunMessage`, and `prepend_chinese_output_instruction` are referenced consistently across tasks.

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-04-16-complete-chinese-localization.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
