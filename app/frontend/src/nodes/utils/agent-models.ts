import type { LanguageModel } from '@/data/models';

type AgentModelPayload = {
  agent_id: string;
  model_id: number | undefined;
  model_name: string;
  model_provider: string | undefined;
};

type PersistedNodeStates =
  | Map<string, Record<string, unknown>>
  | Record<string, Record<string, unknown>>;

function hasOwnModelSelection(
  selectedModels: Record<string, LanguageModel | null>,
  agentId: string
): boolean {
  return Object.prototype.hasOwnProperty.call(selectedModels, agentId);
}

function getPersistedSelectedModel(
  agentId: string,
  persistedNodeStates?: PersistedNodeStates
): { found: boolean; model: LanguageModel | null } {
  if (!persistedNodeStates) {
    return { found: false, model: null };
  }

  const nodeState = persistedNodeStates instanceof Map
    ? persistedNodeStates.get(agentId)
    : persistedNodeStates[agentId];

  if (!nodeState || !Object.prototype.hasOwnProperty.call(nodeState, 'selectedModel')) {
    return { found: false, model: null };
  }

  return {
    found: true,
    model: (nodeState.selectedModel as LanguageModel | null) ?? null,
  };
}

export function buildAgentModelPayloads(
  agentIds: string[],
  selectedModels: Record<string, LanguageModel | null>,
  defaultModel: LanguageModel | null,
  persistedNodeStates?: PersistedNodeStates
): AgentModelPayload[] {
  return agentIds.flatMap((agentId) => {
    const persistedSelection = getPersistedSelectedModel(agentId, persistedNodeStates);
    const resolvedSelection = hasOwnModelSelection(selectedModels, agentId)
      ? selectedModels[agentId]
      : persistedSelection.found
      ? persistedSelection.model
      : defaultModel;
    const model = resolvedSelection ?? defaultModel;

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
