import { api } from '@/services/api';

export interface LanguageModel {
  id?: number;
  display_name: string;
  model_name: string;
  provider: string;
  source_type?: 'builtin' | 'ollama' | 'custom';
  endpoint_id?: number;
  endpoint_name?: string;
  supports_json_mode?: boolean;
}

// Cache for models to avoid repeated API calls
let languageModels: LanguageModel[] | null = null;

export const getLanguageModelKey = (model: LanguageModel | null | undefined): string => {
  if (!model) return '';
  if (model.id !== undefined && model.id !== null) {
    return `custom:${model.id}`;
  }
  return `builtin:${model.provider}:${model.model_name}`;
};

/**
 * Get the list of models from the backend API
 * Uses caching to avoid repeated API calls
 */
export const getModels = async (): Promise<LanguageModel[]> => {
  if (languageModels) {
    return languageModels;
  }
  
  try {
    languageModels = await api.getLanguageModels();
    return languageModels;
  } catch (error) {
    console.error('Failed to fetch models:', error);
    throw error; // Let the calling component handle the error
  }
};

export const invalidateModelsCache = (): void => {
  languageModels = null;
};

/**
 * Get the default model from the models list.
 * Prefer custom endpoint models so "Auto" follows the user's configured provider.
 */
export const getDefaultModel = async (): Promise<LanguageModel | null> => {
  try {
    const models = await getModels();
    return (
      models.find(model => model.source_type === 'custom') ||
      models.find(model => model.model_name === 'gpt-4.1') ||
      models[0] ||
      null
    );
  } catch (error) {
    console.error('Failed to get default model:', error);
    return null;
  }
};
