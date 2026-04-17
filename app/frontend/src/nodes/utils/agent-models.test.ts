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

  it('reuses persisted selected models before the node context hydrates', () => {
    const customModel: LanguageModel = {
      id: 11,
      display_name: 'niu-gpt-5.4',
      model_name: 'gpt-5.4',
      provider: 'OpenAI Compatible',
      source_type: 'custom',
      endpoint_id: 1,
      endpoint_name: '智牛',
      supports_json_mode: true,
    };
    const defaultModel: LanguageModel = {
      display_name: 'GPT-4.1',
      model_name: 'gpt-4.1',
      provider: 'OpenAI',
    };

    expect(
      buildAgentModelPayloads(
        ['aswath_damodaran_slcmhy', 'portfolio_manager_mj2zte'],
        {},
        defaultModel,
        new Map([
          ['aswath_damodaran_slcmhy', { selectedModel: customModel }],
          ['portfolio_manager_mj2zte', { selectedModel: customModel }],
        ]),
      )
    ).toEqual([
      {
        agent_id: 'aswath_damodaran_slcmhy',
        model_id: 11,
        model_name: 'gpt-5.4',
        model_provider: undefined,
      },
      {
        agent_id: 'portfolio_manager_mj2zte',
        model_id: 11,
        model_name: 'gpt-5.4',
        model_provider: undefined,
      },
    ]);
  });
});
