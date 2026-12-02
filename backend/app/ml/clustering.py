"""K-Means operational usage pattern clustering."""
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from app.ml.feature_engineering import CLUSTER_FEATURES


def fit_operational_clusters(
    df: pd.DataFrame,
    operating_start_hour: int = 8,
    operating_end_hour: int = 20,
    max_occupancy: int = 1500,
    n_clusters: int = 5,
    random_state: int = 42,
) -> Tuple[StandardScaler, KMeans, Dict[int, str], List[Dict[str, Any]], np.ndarray]:
    """Cluster hourly operational states into interpretable tower regimes."""
    work = pd.DataFrame(index=df.index)
    ts = pd.to_datetime(df["timestamp"])
    work["hour"] = ts.dt.hour
    work["is_weekend"] = (ts.dt.dayofweek >= 5).astype(int)
    work["is_working_hours"] = (
        (work["hour"] >= operating_start_hour)
        & (work["hour"] < operating_end_hour)
        & (work["is_weekend"] == 0)
    ).astype(int)
    work["occupancy_rate"] = (df["occupancy"].astype(float) / float(max(1, max_occupancy))).clip(0.0, 1.5)
    work["outdoor_temperature_c"] = df["outdoor_temperature_c"].astype(float)
    work["electricity_kwh"] = df["electricity_kwh"].astype(float)
    work["water_litres"] = df["water_litres"].astype(float)

    k = min(n_clusters, max(2, len(work) // 12))
    scaler = StandardScaler()
    scaled = scaler.fit_transform(work[CLUSTER_FEATURES])

    model = KMeans(n_clusters=k, random_state=random_state, n_init=10)
    labels = model.fit_predict(scaled)

    # Assign human-readable labels based on cluster centroids
    work["cluster"] = labels
    centroids = work.groupby("cluster").mean(numeric_only=True)
    elec_median = float(work["electricity_kwh"].median())

    cluster_names: Dict[int, str] = {}
    used_names = set()
    for cid, row in centroids.iterrows():
        if row["is_weekend"] > 0.6:
            base = "Weekend Operations"
        elif row["is_working_hours"] < 0.35 and row["occupancy_rate"] < 0.15:
            base = "Low-Occupancy Night / Off-Hours"
        elif row["electricity_kwh"] > elec_median * 1.45 and row["occupancy_rate"] > 0.55:
            base = "Peak Demand Hours"
        elif row["electricity_kwh"] > elec_median * 1.25:
            base = "High-Consumption Pattern"
        else:
            base = "Normal Office Hours"

        name = base
        suffix = 2
        while name in used_names:
            name = f"{base} ({suffix})"
            suffix += 1
        used_names.add(name)
        cluster_names[int(cid)] = name

    summary: List[Dict[str, Any]] = []
    for cid, row in centroids.iterrows():
        cid_int = int(cid)
        count = int((labels == cid_int).sum())
        summary.append(
            {
                "cluster_id": cid_int,
                "label": cluster_names[cid_int],
                "record_count": count,
                "share_pct": round((count / max(1, len(labels))) * 100.0, 2),
                "avg_electricity_kwh": round(float(row["electricity_kwh"]), 2),
                "avg_water_litres": round(float(row["water_litres"]), 2),
                "avg_occupancy_pct": round(float(row["occupancy_rate"]) * 100.0, 1),
            }
        )

    summary.sort(key=lambda item: item["avg_electricity_kwh"], reverse=True)
    return scaler, model, cluster_names, summary, labels


def predict_operational_clusters(
    df: pd.DataFrame,
    scaler: StandardScaler,
    model: KMeans,
    cluster_names: Dict[int, str],
    operating_start_hour: int = 8,
    operating_end_hour: int = 20,
    max_occupancy: int = 1500,
) -> Tuple[np.ndarray, List[str]]:
    """Assign cluster IDs and human-readable labels to records."""
    work = pd.DataFrame(index=df.index)
    ts = pd.to_datetime(df["timestamp"])
    work["hour"] = ts.dt.hour
    work["is_weekend"] = (ts.dt.dayofweek >= 5).astype(int)
    work["is_working_hours"] = (
        (work["hour"] >= operating_start_hour)
        & (work["hour"] < operating_end_hour)
        & (work["is_weekend"] == 0)
    ).astype(int)
    work["occupancy_rate"] = (df["occupancy"].astype(float) / float(max(1, max_occupancy))).clip(0.0, 1.5)
    work["outdoor_temperature_c"] = df["outdoor_temperature_c"].astype(float)
    work["electricity_kwh"] = df["electricity_kwh"].astype(float)
    work["water_litres"] = df["water_litres"].astype(float)

    scaled = scaler.transform(work[CLUSTER_FEATURES])
    cids = model.predict(scaled)
    labels = [cluster_names.get(int(c), f"Cluster {int(c)}") for c in cids]
    return cids, labels
