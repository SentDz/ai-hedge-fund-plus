import { beforeEach, describe, expect, it, vi } from 'vitest';

import { api } from '@/services/api';
import { getDefaultModel, invalidateModelsCache, type LanguageModel } from './models';

vi.mock('@/services/api', () => ({
  api: {
    getLanguageModels: vi.fn(),
  },
}));

const mockedGetLanguageModels = vi.mocked(api.getLanguageModels);

describe('getDefaultModel', () => {
  beforeEach(() => {
    invalidateModelsCache();
    mockedGetLanguageModels.mockReset();
  });

  it('prefers an active custom model over builtin defaults', async () => {
    const models: LanguageModel[] = [
      {
        display_name: 'GPT-4.1',
        model_name: 'gpt-4.1',
        provider: 'OpenAI',
        source_type: 'builtin',
      },
      {
        id: 7,
        display_name: 'Qwen 3 32B',
        model_name: 'qwen/qwen3-32b',
        provider: 'OpenAI Compatible',
        source_type: 'custom',
        endpoint_id: 3,
        endpoint_name: 'LiteLLM',
      },
    ];

    mockedGetLanguageModels.mockResolvedValue(models);

    await expect(getDefaultModel()).resolves.toEqual(models[1]);
  });
});
