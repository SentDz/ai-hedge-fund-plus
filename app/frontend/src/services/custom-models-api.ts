const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export interface CustomModel {
  id: number;
  endpoint_id: number;
  endpoint_name: string;
  display_name: string;
  model_name: string;
  provider: string;
  source_type: 'custom';
  supports_json_mode: boolean;
  is_active: boolean;
  created_at: string;
  updated_at?: string;
}

export interface CustomModelEndpoint {
  id: number;
  name: string;
  provider_label: string;
  base_url: string;
  api_key?: string | null;
  description?: string | null;
  headers?: Record<string, string> | null;
  is_active: boolean;
  created_at: string;
  updated_at?: string;
  models: CustomModel[];
}

export interface CustomModelEndpointCreateRequest {
  name: string;
  provider_label?: string;
  base_url: string;
  api_key?: string;
  description?: string;
  headers?: Record<string, string>;
  is_active: boolean;
}

export interface CustomModelEndpointUpdateRequest {
  name?: string;
  provider_label?: string;
  base_url?: string;
  api_key?: string;
  description?: string;
  headers?: Record<string, string>;
  is_active?: boolean;
}

export interface CustomModelCreateRequest {
  display_name: string;
  model_name: string;
  supports_json_mode: boolean;
  is_active: boolean;
}

export interface CustomModelUpdateRequest {
  display_name?: string;
  model_name?: string;
  supports_json_mode?: boolean;
  is_active?: boolean;
}

export interface EndpointTestResponse {
  success: boolean;
  message: string;
  available_models?: string[];
}

class CustomModelsApiService {
  private baseUrl = `${API_BASE_URL}/custom-models`;

  async getEndpoints(includeInactive = true): Promise<CustomModelEndpoint[]> {
    const response = await fetch(`${this.baseUrl}/endpoints?include_inactive=${includeInactive ? 'true' : 'false'}`);
    if (!response.ok) {
      throw new Error(`Failed to fetch custom model endpoints: ${response.statusText}`);
    }
    return response.json();
  }

  async createEndpoint(payload: CustomModelEndpointCreateRequest): Promise<CustomModelEndpoint> {
    const response = await fetch(`${this.baseUrl}/endpoints`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      throw new Error(`Failed to create endpoint: ${response.statusText}`);
    }
    return response.json();
  }

  async updateEndpoint(endpointId: number, payload: CustomModelEndpointUpdateRequest): Promise<CustomModelEndpoint> {
    const response = await fetch(`${this.baseUrl}/endpoints/${endpointId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      throw new Error(`Failed to update endpoint: ${response.statusText}`);
    }
    return response.json();
  }

  async deleteEndpoint(endpointId: number): Promise<void> {
    const response = await fetch(`${this.baseUrl}/endpoints/${endpointId}`, { method: 'DELETE' });
    if (!response.ok) {
      throw new Error(`Failed to delete endpoint: ${response.statusText}`);
    }
  }

  async testEndpoint(endpointId: number, modelName?: string): Promise<EndpointTestResponse> {
    const response = await fetch(`${this.baseUrl}/endpoints/${endpointId}/test`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model_name: modelName || null }),
    });
    if (!response.ok) {
      throw new Error(`Failed to test endpoint: ${response.statusText}`);
    }
    return response.json();
  }

  async createModel(endpointId: number, payload: CustomModelCreateRequest): Promise<CustomModel> {
    const response = await fetch(`${this.baseUrl}/endpoints/${endpointId}/models`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      throw new Error(`Failed to create custom model: ${response.statusText}`);
    }
    return response.json();
  }

  async updateModel(modelId: number, payload: CustomModelUpdateRequest): Promise<CustomModel> {
    const response = await fetch(`${this.baseUrl}/models/${modelId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      throw new Error(`Failed to update custom model: ${response.statusText}`);
    }
    return response.json();
  }

  async deleteModel(modelId: number): Promise<void> {
    const response = await fetch(`${this.baseUrl}/models/${modelId}`, { method: 'DELETE' });
    if (!response.ok) {
      throw new Error(`Failed to delete custom model: ${response.statusText}`);
    }
  }
}

export const customModelsApi = new CustomModelsApiService();
