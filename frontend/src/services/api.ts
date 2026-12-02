import axios from 'axios';
import type {
  AnomalyItem,
  Building,
  DatasetMeta,
  EquipmentItem,
  OverviewResponse,
  RecommendationItem,
  ReportItem,
} from '../types/api';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 60000,
});

export function extractErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const status = err.response?.status;
    const detail = err.response?.data?.detail;
    if (status && status >= 500) {
      return 'Unable to retrieve or process building analytics right now. Please try again.';
    }
    if (typeof detail === 'string') return detail;
    if (detail && typeof detail === 'object') {
      const msg = (detail as { message?: string; errors?: string[] }).message;
      const errs = (detail as { errors?: string[] }).errors;
      if (errs?.length) return `${msg || 'Validation issue'}: ${errs.join('; ')}`;
      if (msg) return msg;
    }
    if (!err.response) {
      return 'Unable to reach the analytics server. Verify that the backend service is running.';
    }
    return 'Request could not be completed. Verify your inputs and try again.';
  }
  if (err instanceof Error) return err.message;
  return 'An unexpected error occurred. Please try again.';
}

export const systemService = {
  health: async (): Promise<{ status: string; service: string; version: string }> =>
    (await api.get('/health', { timeout: 5000 })).data,
};

export const buildingService = {
  list: async (): Promise<Building[]> => (await api.get('/buildings')).data,
  create: async (payload: Partial<Building>): Promise<Building> => (await api.post('/buildings', payload)).data,
  update: async (id: number, payload: Partial<Building>): Promise<Building> =>
    (await api.put(`/buildings/${id}`, payload)).data,
  listEquipment: async (buildingId: number): Promise<EquipmentItem[]> =>
    (await api.get('/equipment', { params: { building_id: buildingId } })).data,
  addEquipment: async (payload: Partial<EquipmentItem>): Promise<EquipmentItem> =>
    (await api.post('/equipment', payload)).data,
};

export const analyticsService = {
  overview: async (buildingId: number, startDate?: string, endDate?: string): Promise<OverviewResponse> =>
    (
      await api.get('/analytics/overview', {
        params: {
          building_id: buildingId,
          start_date: startDate || undefined,
          end_date: endDate || undefined,
        },
      })
    ).data,
  electricity: async (
    buildingId: number,
    granularity: 'hourly' | 'daily' | 'weekly' | 'monthly',
    startDate?: string,
    endDate?: string,
  ) =>
    (
      await api.get('/analytics/electricity', {
        params: {
          building_id: buildingId,
          granularity,
          start_date: startDate || undefined,
          end_date: endDate || undefined,
        },
      })
    ).data,
  water: async (buildingId: number, startDate?: string, endDate?: string) =>
    (
      await api.get('/analytics/water', {
        params: {
          building_id: buildingId,
          start_date: startDate || undefined,
          end_date: endDate || undefined,
        },
      })
    ).data,
  equipment: async (buildingId: number, startDate?: string, endDate?: string) =>
    (
      await api.get('/analytics/equipment', {
        params: {
          building_id: buildingId,
          start_date: startDate || undefined,
          end_date: endDate || undefined,
        },
      })
    ).data,
};

export const datasetService = {
  list: async (buildingId: number): Promise<DatasetMeta[]> =>
    (await api.get('/datasets', { params: { building_id: buildingId } })).data,
  preview: async (datasetId: number, limit = 50, offset = 0) =>
    (await api.get(`/datasets/${datasetId}/preview`, { params: { limit, offset } })).data,
  generateSynthetic: async (buildingId: number, days = 90, seed = 42, name?: string) =>
    (await api.post('/datasets/generate', { building_id: buildingId, days, seed, name })).data,
  uploadCsv: async (buildingId: number, name: string, file: File, autoTrain = true) => {
    const form = new FormData();
    form.append('building_id', String(buildingId));
    form.append('name', name);
    form.append('auto_train', String(autoTrain));
    form.append('file', file);
    return (await api.post('/datasets/upload', form, { headers: { 'Content-Type': 'multipart/form-data' } })).data;
  },
  addManualRecord: async (payload: Record<string, unknown>) =>
    (await api.post('/consumption/manual', payload)).data,
  templateUrl: () => `${API_BASE}/datasets/template`,
};

export const mlService = {
  train: async (buildingId: number, datasetId?: number) =>
    (await api.post('/ml/train', { building_id: buildingId, dataset_id: datasetId })).data,
  status: async (buildingId: number) => (await api.get('/ml/status', { params: { building_id: buildingId } })).data,
  metrics: async (buildingId: number) => (await api.get('/ml/metrics', { params: { building_id: buildingId } })).data,
  predictPoint: async (payload: Record<string, unknown>) => (await api.post('/ml/predict', payload)).data,
};

export const opsService = {
  anomalies: async (buildingId: number, severity?: string, status?: string): Promise<{ counts: Record<string, number>; anomalies: AnomalyItem[] }> =>
    (
      await api.get('/anomalies', {
        params: { building_id: buildingId, severity: severity || undefined, status: status || undefined },
      })
    ).data,
  updateAnomalyStatus: async (id: number, status: string) =>
    (await api.patch(`/anomalies/${id}/status`, { status })).data,
  recommendations: async (
    buildingId: number,
  ): Promise<{ total_estimated_savings_inr: number; recommendations: RecommendationItem[] }> =>
    (await api.get('/recommendations', { params: { building_id: buildingId } })).data,
  updateRecommendationStatus: async (id: number, status: string) =>
    (await api.patch(`/recommendations/${id}/status`, { status })).data,
  assessEfficiency: async (buildingId: number, startDate?: string, endDate?: string) =>
    (
      await api.post('/efficiency/assess', {
        building_id: buildingId,
        period_start: startDate || undefined,
        period_end: endDate || undefined,
      })
    ).data,
  efficiencySummary: async (buildingId: number) =>
    (await api.get('/efficiency/summary', { params: { building_id: buildingId } })).data,
  savingsScenarios: async (payload: {
    building_id: number;
    scenario: 'low' | 'medium' | 'high';
    custom_recoverable_fraction?: number;
    electricity_tariff_inr?: number;
    water_tariff_inr?: number;
  }) => (await api.post('/recommendations/scenarios', payload)).data,
  listReports: async (buildingId: number): Promise<ReportItem[]> =>
    (await api.get('/reports', { params: { building_id: buildingId } })).data,
  generateReport: async (payload: { building_id: number; start_date?: string; end_date?: string; title?: string }) =>
    (
      await api.post('/reports/generate', {
        building_id: payload.building_id,
        period_start: payload.start_date || undefined,
        period_end: payload.end_date || undefined,
        title: payload.title || undefined,
      })
    ).data,
  downloadReportUrl: (reportId: number) => `${API_BASE}/reports/${reportId}/download`,
  exportCsvUrl: (buildingId: number, startDate?: string, endDate?: string) => {
    const p = new URLSearchParams({ building_id: String(buildingId) });
    if (startDate) p.set('start_date', startDate);
    if (endDate) p.set('end_date', endDate);
    return `${API_BASE}/reports/export/csv?${p.toString()}`;
  },
};
