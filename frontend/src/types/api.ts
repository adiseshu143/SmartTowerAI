export interface Building {
  id: number;
  name: string;
  location: string;
  floors: number;
  total_area_sqm: number;
  max_occupancy: number;
  avg_occupancy: number;
  operating_start_hour: number;
  operating_end_hour: number;
  electricity_tariff_inr: number;
  water_tariff_inr: number;
  weight_electricity: number;
  weight_water: number;
  weight_equipment: number;
  anomaly_deviation_threshold_pct: number;
  is_demo_assumed: boolean;
}

export interface EquipmentItem {
  id: number;
  building_id: number;
  name: string;
  category: 'hvac' | 'lighting' | 'elevator' | 'pump' | 'ventilation' | 'other';
  rated_power_kw: number;
  rated_capacity?: string | null;
  zone_or_floors: string;
  installed_year: number;
  status: string;
  notes?: string | null;
}

export interface DatasetMeta {
  id: number;
  building_id: number;
  name: string;
  source: string;
  is_synthetic: boolean;
  random_seed?: number | null;
  row_count: number;
  validation_status: string;
  quality_score: number;
  quality_report?: Record<string, any> | null;
  start_timestamp?: string | null;
  end_timestamp?: string | null;
  uploaded_at: string;
}

export interface EquipmentScoreDetail {
  label: string;
  actual_kwh: number;
  expected_kwh: number;
  excess_kwh: number;
  score: number;
  status: string;
}

export interface EfficiencyData {
  period_start: string;
  period_end: string;
  electricity_score: number;
  water_score: number;
  equipment_score: number;
  overall_score: number;
  total_actual_electricity_kwh: number;
  total_expected_electricity_kwh: number;
  excess_electricity_kwh: number;
  total_actual_water_litres: number;
  total_expected_water_litres: number;
  excess_water_litres: number;
  eui_kwh_per_sqm: number;
  wui_litres_per_sqm: number;
  potential_avoidable_cost_inr: number;
  data_coverage_pct: number;
  confidence_level: string;
  weights_used: { electricity: number; water: number; equipment: number };
  equipment_scores: Record<string, EquipmentScoreDetail>;
  methodology_note: string;
}

export interface OverviewResponse {
  building: {
    id: number;
    name: string;
    location: string;
    is_demo_assumed: boolean;
    electricity_tariff_inr: number;
    water_tariff_inr: number;
  };
  dataset: {
    id: number;
    name: string;
    is_synthetic: boolean;
    random_seed?: number | null;
    row_count: number;
    min_date?: string | null;
    max_date?: string | null;
  };
  model_version: string | null;
  last_processed_at?: string | null;
  efficiency: EfficiencyData;
  daily_series: Array<{
    date: string;
    actual_electricity_kwh: number;
    expected_electricity_kwh: number;
    actual_water_litres: number;
    expected_water_litres: number;
    avg_occupancy: number;
  }>;
  resource_distribution: Array<{ name: string; value_kwh: number }>;
  anomaly_summary: {
    total: number;
    open: number;
    critical: number;
    high: number;
    recent: Array<{
      id: number;
      timestamp: string;
      affected_equipment: string;
      severity: string;
      deviation_pct: number;
      actual_value: number;
      expected_value: number;
      unit: string;
      status: string;
    }>;
  };
  top_recommendations: Array<{
    id: number;
    affected_equipment: string;
    priority: string;
    identified_problem: string;
    recommended_action: string;
    estimated_financial_savings_inr: number;
    status: string;
  }>;
}

export interface AnomalyItem {
  id: number;
  timestamp: string;
  anomaly_type: string;
  affected_equipment: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
  anomaly_score: number;
  actual_value: number;
  expected_value: number;
  excess_value: number;
  deviation_pct: number;
  unit: string;
  possible_causes: string;
  suggested_investigation: string;
  status: 'open' | 'acknowledged' | 'resolved' | 'dismissed';
}

export interface RecommendationItem {
  id: number;
  category: string;
  affected_equipment: string;
  identified_problem: string;
  supporting_evidence: string;
  possible_root_cause: string;
  recommended_action: string;
  priority: 'critical' | 'high' | 'medium' | 'low';
  estimated_electricity_savings_kwh: number;
  estimated_water_savings_litres: number;
  estimated_financial_savings_inr: number;
  confidence: string;
  difficulty: string;
  status: 'open' | 'new' | 'under_review' | 'planned' | 'in_progress' | 'implemented' | 'dismissed';
}

export interface ReportItem {
  id: number;
  building_id: number;
  title: string;
  report_type: string;
  period_start: string;
  period_end: string;
  generated_at: string;
}
