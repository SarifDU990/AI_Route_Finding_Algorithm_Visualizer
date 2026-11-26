import axios from 'axios';
import {
  HealthStatus,
  GraphMetadata,
  GeoJSONFeatureCollection,
  NodeData,
  SnapResponse,
  AlgorithmRunRequest,
  AlgorithmRunResponse,
  AlgorithmInfo,
  ScenarioState,
  ScenarioRevision,
  PresetScenario,
  TrafficUpdateRequest,
  RoadClosureRequest,
  ResetRequest,
  RestoreRequest,
  ApplyPresetRequest,
  WaterloggingRequest,
  AlgorithmComparisonResponse,
  AlgorithmTournamentResponse,
  HeuristicLabResponse,
  RouteDiffResponse,
  ExperimentRecord,
  SaveExperimentRequest,
  ExperimentCompareResponse
} from '../types';

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

export const checkBackendHealth = async (): Promise<HealthStatus> => {
  const response = await apiClient.get<HealthStatus>('/health');
  return response.data;
};

export const fetchGraphMetadata = async (): Promise<GraphMetadata> => {
  const response = await apiClient.get<GraphMetadata>('/graph/metadata');
  return response.data;
};

export const fetchGraphGeoJSON = async (): Promise<GeoJSONFeatureCollection> => {
  const response = await apiClient.get<GeoJSONFeatureCollection>('/graph/geojson');
  return response.data;
};

export const fetchGraphNodes = async (limit: number = 10000, offset: number = 0): Promise<{ total: number; nodes: NodeData[] }> => {
  const response = await apiClient.get<{ total: number; nodes: NodeData[] }>(`/graph/nodes?limit=${limit}&offset=${offset}`);
  return response.data;
};

export const snapCoordinate = async (
  lat: number,
  lon: number,
  maxDistanceMeters: number = 1000.0
): Promise<SnapResponse> => {
  const response = await apiClient.post<SnapResponse>('/graph/snap', {
    lat,
    lon,
    max_distance_meters: maxDistanceMeters,
  });
  return response.data;
};

export const fetchAlgorithmsList = async (): Promise<AlgorithmInfo[]> => {
  const response = await apiClient.get<AlgorithmInfo[]>('/algorithms/list');
  return response.data;
};

export const runAlgorithm = async (request: AlgorithmRunRequest): Promise<AlgorithmRunResponse> => {
  const response = await apiClient.post<AlgorithmRunResponse>('/algorithms/run', request);
  return response.data;
};

// ----------------- Phase 6 Scenario Endpoints -----------------

export const fetchScenarioCurrent = async (): Promise<ScenarioState> => {
  const response = await apiClient.get<ScenarioState>('/scenarios/current');
  return response.data;
};

export const fetchScenarioHistory = async (): Promise<ScenarioRevision[]> => {
  const response = await apiClient.get<ScenarioRevision[]>('/scenarios/history');
  return response.data;
};

export const fetchScenarioPresets = async (): Promise<PresetScenario[]> => {
  const response = await apiClient.get<PresetScenario[]>('/scenarios/presets');
  return response.data;
};

export const applyScenarioTraffic = async (request: TrafficUpdateRequest): Promise<any> => {
  const response = await apiClient.post('/scenarios/traffic', request);
  return response.data;
};

export const applyScenarioClosure = async (request: RoadClosureRequest): Promise<any> => {
  const response = await apiClient.post('/scenarios/closure', request);
  return response.data;
};

export const resetScenario = async (request: ResetRequest = {}): Promise<any> => {
  const response = await apiClient.post('/scenarios/reset', request);
  return response.data;
};

export const restoreScenarioVersion = async (request: RestoreRequest): Promise<any> => {
  const response = await apiClient.post('/scenarios/restore', request);
  return response.data;
};

export const applyScenarioPreset = async (request: ApplyPresetRequest): Promise<any> => {
  const response = await apiClient.post('/scenarios/preset', request);
  return response.data;
};

export const applyScenarioWaterlogging = async (request: WaterloggingRequest): Promise<any> => {
  const response = await apiClient.post('/scenarios/waterlogging', request);
  return response.data;
};

// ============================================================================
// Phase 7: Comparison, Tournament, Heuristic Lab & Experiments API
// ============================================================================

export const fetchAlgorithmComparison = async (params: {
  source_node_id: number;
  destination_node_id: number;
  cost_objective: string;
  algorithms?: string[];
  weight?: number;
}): Promise<AlgorithmComparisonResponse> => {
  const response = await apiClient.post<AlgorithmComparisonResponse>('/algorithms/compare', params);
  return response.data;
};

export const fetchAlgorithmTournament = async (params: {
  source_node_id: number;
  destination_node_id: number;
  cost_objective: string;
  criterion: string;
}): Promise<AlgorithmTournamentResponse> => {
  const response = await apiClient.post<AlgorithmTournamentResponse>('/algorithms/tournament', params);
  return response.data;
};

export const fetchHeuristicLab = async (params: {
  source_node_id: number;
  destination_node_id: number;
  cost_objective: string;
  weights?: number[];
}): Promise<HeuristicLabResponse> => {
  const response = await apiClient.post<HeuristicLabResponse>('/algorithms/heuristic-lab', params);
  return response.data;
};

export const fetchRouteDiff = async (params: {
  baseline_edge_path: string[];
  alternative_edge_path: string[];
  baseline_algorithm?: string;
  alternative_algorithm?: string;
}): Promise<RouteDiffResponse> => {
  const response = await apiClient.post<RouteDiffResponse>('/algorithms/route-diff', params);
  return response.data;
};

export const fetchSavedExperiments = async (algorithm?: string): Promise<ExperimentRecord[]> => {
  const response = await apiClient.get<ExperimentRecord[]>('/experiments/', {
    params: { algorithm }
  });
  return response.data;
};

export const saveNewExperiment = async (data: SaveExperimentRequest): Promise<ExperimentRecord> => {
  const response = await apiClient.post<ExperimentRecord>('/experiments/', data);
  return response.data;
};

export const deleteExperiment = async (id: number): Promise<void> => {
  await apiClient.delete(`/experiments/${id}`);
};

export const clearAllExperiments = async (): Promise<void> => {
  await apiClient.delete('/experiments/');
};

export const compareExperiments = async (idA: number, idB: number): Promise<ExperimentCompareResponse> => {
  const response = await apiClient.post<ExperimentCompareResponse>('/experiments/compare', {
    experiment_id_a: idA,
    experiment_id_b: idB
  });
  return response.data;
};

export const getExperimentsCSVUrl = (): string => {
  const base = import.meta.env.VITE_API_BASE_URL || '/api';
  return `${base}/experiments/export/csv`;
};

