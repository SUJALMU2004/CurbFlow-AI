"use client";

import { useCallback, useEffect, useId, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  AlertTriangle,
  BadgeCheck,
  Flame,
  Layers,
  Loader2,
  MapPinned,
  Route,
  SlidersHorizontal,
  Sparkles,
  SquareStack,
  X
} from "lucide-react";

import { MapPlaceholder } from "@/components/maps/map-placeholder";
import { hasPublicMapplsKey, loadMapplsSdk, type MapplsGlobal } from "@/components/maps/mappls-sdk-loader";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { api, ApiError } from "@/lib/api";
import type { DatasetListItem, GeoJsonFeatureCollection, HeatmapResponse, MapConfigResponse } from "@/lib/types";

type LayerName = "hotspots" | "hidden" | "corridors" | "heatmap" | "predictions" | "enforcement";
type RiskPreset = "high-critical" | "critical" | "all";
type Feature = GeoJsonFeatureCollection["features"][number];

type LayerState = {
  hotspots: GeoJsonFeatureCollection | null;
  hidden: GeoJsonFeatureCollection | null;
  corridors: GeoJsonFeatureCollection | null;
  heatmap: HeatmapResponse | null;
  predictions: GeoJsonFeatureCollection | null;
  enforcement: GeoJsonFeatureCollection | null;
};

type LayerData = GeoJsonFeatureCollection | HeatmapResponse;

type LayerLoadingState = Record<LayerName, boolean>;

type OverlayHandle = {
  addListener?: (eventName: string, callback: () => void) => void;
  remove?: () => void;
};

type SelectedMapFeature = {
  id: string;
  activeDays: number | null;
  detailHref: string;
  displayName: string;
  hotspotType: string;
  layerName: LayerName;
  morningPeakShare: number | null;
  policeStation: string | null;
  predictedCount: number | null;
  confidenceScore: number | null;
  peakWindowLabel: string | null;
  recommendationText: string | null;
  riskLevel: string;
  riskScore: number | null;
  unitLabel: string | null;
  unitNumber: number | null;
  sequenceOrder: number | null;
  rankWithinUnit: number | null;
  actionLabel: string | null;
  totalRecords: number | null;
};

type ReadinessData = {
  config: MapConfigResponse;
  datasets: DatasetListItem[];
};

type BrowserMapCache = {
  layerData: Map<string, Promise<LayerData> | LayerData>;
  readinessPromise: Promise<ReadinessData> | null;
};

declare global {
  interface Window {
    __curbflowMapCache?: BrowserMapCache;
  }
}

let readinessPromise: Promise<ReadinessData> | null = null;
const layerDataCache = new Map<string, Promise<LayerData> | LayerData>();

const emptyLayers: LayerState = {
  hotspots: null,
  hidden: null,
  corridors: null,
  heatmap: null,
  predictions: null,
  enforcement: null
};

const emptyLoadingState: LayerLoadingState = {
  hotspots: false,
  hidden: false,
  corridors: false,
  heatmap: false,
  predictions: false,
  enforcement: false
};

const riskPresetOptions: Array<{ value: RiskPreset; label: string; riskLevels?: string[] }> = [
  { value: "high-critical", label: "High + Critical", riskLevels: ["high", "critical"] },
  { value: "critical", label: "Critical Only", riskLevels: ["critical"] },
  { value: "all", label: "All" }
];

const layerLabels: Record<LayerName, string> = {
  hotspots: "Junction Hotspots",
  hidden: "Hidden Bottlenecks",
  corridors: "Corridors",
  heatmap: "Heatmap",
  predictions: "Predicted Risk",
  enforcement: "Enforcement Plan"
};

const riskStyles: Record<string, { color: string; size: number; label: string }> = {
  critical: { color: "#dc2626", size: 20, label: "Critical" },
  high: { color: "#f97316", size: 16, label: "High" },
  moderate: { color: "#facc15", size: 12, label: "Moderate" },
  low: { color: "#22c55e", size: 10, label: "Low" }
};

const priorityStyles: Record<string, { color: string; size: number; label: string }> = {
  urgent_priority: { color: "#dc2626", size: 22, label: "Urgent Priority" },
  high_priority: { color: "#f97316", size: 19, label: "High Priority" },
  priority_watch: { color: "#2563eb", size: 16, label: "Priority Watch" },
  monitor: { color: "#64748b", size: 14, label: "Monitor" }
};

function formatCount(value: number | undefined | null): string {
  return (value ?? 0).toLocaleString();
}

function formatScore(value: number | null): string {
  return value === null ? "Not available" : value.toFixed(1);
}

function formatShare(value: number | null): string {
  return value === null ? "Not available" : `${Math.round(value * 100)}%`;
}

function escapeHtml(value: unknown): string {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function stringProperty(feature: Feature, key: string): string | null {
  const value = feature.properties[key];
  return typeof value === "string" && value.trim() ? value : null;
}

function numberProperty(feature: Feature, key: string): number | null {
  const value = feature.properties[key];
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function pointFromFeature(feature: Feature) {
  if (feature.geometry.type !== "Point" || !Array.isArray(feature.geometry.coordinates)) {
    return null;
  }
  const [lng, lat] = feature.geometry.coordinates as [number, number];
  return { lat, lng };
}

function centroidFromPolygon(feature: Feature) {
  if (feature.geometry.type !== "Polygon" || !Array.isArray(feature.geometry.coordinates)) {
    return null;
  }
  const ring = (feature.geometry.coordinates as number[][][])[0] ?? [];
  if (ring.length === 0) {
    return null;
  }
  const totals = ring.reduce(
    (accumulator, coordinate) => ({
      lng: accumulator.lng + Number(coordinate[0] ?? 0),
      lat: accumulator.lat + Number(coordinate[1] ?? 0)
    }),
    { lat: 0, lng: 0 }
  );
  return { lat: totals.lat / ring.length, lng: totals.lng / ring.length };
}

function riskLevelsForPreset(riskPreset: RiskPreset): string[] | undefined {
  return riskPresetOptions.find((option) => option.value === riskPreset)?.riskLevels;
}

function getBrowserMapCache(): BrowserMapCache | null {
  if (typeof window === "undefined") {
    return null;
  }
  if (!window.__curbflowMapCache) {
    window.__curbflowMapCache = {
      layerData: new Map<string, Promise<LayerData> | LayerData>(),
      readinessPromise: null
    };
  }
  return window.__curbflowMapCache;
}

function loadMapReadiness(): Promise<ReadinessData> {
  const browserCache = getBrowserMapCache();
  if (browserCache) {
    if (!browserCache.readinessPromise) {
      browserCache.readinessPromise = Promise.all([api.getMapConfig(), api.listDatasets()]).then(([config, datasetResponse]) => ({
        config,
        datasets: datasetResponse.items
      }));
    }
    return browserCache.readinessPromise;
  }
  if (!readinessPromise) {
    readinessPromise = Promise.all([api.getMapConfig(), api.listDatasets()]).then(([config, datasetResponse]) => ({
      config,
      datasets: datasetResponse.items
    }));
  }
  return readinessPromise;
}

function loadCachedLayerData(requestKey: string, fetcher: () => Promise<LayerData>): Promise<LayerData> {
  const cache = getBrowserMapCache()?.layerData ?? layerDataCache;
  const cached = cache.get(requestKey);
  if (cached) {
    return Promise.resolve(cached);
  }
  const request = fetcher()
    .then((data) => {
      cache.set(requestKey, data);
      return data;
    })
    .catch((error) => {
      cache.delete(requestKey);
      throw error;
    });
  cache.set(requestKey, request);
  return request;
}

function markerMarkup(featureId: string, riskLevel: string, layerName: LayerName): string {
  const risk = riskStyles[riskLevel] ?? riskStyles.low;
  const priority = priorityStyles[riskLevel] ?? priorityStyles.priority_watch;
  const markerColor = layerName === "corridors" ? "#2563eb" : layerName === "enforcement" ? priority.color : risk.color;
  const markerSize =
    layerName === "corridors"
      ? 12
      : layerName === "predictions"
        ? risk.size + 6
        : layerName === "enforcement"
          ? priority.size
          : risk.size;
  const shapeClass =
    layerName === "corridors"
      ? "curbflow-map-marker--corridor"
      : layerName === "predictions"
        ? "curbflow-map-marker--prediction"
        : layerName === "enforcement"
          ? "curbflow-map-marker--enforcement"
          : "curbflow-map-marker--risk";
  return `
    <button
      type="button"
      class="curbflow-map-marker ${shapeClass}"
      data-map-feature-id="${escapeHtml(featureId)}"
      aria-label="${escapeHtml(layerName === "enforcement" ? priority.label : risk.label)} map marker"
      style="--marker-color:${markerColor};--marker-size:${markerSize}px"
    ></button>
  `;
}

function popupHtml(feature: SelectedMapFeature): string {
  return `
    <strong>${escapeHtml(feature.displayName)}</strong><br/>
    Risk: ${escapeHtml(feature.riskLevel)} ${escapeHtml(formatScore(feature.riskScore))}<br/>
    Records: ${escapeHtml(formatCount(feature.totalRecords))}
  `;
}

function selectedFeatureFromGeoJson(feature: Feature, layerName: LayerName): SelectedMapFeature {
  const riskLevel = stringProperty(feature, "risk_level") ?? "low";
  const hotspotType = stringProperty(feature, "type") ?? layerLabels[layerName];
  const id = String(feature.id ?? stringProperty(feature, "id") ?? `${layerName}-${stringProperty(feature, "name") ?? "feature"}`);
  return {
    id,
    activeDays: numberProperty(feature, "active_days"),
    detailHref:
      layerName === "corridors"
        ? "/corridors"
        : layerName === "hidden"
          ? "/hidden-bottlenecks"
          : layerName === "predictions"
            ? "/predictions"
            : layerName === "enforcement"
              ? "/planner"
              : "/hotspots",
    displayName: stringProperty(feature, "name") ?? "Risk zone",
    hotspotType,
    layerName,
    morningPeakShare: numberProperty(feature, "morning_peak_share"),
    policeStation: stringProperty(feature, "police_station"),
    predictedCount: numberProperty(feature, "predicted_record_count"),
    confidenceScore: numberProperty(feature, "confidence_score"),
    peakWindowLabel: stringProperty(feature, "top_peak_window_label"),
    recommendationText: stringProperty(feature, "recommendation_text"),
    riskLevel,
    riskScore: numberProperty(feature, "risk_score") ?? numberProperty(feature, "pics_f_score") ?? numberProperty(feature, "eps_score"),
    unitLabel: stringProperty(feature, "unit_label"),
    unitNumber: numberProperty(feature, "unit_number"),
    sequenceOrder: numberProperty(feature, "sequence_order"),
    rankWithinUnit: numberProperty(feature, "rank_within_unit"),
    actionLabel: stringProperty(feature, "action_label"),
    totalRecords: numberProperty(feature, "total_records") ?? numberProperty(feature, "predicted_record_count")
  };
}

export function MapplsMap() {
  const searchParams = useSearchParams();
  const rawId = useId();
  const mapElementId = useMemo(() => `mappls-${rawId.replace(/[^a-zA-Z0-9_-]/g, "")}`, [rawId]);
  const requestedLayer = searchParams.get("layer");
  const explicitPlanRunId = searchParams.get("plan_run_id");
  const mapRef = useRef<InstanceType<MapplsGlobal["Map"]> | null>(null);
  const hotspotOverlaysRef = useRef<OverlayHandle[]>([]);
  const hiddenOverlaysRef = useRef<OverlayHandle[]>([]);
  const corridorOverlaysRef = useRef<OverlayHandle[]>([]);
  const predictionOverlaysRef = useRef<OverlayHandle[]>([]);
  const enforcementPlanOverlaysRef = useRef<OverlayHandle[]>([]);
  const heatmapLayerRef = useRef<OverlayHandle | null>(null);
  const resizeScheduledRef = useRef(false);
  const readinessRequestStartedRef = useRef(false);
  const autoEnforcementAppliedRef = useRef(false);
  const loadedRequestKeysRef = useRef<Set<string>>(new Set());
  const inFlightRequestKeysRef = useRef<Set<string>>(new Set());
  const requestVersionsRef = useRef<Record<LayerName, number>>({
    hotspots: 0,
    hidden: 0,
    corridors: 0,
    heatmap: 0,
    predictions: 0,
    enforcement: 0
  });
  const featureLookupRef = useRef<Map<string, SelectedMapFeature>>(new Map());
  const featureIdsByLayerRef = useRef<Record<LayerName, Set<string>>>({
    hotspots: new Set(),
    hidden: new Set(),
    corridors: new Set(),
    heatmap: new Set(),
    predictions: new Set(),
    enforcement: new Set()
  });
  const selectedFeatureRef = useRef<SelectedMapFeature | null>(null);

  const [config, setConfig] = useState<MapConfigResponse | null>(null);
  const [datasets, setDatasets] = useState<DatasetListItem[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [readinessComplete, setReadinessComplete] = useState(false);
  const [mapReady, setMapReady] = useState(false);
  const [layers, setLayers] = useState<LayerState>(emptyLayers);
  const [layerLoading, setLayerLoading] = useState<LayerLoadingState>(emptyLoadingState);
  const [showHotspots, setShowHotspots] = useState(true);
  const [showHidden, setShowHidden] = useState(false);
  const [showCorridors, setShowCorridors] = useState(false);
  const [showHeatmap, setShowHeatmap] = useState(false);
  const [showPredictions, setShowPredictions] = useState(false);
  const [showEnforcementPlan, setShowEnforcementPlan] = useState(false);
  const [riskPreset, setRiskPreset] = useState<RiskPreset>("high-critical");
  const [layerLimit, setLayerLimit] = useState(100);
  const [sdkLoading, setSdkLoading] = useState(false);
  const [message, setMessage] = useState<string | null>("Showing top 100 high-risk zones. Use filters or Load More to view more.");
  const [heatmapMessage, setHeatmapMessage] = useState<string | null>(null);
  const [selectedFeature, setSelectedFeature] = useState<SelectedMapFeature | null>(null);
  const [error, setError] = useState<string | null>(null);

  const publicKeyAvailable = hasPublicMapplsKey();
  const activeRiskLevels = useMemo(() => riskLevelsForPreset(riskPreset), [riskPreset]);
  const selectedDataset = datasets.find((dataset) => dataset.id === selectedDatasetId);
  const isAnyLayerLoading = Object.values(layerLoading).some(Boolean) || sdkLoading || !readinessComplete;
  const heatmapLimit = 500;

  useEffect(() => {
    selectedFeatureRef.current = selectedFeature;
  }, [selectedFeature]);

  useEffect(() => {
    if (autoEnforcementAppliedRef.current || requestedLayer !== "enforcement" || !explicitPlanRunId) {
      return;
    }
    autoEnforcementAppliedRef.current = true;
    setShowEnforcementPlan(true);
    setMessage(`Selected Enforcement Plan: ${explicitPlanRunId.slice(0, 8)}`);
  }, [explicitPlanRunId, requestedLayer]);

  const scheduleMapResize = useCallback(() => {
    if (typeof window === "undefined" || !mapRef.current || resizeScheduledRef.current) {
      return;
    }
    resizeScheduledRef.current = true;
    window.requestAnimationFrame(() => {
      try {
        mapRef.current?.resize?.();
        mapRef.current?.invalidateSize?.();
      } finally {
        resizeScheduledRef.current = false;
      }
    });
  }, []);

  const unregisterLayerFeatures = useCallback((layerName: LayerName) => {
    featureIdsByLayerRef.current[layerName].forEach((featureId) => {
      featureLookupRef.current.delete(featureId);
    });
    featureIdsByLayerRef.current[layerName].clear();
    if (selectedFeatureRef.current?.layerName === layerName) {
      setSelectedFeature(null);
    }
  }, []);

  const registerFeature = useCallback((layerName: LayerName, feature: SelectedMapFeature) => {
    featureLookupRef.current.set(feature.id, feature);
    featureIdsByLayerRef.current[layerName].add(feature.id);
  }, []);

  const clearHotspotLayer = useCallback(() => {
    hotspotOverlaysRef.current.forEach((overlay) => overlay.remove?.());
    hotspotOverlaysRef.current = [];
    unregisterLayerFeatures("hotspots");
  }, [unregisterLayerFeatures]);

  const clearHiddenLayer = useCallback(() => {
    hiddenOverlaysRef.current.forEach((overlay) => overlay.remove?.());
    hiddenOverlaysRef.current = [];
    unregisterLayerFeatures("hidden");
  }, [unregisterLayerFeatures]);

  const clearCorridorLayer = useCallback(() => {
    corridorOverlaysRef.current.forEach((overlay) => overlay.remove?.());
    corridorOverlaysRef.current = [];
    unregisterLayerFeatures("corridors");
  }, [unregisterLayerFeatures]);

  const clearPredictionLayer = useCallback(() => {
    predictionOverlaysRef.current.forEach((overlay) => overlay.remove?.());
    predictionOverlaysRef.current = [];
    unregisterLayerFeatures("predictions");
  }, [unregisterLayerFeatures]);

  const clearEnforcementPlanLayer = useCallback(() => {
    enforcementPlanOverlaysRef.current.forEach((overlay) => overlay.remove?.());
    enforcementPlanOverlaysRef.current = [];
    unregisterLayerFeatures("enforcement");
  }, [unregisterLayerFeatures]);

  const clearHeatmapLayer = useCallback(() => {
    heatmapLayerRef.current?.remove?.();
    heatmapLayerRef.current = null;
    unregisterLayerFeatures("heatmap");
    setHeatmapMessage(null);
  }, [unregisterLayerFeatures]);

  const clearAllLayers = useCallback(() => {
    clearHotspotLayer();
    clearHiddenLayer();
    clearCorridorLayer();
    clearPredictionLayer();
    clearEnforcementPlanLayer();
    clearHeatmapLayer();
  }, [clearCorridorLayer, clearEnforcementPlanLayer, clearHeatmapLayer, clearHiddenLayer, clearHotspotLayer, clearPredictionLayer]);

  const bumpLayerVersions = useCallback(() => {
    (Object.keys(requestVersionsRef.current) as LayerName[]).forEach((layerName) => {
      requestVersionsRef.current[layerName] += 1;
    });
  }, []);

  const makeRequestKey = useCallback(
    (layerName: LayerName) => {
      const limit = layerName === "heatmap" ? heatmapLimit : layerLimit;
      const planKey = layerName === "enforcement" ? explicitPlanRunId ?? "latest" : "";
      return `${selectedDatasetId}:${layerName}:${riskPreset}:${limit}:${planKey}`;
    },
    [explicitPlanRunId, layerLimit, riskPreset, selectedDatasetId]
  );

  const fetchLayer = useCallback(
    async (layerName: LayerName) => {
      if (!readinessComplete || !selectedDatasetId) {
        return;
      }
      const requestKey = makeRequestKey(layerName);
      if (loadedRequestKeysRef.current.has(requestKey) || inFlightRequestKeysRef.current.has(requestKey)) {
        return;
      }

      inFlightRequestKeysRef.current.add(requestKey);
      const version = requestVersionsRef.current[layerName] + 1;
      requestVersionsRef.current[layerName] = version;
      setLayerLoading((current) => ({ ...current, [layerName]: true }));

      try {
        const commonParams = {
          datasetId: selectedDatasetId,
          riskLevels: activeRiskLevels,
          limit: layerName === "heatmap" ? heatmapLimit : layerLimit
        };
        const data = await loadCachedLayerData(requestKey, () =>
          layerName === "hotspots"
            ? api.getHotspotGeoJson(commonParams)
            : layerName === "hidden"
              ? api.getHiddenBottleneckGeoJson(commonParams)
              : layerName === "corridors"
                ? api.getCorridorGeoJson(commonParams)
                : layerName === "predictions"
                  ? api.getPredictionGeoJson(commonParams)
                  : layerName === "enforcement"
                    ? api.getEnforcementPlanGeoJson(
                        explicitPlanRunId
                          ? { planRunId: explicitPlanRunId, limit: layerLimit }
                          : { datasetId: selectedDatasetId, limit: layerLimit }
                      )
                  : api.getHeatmap(commonParams)
        );

        if (requestVersionsRef.current[layerName] !== version) {
          return;
        }

        setLayers((current) => ({ ...current, [layerName]: data }));
        loadedRequestKeysRef.current.add(requestKey);
        setError(null);
      } catch (caught) {
        if (requestVersionsRef.current[layerName] === version) {
          setError(caught instanceof ApiError ? caught.message : `Unable to load ${layerLabels[layerName]}.`);
        }
      } finally {
        inFlightRequestKeysRef.current.delete(requestKey);
        if (requestVersionsRef.current[layerName] === version) {
          setLayerLoading((current) => ({ ...current, [layerName]: false }));
        }
      }
    },
    [activeRiskLevels, explicitPlanRunId, layerLimit, makeRequestKey, readinessComplete, selectedDatasetId]
  );

  const renderPointLayer = useCallback(
    (collection: GeoJsonFeatureCollection, layerName: "hotspots" | "corridors" | "predictions" | "enforcement") => {
      const map = mapRef.current;
      const Marker = typeof window === "undefined" ? null : window.mappls?.Marker;
      if (!map || !Marker) {
        return;
      }

      if (layerName === "hotspots") {
        clearHotspotLayer();
      } else if (layerName === "corridors") {
        clearCorridorLayer();
      } else if (layerName === "enforcement") {
        clearEnforcementPlanLayer();
      } else {
        clearPredictionLayer();
      }

      collection.features.forEach((feature) => {
        const point = pointFromFeature(feature);
        if (!point) {
          return;
        }
        const selected = selectedFeatureFromGeoJson(feature, layerName);
        registerFeature(layerName, selected);
        const marker = new Marker({
          map,
          position: point,
          html: markerMarkup(selected.id, selected.riskLevel, layerName),
          popupHtml: popupHtml(selected),
          popupOptions: true,
          width: layerName === "corridors" ? 16 : layerName === "predictions" ? 28 : layerName === "enforcement" ? 28 : 24,
          height: layerName === "corridors" ? 16 : layerName === "predictions" ? 28 : layerName === "enforcement" ? 28 : 24,
          offset: [0, 0]
        });
        marker.addListener?.("click", () => setSelectedFeature(selected));
        if (layerName === "hotspots") {
          hotspotOverlaysRef.current.push(marker);
        } else if (layerName === "corridors") {
          corridorOverlaysRef.current.push(marker);
        } else if (layerName === "enforcement") {
          enforcementPlanOverlaysRef.current.push(marker);
        } else {
          predictionOverlaysRef.current.push(marker);
        }
      });
      scheduleMapResize();
    },
    [clearCorridorLayer, clearEnforcementPlanLayer, clearHotspotLayer, clearPredictionLayer, registerFeature, scheduleMapResize]
  );

  const renderHiddenLayer = useCallback(
    (collection: GeoJsonFeatureCollection) => {
      const map = mapRef.current;
      const mappls = typeof window === "undefined" ? null : window.mappls;
      if (!map || !mappls) {
        return;
      }

      clearHiddenLayer();
      collection.features.forEach((feature) => {
        const selected = selectedFeatureFromGeoJson(feature, "hidden");
        registerFeature("hidden", selected);
        const coordinates = ((feature.geometry.coordinates as number[][][])?.[0] ?? []).map((coordinate) => ({
          lng: Number(coordinate[0]),
          lat: Number(coordinate[1])
        }));
        if (coordinates.length > 0 && mappls.Polygon) {
          const polygon = new mappls.Polygon({
            map,
            paths: coordinates,
            strokeColor: "#7c3aed",
            strokeOpacity: 0.65,
            strokeWeight: 1,
            fillColor: "#8b5cf6",
            fillOpacity: 0.18
          });
          polygon.addListener?.("click", () => setSelectedFeature(selected));
          hiddenOverlaysRef.current.push(polygon);
          return;
        }

        const point = centroidFromPolygon(feature);
        if (point && mappls.Marker) {
          const marker = new mappls.Marker({
            map,
            position: point,
            html: markerMarkup(selected.id, selected.riskLevel, "hidden"),
            popupHtml: popupHtml(selected),
            popupOptions: true,
            width: 18,
            height: 18,
            offset: [0, 0]
          });
          marker.addListener?.("click", () => setSelectedFeature(selected));
          hiddenOverlaysRef.current.push(marker);
        }
      });
      scheduleMapResize();
    },
    [clearHiddenLayer, registerFeature, scheduleMapResize]
  );

  const renderHeatmapLayer = useCallback(
    (data: HeatmapResponse) => {
      const map = mapRef.current;
      const mappls = typeof window === "undefined" ? null : window.mappls;
      if (!map || !mappls) {
        return;
      }

      clearHeatmapLayer();
      if (!mappls.HeatmapLayer) {
        setHeatmapMessage(
          `Heatmap data loaded: ${formatCount(data.points.length)} weighted points. Native heatmap rendering is unavailable in this SDK instance.`
        );
        return;
      }

      heatmapLayerRef.current = new mappls.HeatmapLayer({
        map,
        data: data.points.map((point) => ({
          lat: point.lat,
          lng: point.lng,
          weight: point.weight
        })),
        opacity: 0.7,
        radius: 14,
        maxIntensity: 1,
        fitbounds: false,
        gradient1: {
          0.2: "#22c55e",
          0.45: "#facc15",
          0.7: "#f97316",
          1: "#dc2626"
        }
      });
      setHeatmapMessage(`Heatmap data loaded: ${formatCount(data.points.length)} weighted points.`);
      scheduleMapResize();
    },
    [clearHeatmapLayer, scheduleMapResize]
  );

  useEffect(() => {
    if (readinessRequestStartedRef.current) {
      return;
    }
    readinessRequestStartedRef.current = true;
    let mounted = true;

    async function loadReadiness() {
      try {
        const readiness = await loadMapReadiness();
        if (!mounted) {
          return;
        }
        setConfig(readiness.config);
        setDatasets(readiness.datasets);
        setSelectedDatasetId(readiness.datasets[0]?.id ?? "");
        setMessage("Showing top 100 high-risk zones. Use filters or Load More to view more.");
      } catch (caught) {
        if (mounted) {
          setError(caught instanceof ApiError ? caught.message : "Unable to load map readiness.");
        }
      } finally {
        if (mounted) {
          setReadinessComplete(true);
        }
      }
    }

    loadReadiness();
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    if (!publicKeyAvailable) {
      return;
    }

    let cancelled = false;
    setSdkLoading(true);
    loadMapplsSdk()
      .then((mappls) => {
        if (cancelled || mapRef.current) {
          return;
        }
        mapRef.current = new mappls.Map(mapElementId, {
          center: [12.9716, 77.5946],
          zoom: 11,
          zoomControl: true,
          location: true
        });
        setMapReady(true);
        setMessage("Mappls Web JS map initialized.");
        scheduleMapResize();
        window.setTimeout(() => {
          mapRef.current?.resize?.();
          mapRef.current?.invalidateSize?.();
        }, 250);
      })
      .catch((caught: Error) => {
        if (!cancelled) {
          setError(caught.message);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setSdkLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [mapElementId, publicKeyAvailable, scheduleMapResize]);

  useEffect(() => {
    if (!publicKeyAvailable || typeof window === "undefined") {
      return;
    }

    let resizeTimer: number | null = null;
    const handleResize = () => {
      if (resizeTimer) {
        window.clearTimeout(resizeTimer);
      }
      resizeTimer = window.setTimeout(scheduleMapResize, 120);
    };

    window.addEventListener("resize", handleResize);
    return () => {
      if (resizeTimer) {
        window.clearTimeout(resizeTimer);
      }
      window.removeEventListener("resize", handleResize);
    };
  }, [publicKeyAvailable, scheduleMapResize]);

  useEffect(() => {
    const host = typeof window === "undefined" ? null : document.getElementById(mapElementId);
    if (!host) {
      return;
    }

    const handleFeatureClick = (event: MouseEvent) => {
      const target = event.target instanceof HTMLElement ? event.target.closest<HTMLElement>("[data-map-feature-id]") : null;
      const featureId = target?.dataset.mapFeatureId;
      if (!featureId) {
        return;
      }
      const feature = featureLookupRef.current.get(featureId);
      if (feature) {
        setSelectedFeature(feature);
      }
    };

    host.addEventListener("click", handleFeatureClick);
    return () => {
      host.removeEventListener("click", handleFeatureClick);
    };
  }, [mapElementId, mapReady]);

  useEffect(() => {
    if (!readinessComplete) {
      return;
    }
    loadedRequestKeysRef.current.clear();
    inFlightRequestKeysRef.current.clear();
    bumpLayerVersions();
    setLayers(emptyLayers);
    setLayerLoading(emptyLoadingState);
    clearAllLayers();
  }, [bumpLayerVersions, clearAllLayers, explicitPlanRunId, layerLimit, readinessComplete, riskPreset, selectedDatasetId]);

  useEffect(() => {
    if (showHotspots) {
      fetchLayer("hotspots");
    } else {
      clearHotspotLayer();
    }
  }, [clearHotspotLayer, fetchLayer, showHotspots]);

  useEffect(() => {
    if (showHidden) {
      fetchLayer("hidden");
    } else {
      clearHiddenLayer();
    }
  }, [clearHiddenLayer, fetchLayer, showHidden]);

  useEffect(() => {
    if (showCorridors) {
      fetchLayer("corridors");
    } else {
      clearCorridorLayer();
    }
  }, [clearCorridorLayer, fetchLayer, showCorridors]);

  useEffect(() => {
    if (showHeatmap) {
      fetchLayer("heatmap");
    } else {
      clearHeatmapLayer();
    }
  }, [clearHeatmapLayer, fetchLayer, showHeatmap]);

  useEffect(() => {
    if (showPredictions) {
      fetchLayer("predictions");
    } else {
      clearPredictionLayer();
    }
  }, [clearPredictionLayer, fetchLayer, showPredictions]);

  useEffect(() => {
    if (showEnforcementPlan) {
      fetchLayer("enforcement");
    } else {
      clearEnforcementPlanLayer();
    }
  }, [clearEnforcementPlanLayer, fetchLayer, showEnforcementPlan]);

  useEffect(() => {
    if (mapReady && showHotspots && layers.hotspots) {
      renderPointLayer(layers.hotspots, "hotspots");
    }
  }, [layers.hotspots, mapReady, renderPointLayer, showHotspots]);

  useEffect(() => {
    if (mapReady && showHidden && layers.hidden) {
      renderHiddenLayer(layers.hidden);
    }
  }, [layers.hidden, mapReady, renderHiddenLayer, showHidden]);

  useEffect(() => {
    if (mapReady && showCorridors && layers.corridors) {
      renderPointLayer(layers.corridors, "corridors");
    }
  }, [layers.corridors, mapReady, renderPointLayer, showCorridors]);

  useEffect(() => {
    if (mapReady && showHeatmap && layers.heatmap) {
      renderHeatmapLayer(layers.heatmap);
    }
  }, [layers.heatmap, mapReady, renderHeatmapLayer, showHeatmap]);

  useEffect(() => {
    if (mapReady && showPredictions && layers.predictions) {
      renderPointLayer(layers.predictions, "predictions");
    }
  }, [layers.predictions, mapReady, renderPointLayer, showPredictions]);

  useEffect(() => {
    if (mapReady && showEnforcementPlan && layers.enforcement) {
      renderPointLayer(layers.enforcement, "enforcement");
    }
  }, [layers.enforcement, mapReady, renderPointLayer, showEnforcementPlan]);

  const hotspotCount = layers.hotspots?.features.length ?? 0;
  const hiddenCount = layers.hidden?.features.length ?? 0;
  const corridorCount = layers.corridors?.features.length ?? 0;
  const heatmapCount = layers.heatmap?.points.length ?? 0;
  const predictionCount = layers.predictions?.features.length ?? 0;
  const enforcementCount = layers.enforcement?.features.length ?? 0;
  const noSpatialData =
    readinessComplete &&
    Boolean(selectedDatasetId) &&
    !layerLoading.hotspots &&
    showHotspots &&
    layers.hotspots?.features.length === 0;

  return (
    <div className="space-y-4">
      {error ? (
        <Alert className="border-amber-200 bg-amber-50">
          <AlertTriangle className="h-4 w-4" />
          <AlertTitle>Map layer status</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}

      {publicKeyAvailable ? (
        <section className="mappls-map-frame relative h-[720px] min-h-[640px] w-full overflow-hidden rounded-xl border bg-slate-50 shadow-sm">
          <div id={mapElementId} className="mappls-map-host" />

          <div className="absolute left-4 top-4 z-10 w-[min(320px,calc(100%-2rem))] rounded-xl border bg-white/95 p-4 shadow-lg backdrop-blur">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 text-sm font-semibold text-slate-950">
                  <MapPinned className="h-4 w-4 text-primary" />
                  CurbFlow Map Intelligence
                </div>
                <p className="mt-1 text-xs leading-5 text-muted-foreground">
                  For performance, CurbFlow loads the highest-risk layers first.
                </p>
              </div>
              <Badge variant={config?.configured ? "success" : "warning"}>
                {config?.configured ? "Mappls ready" : "Mappls check"}
              </Badge>
            </div>

            <div className="mt-4 space-y-3">
              <label className="block text-xs font-medium text-muted-foreground">
                Dataset
                <select
                  value={selectedDatasetId}
                  onChange={(event) => setSelectedDatasetId(event.target.value)}
                  className="mt-1 h-9 w-full rounded-md border bg-background px-2 text-sm text-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring"
                >
                  <option value="">Latest spatial dataset</option>
                  {datasets.map((dataset) => (
                    <option key={dataset.id} value={dataset.id}>
                      {dataset.original_filename}
                    </option>
                  ))}
                </select>
              </label>

              <div className="grid grid-cols-2 gap-2">
                <label className="block text-xs font-medium text-muted-foreground">
                  Risk
                  <select
                    value={riskPreset}
                    onChange={(event) => setRiskPreset(event.target.value as RiskPreset)}
                    className="mt-1 h-9 w-full rounded-md border bg-background px-2 text-sm text-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  >
                    {riskPresetOptions.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="block text-xs font-medium text-muted-foreground">
                  Limit
                  <select
                    value={layerLimit}
                    onChange={(event) => setLayerLimit(Number(event.target.value))}
                    className="mt-1 h-9 w-full rounded-md border bg-background px-2 text-sm text-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  >
                    {[100, 250, 500].map((limit) => (
                      <option key={limit} value={limit}>
                        {limit}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <div className="rounded-lg border bg-slate-50 p-3">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.14em] text-muted-foreground">
                  <SlidersHorizontal className="h-3.5 w-3.5" />
                  Layers
                </div>
                <div className="mt-3 space-y-2 text-sm">
                  <label className="flex items-center justify-between gap-3">
                    <span className="flex items-center gap-2">
                      <Flame className="h-4 w-4 text-orange-500" />
                      Junction Hotspots
                    </span>
                    <input type="checkbox" checked={showHotspots} onChange={(event) => setShowHotspots(event.target.checked)} />
                  </label>
                  <label className="flex items-center justify-between gap-3">
                    <span className="flex items-center gap-2">
                      <SquareStack className="h-4 w-4 text-violet-500" />
                      Hidden Bottlenecks
                    </span>
                    <input type="checkbox" checked={showHidden} onChange={(event) => setShowHidden(event.target.checked)} />
                  </label>
                  <label className="flex items-center justify-between gap-3">
                    <span className="flex items-center gap-2">
                      <Route className="h-4 w-4 text-blue-600" />
                      Corridors
                    </span>
                    <input type="checkbox" checked={showCorridors} onChange={(event) => setShowCorridors(event.target.checked)} />
                  </label>
                  <label className="flex items-center justify-between gap-3">
                    <span className="flex items-center gap-2">
                      <Layers className="h-4 w-4 text-slate-600" />
                      Heatmap
                    </span>
                    <input type="checkbox" checked={showHeatmap} onChange={(event) => setShowHeatmap(event.target.checked)} />
                  </label>
                  <label className="flex items-center justify-between gap-3">
                    <span className="flex items-center gap-2">
                      <Sparkles className="h-4 w-4 text-red-600" />
                      Predicted Risk
                    </span>
                    <input type="checkbox" checked={showPredictions} onChange={(event) => setShowPredictions(event.target.checked)} />
                  </label>
                  <label className="flex items-center justify-between gap-3">
                    <span className="flex items-center gap-2">
                      <BadgeCheck className="h-4 w-4 text-blue-700" />
                      Enforcement Plan
                    </span>
                    <input type="checkbox" checked={showEnforcementPlan} onChange={(event) => setShowEnforcementPlan(event.target.checked)} />
                  </label>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="rounded-md border bg-background p-2">
                  <p className="font-mono text-lg font-semibold">{formatCount(hotspotCount)}</p>
                  <p className="text-[11px] text-muted-foreground">Junctions</p>
                </div>
                <div className="rounded-md border bg-background p-2">
                  <p className="font-mono text-lg font-semibold">{formatCount(hiddenCount)}</p>
                  <p className="text-[11px] text-muted-foreground">Hidden</p>
                </div>
                <div className="rounded-md border bg-background p-2">
                  <p className="font-mono text-lg font-semibold">{formatCount(corridorCount)}</p>
                  <p className="text-[11px] text-muted-foreground">Corridors</p>
                </div>
                <div className="rounded-md border bg-background p-2">
                  <p className="font-mono text-lg font-semibold">{formatCount(heatmapCount)}</p>
                  <p className="text-[11px] text-muted-foreground">Heat</p>
                </div>
                <div className="rounded-md border bg-background p-2">
                  <p className="font-mono text-lg font-semibold">{formatCount(predictionCount)}</p>
                  <p className="text-[11px] text-muted-foreground">Pred</p>
                </div>
                <div className="rounded-md border bg-background p-2">
                  <p className="font-mono text-lg font-semibold">{formatCount(enforcementCount)}</p>
                  <p className="text-[11px] text-muted-foreground">Plan</p>
                </div>
              </div>
            </div>
          </div>

          <div className="absolute bottom-4 left-4 z-10 max-w-[min(360px,calc(100%-2rem))] rounded-xl border bg-white/95 p-3 shadow-lg backdrop-blur">
            <div className="grid grid-cols-2 gap-x-4 gap-y-2 text-xs">
              {Object.entries(riskStyles).map(([riskLevel, style]) => (
                <div key={riskLevel} className="flex items-center gap-2">
                  <span className="h-3 w-3 rounded-full border-2 border-white shadow" style={{ backgroundColor: style.color }} />
                  {style.label}
                </div>
              ))}
              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-sm border border-violet-500 bg-violet-500/30" />
                Hidden Bottleneck
              </div>
              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-sm bg-blue-600" />
                Corridor
              </div>
              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-full border-2 border-red-500 bg-white shadow" />
                Predicted Future Risk
              </div>
              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rotate-45 border-2 border-white bg-blue-700 shadow" />
                Enforcement Plan
              </div>
            </div>
          </div>

          <div className="absolute right-4 top-4 z-10 max-w-[min(340px,calc(100%-2rem))] rounded-xl border bg-white/95 p-3 shadow-lg backdrop-blur">
            <div className="flex items-start gap-2">
              {isAnyLayerLoading ? <Loader2 className="mt-0.5 h-4 w-4 animate-spin text-primary" /> : <MapPinned className="mt-0.5 h-4 w-4 text-primary" />}
              <div>
                <p className="text-sm font-medium text-slate-950">
                  {selectedDataset ? selectedDataset.original_filename : "Spatial Intelligence Map"}
                </p>
                <p className="mt-1 text-xs leading-5 text-muted-foreground">
                  {message ?? "Showing top 100 high-risk junction hotspots."}
                </p>
                {showEnforcementPlan && layers.enforcement ? (
                  <p className="mt-1 text-xs leading-5 text-muted-foreground">
                    {explicitPlanRunId ? `Selected Enforcement Plan: ${explicitPlanRunId.slice(0, 8)}` : "Latest Completed Enforcement Plan loaded."}
                  </p>
                ) : null}
                {heatmapMessage ? <p className="mt-1 text-xs leading-5 text-muted-foreground">{heatmapMessage}</p> : null}
              </div>
            </div>
          </div>

          {selectedFeature ? (
            <aside className="absolute bottom-4 right-4 z-10 w-[min(340px,calc(100%-2rem))] rounded-xl border bg-white/95 p-4 shadow-lg backdrop-blur">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <Badge
                    variant={
                      selectedFeature.riskLevel === "critical" || selectedFeature.riskLevel === "urgent_priority"
                        ? "critical"
                        : selectedFeature.riskLevel === "high" || selectedFeature.riskLevel === "high_priority"
                          ? "warning"
                          : "secondary"
                    }
                  >
                    {selectedFeature.riskLevel.replaceAll("_", " ")}
                  </Badge>
                  <h3 className="mt-2 text-sm font-semibold leading-5 text-slate-950">{selectedFeature.displayName}</h3>
                </div>
                <Button variant="ghost" size="icon" onClick={() => setSelectedFeature(null)} aria-label="Close selected feature">
                  <X />
                </Button>
              </div>
              <dl className="mt-3 grid grid-cols-2 gap-3 text-xs">
                <div>
                  <dt className="text-muted-foreground">
                    {selectedFeature.layerName === "predictions" ? "PICS-F" : selectedFeature.layerName === "enforcement" ? "EPS" : "Risk score"}
                  </dt>
                  <dd className="font-mono font-semibold">{formatScore(selectedFeature.riskScore)}</dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">
                    {selectedFeature.layerName === "predictions" || selectedFeature.layerName === "enforcement" ? "Predicted count" : "Records"}
                  </dt>
                  <dd className="font-mono font-semibold">{formatCount(selectedFeature.totalRecords)}</dd>
                </div>
                {selectedFeature.layerName === "predictions" || selectedFeature.layerName === "enforcement" ? (
                  <>
                    <div>
                      <dt className="text-muted-foreground">Confidence</dt>
                      <dd className="font-mono font-semibold">{formatScore(selectedFeature.confidenceScore)}%</dd>
                    </div>
                    <div>
                      <dt className="text-muted-foreground">Peak window</dt>
                      <dd className="font-medium">{selectedFeature.peakWindowLabel ?? "Not available"}</dd>
                    </div>
                    {selectedFeature.layerName === "enforcement" ? (
                      <>
                        <div>
                          <dt className="text-muted-foreground">Planning unit</dt>
                          <dd className="font-medium">{selectedFeature.unitLabel ?? "Not available"}</dd>
                        </div>
                        <div>
                          <dt className="text-muted-foreground">Unit rank</dt>
                          <dd className="font-mono font-semibold">
                            {selectedFeature.rankWithinUnit ? `#${selectedFeature.rankWithinUnit}` : "Not available"}
                          </dd>
                        </div>
                      </>
                    ) : null}
                  </>
                ) : (
                  <>
                    <div>
                      <dt className="text-muted-foreground">Active days</dt>
                      <dd className="font-mono font-semibold">{formatCount(selectedFeature.activeDays)}</dd>
                    </div>
                    <div>
                      <dt className="text-muted-foreground">Morning peak</dt>
                      <dd className="font-mono font-semibold">{formatShare(selectedFeature.morningPeakShare)}</dd>
                    </div>
                  </>
                )}
                <div>
                  <dt className="text-muted-foreground">Police station</dt>
                  <dd className="font-medium">{selectedFeature.policeStation ?? "Not available"}</dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">Type</dt>
                  <dd className="font-medium">{selectedFeature.hotspotType}</dd>
                </div>
              </dl>
              {selectedFeature.layerName === "enforcement" && selectedFeature.actionLabel ? (
                <p className="mt-3 rounded-md border bg-slate-50 p-2 text-xs leading-5 text-muted-foreground">
                  Action: {selectedFeature.actionLabel.replaceAll("_", " ")}
                  {selectedFeature.sequenceOrder ? `, sequence #${selectedFeature.sequenceOrder}` : ""}
                </p>
              ) : null}
              {(selectedFeature.layerName === "predictions" || selectedFeature.layerName === "enforcement") && selectedFeature.recommendationText ? (
                <p className="mt-3 rounded-md border bg-slate-50 p-2 text-xs leading-5 text-muted-foreground">
                  {selectedFeature.recommendationText}
                </p>
              ) : null}
              <Button asChild variant="outline" size="sm" className="mt-4 w-full">
                <Link href={selectedFeature.detailHref}>View details</Link>
              </Button>
            </aside>
          ) : null}

          {noSpatialData ? (
            <div className="absolute inset-x-4 top-1/2 z-10 mx-auto max-w-md -translate-y-1/2 rounded-xl border bg-white/95 p-4 text-center shadow-lg">
              <p className="text-sm font-semibold text-slate-950">No spatial intelligence found for this dataset.</p>
              <p className="mt-1 text-sm text-muted-foreground">Generate spatial intelligence from Data Quality first.</p>
            </div>
          ) : null}

          {isAnyLayerLoading ? (
            <div className="absolute inset-0 z-[5] pointer-events-none flex items-center justify-center bg-white/20">
              <div className="flex items-center gap-2 rounded-md border bg-white/95 px-3 py-2 text-sm shadow-sm">
                <Loader2 className="h-4 w-4 animate-spin" />
                Loading map intelligence
              </div>
            </div>
          ) : null}

          <p className="absolute bottom-3 right-3 z-10 rounded-md bg-white/90 px-2 py-1 text-xs font-medium uppercase tracking-[0.16em] text-muted-foreground">
            Powered by Mappls
          </p>
        </section>
      ) : (
        <MapPlaceholder message="Mappls static key is not configured. Add NEXT_PUBLIC_MAPPLS_STATIC_KEY in apps/web/.env.local." />
      )}
    </div>
  );
}
