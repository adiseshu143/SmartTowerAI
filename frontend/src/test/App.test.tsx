import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import App from '../App';
import { LandingPage } from '../pages/LandingPage';

vi.mock('../services/api', () => ({
  extractErrorMessage: (e: unknown) => String(e),
  systemService: {
    health: vi.fn().mockResolvedValue({ status: 'healthy', service: 'SmartTower AI', version: '1.0.0' }),
  },
  buildingService: {
    list: vi.fn().mockResolvedValue([
      {
        id: 1,
        name: 'SmartTower Commercial Complex',
        location: 'Hyderabad, India',
        floors: 20,
        total_area_sqm: 25000,
        max_occupancy: 1500,
        avg_occupancy: 950,
        operating_start_hour: 8,
        operating_end_hour: 20,
        electricity_tariff_inr: 8,
        water_tariff_inr: 0.08,
        weight_electricity: 0.5,
        weight_water: 0.25,
        weight_equipment: 0.25,
        anomaly_deviation_threshold_pct: 20,
        is_demo_assumed: true,
      },
    ]),
  },
  datasetService: {
    list: vi.fn().mockResolvedValue([
      {
        id: 1,
        building_id: 1,
        name: 'Simulation Dataset (90d)',
        source: 'synthetic',
        is_synthetic: true,
        random_seed: 42,
        row_count: 2160,
        validation_status: 'valid',
        quality_score: 100,
        uploaded_at: '2026-12-01T00:00:00',
      },
    ]),
  },
}));

describe('SmartTower AI Frontend', () => {
  beforeEach(() => {
    window.history.pushState({}, '', '/');
  });

  it('renders SmartTower AI shell, building selector, and simulation provenance indicator', async () => {
    render(<App />);
    await waitFor(
      () => {
        expect(screen.getByText(/SmartTower AI/i)).toBeInTheDocument();
        expect(screen.getByText(/Simulation Data \(Seed 42\)/i)).toBeInTheDocument();
        expect(screen.getByText(/API Connected/i)).toBeInTheDocument();
      },
      { timeout: 5000 },
    );
  });

  it('renders LandingPage operational entry buttons and governance copy', () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>,
    );
    expect(screen.getByText(/Open Building Overview/i)).toBeInTheDocument();
    expect(screen.getByText(/Configure Facility/i)).toBeInTheDocument();
    expect(screen.getByText(/Operational Governance & Safety/i)).toBeInTheDocument();
  });
});
