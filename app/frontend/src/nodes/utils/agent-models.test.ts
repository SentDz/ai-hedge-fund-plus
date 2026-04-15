import { describe, expect, it } from 'vitest';

import type { LanguageModel } from '@/data/models';
import { buildAgentModelPayloads } from './agent-models';

describe('buildAgentModelPayloads', () => {
  it('uses the fallback default model when an agent stays on auto', () => {
    const defaultModel: LanguageModel = {
      id: 7,
      display_name: 'Qwen 3 32B',
      model_name: 'qwen/qwen3-32b',
      provider: 'OpenAI Compatible',
      source_type: 'custom',
      endpoint_id: 3,
      endpoint_name: 'LiteLLM',
    };

    expect(
      buildAgentModelPayloads(['news', 'risk'], { news: null }, defaultModel)
    ).toEqual([
      {
        agent_id: 'news',
        model_id: 7,
        model_name: 'qwen/qwen3-32b',
        model_provider: undefined,
      },
      {
        agent_id: 'risk',
        model_id: 7,
        model_name: 'qwen/qwen3-32b',
        model_provider: undefined,
      },
    ]);
  });
});
