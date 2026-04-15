import type { LanguageModel } from '@/data/models';

type AgentModelPayload = {
  agent_id: string;
  model_id: number | undefined;
  model_name: string;
  model_provider: string | undefined;
};

export function buildAgentModelPayloads(
  agentIds: string[],
  selectedModels: Record<string, LanguageModel | null>,
  defaultModel: LanguageModel | null
): AgentModelPayload[] {
  return agentIds.flatMap((agentId) => {
    const model = selectedModels[agentId] ?? defaultModel;
    if (!model) {
      return [];
    }

    return [{
      agent_id: agentId,
      model_id: model.id,
      model_name: model.model_name,
      model_provider: model.source_type === 'custom' ? undefined : model.provider,
    }];
  });
}
