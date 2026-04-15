import { useEffect, useMemo, useState } from 'react';
import { Plus, Pencil, Trash2, PlugZap, RefreshCw } from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Checkbox } from '@/components/ui/checkbox';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { invalidateModelsCache } from '@/data/models';
import { customModelsApi, type CustomModel, type CustomModelEndpoint } from '@/services/custom-models-api';

type EndpointFormState = {
  name: string;
  provider_label: string;
  base_url: string;
  api_key: string;
  description: string;
  headersText: string;
  is_active: boolean;
};

type ModelFormState = {
  display_name: string;
  model_name: string;
  supports_json_mode: boolean;
  is_active: boolean;
};

const defaultEndpointForm = (): EndpointFormState => ({
  name: '',
  provider_label: 'OpenAI Compatible',
  base_url: '',
  api_key: '',
  description: '',
  headersText: '{}',
  is_active: true,
});

const defaultModelForm = (): ModelFormState => ({
  display_name: '',
  model_name: '',
  supports_json_mode: true,
  is_active: true,
});

export function CustomModelsSettings() {
  const [endpoints, setEndpoints] = useState<CustomModelEndpoint[]>([]);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<Record<number, string>>({});

  const [endpointDialogOpen, setEndpointDialogOpen] = useState(false);
  const [editingEndpoint, setEditingEndpoint] = useState<CustomModelEndpoint | null>(null);
  const [endpointForm, setEndpointForm] = useState<EndpointFormState>(defaultEndpointForm());

  const [modelDialogOpen, setModelDialogOpen] = useState(false);
  const [selectedEndpointId, setSelectedEndpointId] = useState<number | null>(null);
  const [editingModel, setEditingModel] = useState<CustomModel | null>(null);
  const [modelForm, setModelForm] = useState<ModelFormState>(defaultModelForm());

  const endpointNameMap = useMemo(
    () => Object.fromEntries(endpoints.map(endpoint => [endpoint.id, endpoint.name])),
    [endpoints]
  );

  const loadEndpoints = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await customModelsApi.getEndpoints(true);
      setEndpoints(data);
    } catch (err) {
      console.error('Failed to load custom model endpoints:', err);
      setError('加载自定义模型配置失败。');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadEndpoints();
  }, []);

  const resetEndpointDialog = () => {
    setEditingEndpoint(null);
    setEndpointForm(defaultEndpointForm());
    setEndpointDialogOpen(false);
  };

  const resetModelDialog = () => {
    setEditingModel(null);
    setSelectedEndpointId(null);
    setModelForm(defaultModelForm());
    setModelDialogOpen(false);
  };

  const openCreateEndpointDialog = () => {
    setEditingEndpoint(null);
    setEndpointForm(defaultEndpointForm());
    setEndpointDialogOpen(true);
  };

  const openEditEndpointDialog = (endpoint: CustomModelEndpoint) => {
    setEditingEndpoint(endpoint);
    setEndpointForm({
      name: endpoint.name,
      provider_label: endpoint.provider_label,
      base_url: endpoint.base_url,
      api_key: endpoint.api_key || '',
      description: endpoint.description || '',
      headersText: JSON.stringify(endpoint.headers || {}, null, 2),
      is_active: endpoint.is_active,
    });
    setEndpointDialogOpen(true);
  };

  const openCreateModelDialog = (endpointId: number) => {
    setSelectedEndpointId(endpointId);
    setEditingModel(null);
    setModelForm(defaultModelForm());
    setModelDialogOpen(true);
  };

  const openEditModelDialog = (model: CustomModel) => {
    setSelectedEndpointId(model.endpoint_id);
    setEditingModel(model);
    setModelForm({
      display_name: model.display_name,
      model_name: model.model_name,
      supports_json_mode: model.supports_json_mode,
      is_active: model.is_active,
    });
    setModelDialogOpen(true);
  };

  const parseHeaders = (headersText: string): Record<string, string> | undefined => {
    const trimmed = headersText.trim();
    if (!trimmed) return undefined;
    const parsed = JSON.parse(trimmed);
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      throw new Error('Headers 必须是 JSON 对象。');
    }
    return Object.fromEntries(
      Object.entries(parsed).map(([key, value]) => [String(key), String(value)])
    );
  };

  const submitEndpoint = async () => {
    setSubmitting(true);
    setError(null);
    try {
      const headers = parseHeaders(endpointForm.headersText);
      const payload = {
        name: endpointForm.name.trim(),
        provider_label: endpointForm.provider_label.trim() || 'OpenAI Compatible',
        base_url: endpointForm.base_url.trim(),
        api_key: endpointForm.api_key.trim() || undefined,
        description: endpointForm.description.trim() || undefined,
        headers,
        is_active: endpointForm.is_active,
      };

      if (editingEndpoint) {
        await customModelsApi.updateEndpoint(editingEndpoint.id, payload);
      } else {
        await customModelsApi.createEndpoint(payload);
      }

      invalidateModelsCache();
      await loadEndpoints();
      resetEndpointDialog();
    } catch (err) {
      console.error('Failed to save custom model endpoint:', err);
      setError(err instanceof Error ? err.message : '保存端点失败。');
    } finally {
      setSubmitting(false);
    }
  };

  const submitModel = async () => {
    if (!selectedEndpointId) {
      setError('请选择模型所属端点。');
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      const payload = {
        display_name: modelForm.display_name.trim(),
        model_name: modelForm.model_name.trim(),
        supports_json_mode: modelForm.supports_json_mode,
        is_active: modelForm.is_active,
      };

      if (editingModel) {
        await customModelsApi.updateModel(editingModel.id, payload);
      } else {
        await customModelsApi.createModel(selectedEndpointId, payload);
      }

      invalidateModelsCache();
      await loadEndpoints();
      resetModelDialog();
    } catch (err) {
      console.error('Failed to save custom model:', err);
      setError(err instanceof Error ? err.message : '保存模型失败。');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteEndpoint = async (endpoint: CustomModelEndpoint) => {
    if (!window.confirm(`确定要删除端点“${endpoint.name}”及其所有模型吗？`)) {
      return;
    }

    try {
      await customModelsApi.deleteEndpoint(endpoint.id);
      invalidateModelsCache();
      await loadEndpoints();
    } catch (err) {
      console.error('Failed to delete custom model endpoint:', err);
      setError('删除端点失败。');
    }
  };

  const handleDeleteModel = async (model: CustomModel) => {
    if (!window.confirm(`确定要删除模型“${model.display_name}”吗？`)) {
      return;
    }

    try {
      await customModelsApi.deleteModel(model.id);
      invalidateModelsCache();
      await loadEndpoints();
    } catch (err) {
      console.error('Failed to delete custom model:', err);
      setError('删除模型失败。');
    }
  };

  const handleTestEndpoint = async (endpoint: CustomModelEndpoint) => {
    setTestResults(prev => ({ ...prev, [endpoint.id]: '测试中...' }));
    try {
      const firstActiveModel = endpoint.models.find(model => model.is_active);
      const result = await customModelsApi.testEndpoint(endpoint.id, firstActiveModel?.model_name);
      setTestResults(prev => ({
        ...prev,
        [endpoint.id]: `${result.success ? '成功' : '失败'}：${result.message}`,
      }));
    } catch (err) {
      console.error('Failed to test custom model endpoint:', err);
      setTestResults(prev => ({
        ...prev,
        [endpoint.id]: `失败：${err instanceof Error ? err.message : '测试失败'}`,
      }));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-primary mb-2">自定义模型</h2>
          <p className="text-sm text-muted-foreground">
            管理兼容 OpenAI API 的自定义网关和模型，例如 LiteLLM、OneAPI、vLLM、LM Studio 等。
          </p>
        </div>
        <Button onClick={openCreateEndpointDialog} className="flex items-center gap-2">
          <Plus className="h-4 w-4" />
          新增端点
        </Button>
      </div>

      {error && (
        <Card className="bg-red-500/5 border-red-500/20">
          <CardContent className="p-4 text-sm text-red-500">{error}</CardContent>
        </Card>
      )}

      {loading ? (
        <div className="text-sm text-muted-foreground">正在加载自定义模型配置...</div>
      ) : endpoints.length === 0 ? (
        <Card className="bg-panel border-gray-700 dark:border-gray-700">
          <CardContent className="p-6 text-sm text-muted-foreground">
            暂无自定义端点。先新增一个 OpenAI-compatible 端点，再在其下配置模型。
          </CardContent>
        </Card>
      ) : (
        endpoints.map(endpoint => (
          <Card key={endpoint.id} className="bg-panel border-gray-700 dark:border-gray-700">
            <CardHeader>
              <div className="flex items-start justify-between gap-4">
                <div>
                  <CardTitle className="text-lg">
                    {endpoint.name}
                    <span className="ml-2 text-sm font-normal text-muted-foreground">
                      {endpoint.provider_label}
                    </span>
                  </CardTitle>
                  <div className="mt-1 text-sm text-muted-foreground">{endpoint.base_url}</div>
                  {endpoint.description && (
                    <div className="mt-2 text-sm text-muted-foreground">{endpoint.description}</div>
                  )}
                  <div className="mt-2 text-xs text-muted-foreground">
                    状态：{endpoint.is_active ? '启用' : '停用'}
                  </div>
                  {testResults[endpoint.id] && (
                    <div className="mt-2 text-xs text-muted-foreground">{testResults[endpoint.id]}</div>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <Button variant="outline" size="sm" onClick={() => handleTestEndpoint(endpoint)}>
                    <PlugZap className="h-4 w-4 mr-1" />
                    测试连接
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => openCreateModelDialog(endpoint.id)}>
                    <Plus className="h-4 w-4 mr-1" />
                    新增模型
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => openEditEndpointDialog(endpoint)}>
                    <Pencil className="h-4 w-4 mr-1" />
                    编辑
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => handleDeleteEndpoint(endpoint)}>
                    <Trash2 className="h-4 w-4 mr-1" />
                    删除
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              {endpoint.models.length === 0 ? (
                <div className="text-sm text-muted-foreground">当前端点下还没有配置模型。</div>
              ) : (
                endpoint.models.map(model => (
                  <div
                    key={model.id}
                    className="flex items-center justify-between gap-4 rounded-md border border-border px-3 py-3"
                  >
                    <div>
                      <div className="text-sm font-medium text-primary">{model.display_name}</div>
                      <div className="text-xs text-muted-foreground">{model.model_name}</div>
                      <div className="mt-1 text-xs text-muted-foreground">
                        JSON 模式：{model.supports_json_mode ? '支持' : '不支持'}，状态：{model.is_active ? '启用' : '停用'}
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Button variant="outline" size="sm" onClick={() => openEditModelDialog(model)}>
                        <Pencil className="h-4 w-4 mr-1" />
                        编辑
                      </Button>
                      <Button variant="outline" size="sm" onClick={() => handleDeleteModel(model)}>
                        <Trash2 className="h-4 w-4 mr-1" />
                        删除
                      </Button>
                    </div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        ))
      )}

      <Dialog open={endpointDialogOpen} onOpenChange={open => (!open ? resetEndpointDialog() : setEndpointDialogOpen(true))}>
        <DialogContent className="sm:max-w-2xl">
          <DialogHeader>
            <DialogTitle>{editingEndpoint ? '编辑端点' : '新增端点'}</DialogTitle>
            <DialogDescription>配置一个兼容 OpenAI API 的模型服务端点。</DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-2">
            <Input
              placeholder="端点名称"
              value={endpointForm.name}
              onChange={e => setEndpointForm(prev => ({ ...prev, name: e.target.value }))}
            />
            <Input
              placeholder="展示提供商名称，例如 LiteLLM"
              value={endpointForm.provider_label}
              onChange={e => setEndpointForm(prev => ({ ...prev, provider_label: e.target.value }))}
            />
            <Input
              placeholder="Base URL，例如 http://localhost:4000/v1"
              value={endpointForm.base_url}
              onChange={e => setEndpointForm(prev => ({ ...prev, base_url: e.target.value }))}
            />
            <Input
              placeholder="API Key（可选）"
              value={endpointForm.api_key}
              onChange={e => setEndpointForm(prev => ({ ...prev, api_key: e.target.value }))}
            />
            <Input
              placeholder="描述（可选）"
              value={endpointForm.description}
              onChange={e => setEndpointForm(prev => ({ ...prev, description: e.target.value }))}
            />
            <div className="space-y-2">
              <div className="text-sm font-medium">额外请求头（JSON，可选）</div>
              <textarea
                className="min-h-[140px] w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm"
                value={endpointForm.headersText}
                onChange={e => setEndpointForm(prev => ({ ...prev, headersText: e.target.value }))}
              />
            </div>
            <div className="flex items-center gap-2">
              <Checkbox
                id="endpoint-active"
                checked={endpointForm.is_active}
                onCheckedChange={checked => setEndpointForm(prev => ({ ...prev, is_active: Boolean(checked) }))}
              />
              <label htmlFor="endpoint-active" className="text-sm text-primary cursor-pointer">
                启用该端点
              </label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={resetEndpointDialog}>取消</Button>
            <Button
              onClick={submitEndpoint}
              disabled={submitting || !endpointForm.name.trim() || !endpointForm.base_url.trim()}
            >
              {submitting ? <RefreshCw className="h-4 w-4 animate-spin" /> : null}
              {editingEndpoint ? '保存端点' : '创建端点'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={modelDialogOpen} onOpenChange={open => (!open ? resetModelDialog() : setModelDialogOpen(true))}>
        <DialogContent className="sm:max-w-xl">
          <DialogHeader>
            <DialogTitle>{editingModel ? '编辑模型' : '新增模型'}</DialogTitle>
            <DialogDescription>
              当前端点：{selectedEndpointId ? endpointNameMap[selectedEndpointId] : '未选择'}
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-2">
            <Input
              placeholder="模型显示名称"
              value={modelForm.display_name}
              onChange={e => setModelForm(prev => ({ ...prev, display_name: e.target.value }))}
            />
            <Input
              placeholder="模型名称，例如 gpt-4o-mini 或 qwen/qwen3-32b"
              value={modelForm.model_name}
              onChange={e => setModelForm(prev => ({ ...prev, model_name: e.target.value }))}
            />
            <div className="flex items-center gap-2">
              <Checkbox
                id="model-json-mode"
                checked={modelForm.supports_json_mode}
                onCheckedChange={checked => setModelForm(prev => ({ ...prev, supports_json_mode: Boolean(checked) }))}
              />
              <label htmlFor="model-json-mode" className="text-sm text-primary cursor-pointer">
                支持 JSON 模式
              </label>
            </div>
            <div className="flex items-center gap-2">
              <Checkbox
                id="model-active"
                checked={modelForm.is_active}
                onCheckedChange={checked => setModelForm(prev => ({ ...prev, is_active: Boolean(checked) }))}
              />
              <label htmlFor="model-active" className="text-sm text-primary cursor-pointer">
                启用该模型
              </label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={resetModelDialog}>取消</Button>
            <Button
              onClick={submitModel}
              disabled={submitting || !modelForm.display_name.trim() || !modelForm.model_name.trim()}
            >
              {submitting ? <RefreshCw className="h-4 w-4 animate-spin" /> : null}
              {editingModel ? '保存模型' : '创建模型'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
