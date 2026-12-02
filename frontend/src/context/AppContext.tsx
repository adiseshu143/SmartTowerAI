import React, { createContext, useContext, useEffect, useState } from 'react';
import { buildingService, datasetService } from '../services/api';
import type { Building, DatasetMeta } from '../types/api';

interface AppContextValue {
  buildings: Building[];
  selectedBuilding: Building | null;
  selectedBuildingId: number;
  setSelectedBuildingId: (id: number) => void;
  activeDataset: DatasetMeta | null;
  startDate: string;
  endDate: string;
  setStartDate: (v: string) => void;
  setEndDate: (v: string) => void;
  darkMode: boolean;
  toggleDarkMode: () => void;
  refreshContext: () => Promise<void>;
  refreshTick: number;
  triggerRefresh: () => void;
}

const AppContext = createContext<AppContextValue | undefined>(undefined);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [buildings, setBuildings] = useState<Building[]>([]);
  const [selectedBuildingId, setSelectedBuildingId] = useState<number>(1);
  const [activeDataset, setActiveDataset] = useState<DatasetMeta | null>(null);
  const [startDate, setStartDate] = useState<string>('');
  const [endDate, setEndDate] = useState<string>('');
  const [darkMode, setDarkMode] = useState<boolean>(false);
  const [refreshTick, setRefreshTick] = useState<number>(0);

  const refreshContext = async () => {
    try {
      const list = await buildingService.list();
      setBuildings(list);
      if (list.length > 0) {
        const current = list.find((b) => b.id === selectedBuildingId) || list[0];
        if (current.id !== selectedBuildingId) setSelectedBuildingId(current.id);
        const datasets = await datasetService.list(current.id);
        setActiveDataset(datasets[0] || null);
      }
    } catch {
      // Handled by individual pages
    }
  };

  useEffect(() => {
    refreshContext();
  }, [selectedBuildingId, refreshTick]);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode);
  }, [darkMode]);

  const selectedBuilding = buildings.find((b) => b.id === selectedBuildingId) || buildings[0] || null;

  return (
    <AppContext.Provider
      value={{
        buildings,
        selectedBuilding,
        selectedBuildingId,
        setSelectedBuildingId,
        activeDataset,
        startDate,
        endDate,
        setStartDate,
        setEndDate,
        darkMode,
        toggleDarkMode: () => setDarkMode((d) => !d),
        refreshContext,
        refreshTick,
        triggerRefresh: () => setRefreshTick((t) => t + 1),
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export function useAppContext(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useAppContext must be used inside AppProvider');
  return ctx;
}
