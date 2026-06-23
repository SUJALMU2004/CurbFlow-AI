"use client";

import {
  MAPPLS_MAP_LAYER,
  MAPPLS_STATIC_KEY,
  MAPPLS_WEB_SDK_VERSION
} from "@/lib/env";

type MapplsMarkerOptions = {
  map: unknown;
  position: { lat: number; lng: number };
  class?: string;
  height?: number;
  html?: string;
  icon?: string;
  id?: string;
  offset?: [number, number];
  popupHtml?: string;
  popupOptions?: boolean | Record<string, unknown>;
  width?: number;
};

type MapplsPolygonOptions = {
  map: unknown;
  paths: Array<{ lat: number; lng: number }>;
  strokeColor?: string;
  strokeOpacity?: number;
  strokeWeight?: number;
  fillColor?: string;
  fillOpacity?: number;
};

type MapplsHeatmapOptions = {
  map: unknown;
  data: Array<{ lat: number; lng: number; weight?: number }>;
  opacity?: number;
  radius?: number;
  maxIntensity?: number;
  fitbounds?: boolean;
  gradient1?: Record<number, string>;
};

type MapplsOverlay = {
  addListener?: (eventName: string, callback: () => void) => void;
  remove?: () => void;
};

export type MapplsGlobal = {
  Map: new (elementId: string, options: Record<string, unknown>) => {
    invalidateSize?: () => void;
    remove?: () => void;
    resize?: () => void;
    setCenter?: (position: { lat: number; lng: number }) => void;
  };
  HeatmapLayer?: new (options: MapplsHeatmapOptions) => MapplsOverlay;
  Marker?: new (options: MapplsMarkerOptions) => MapplsOverlay;
  Polygon?: new (options: MapplsPolygonOptions) => MapplsOverlay;
};

declare global {
  interface Window {
    mappls?: MapplsGlobal;
  }
}

let mapplsPromise: Promise<MapplsGlobal> | null = null;

export function hasPublicMapplsKey(): boolean {
  return Boolean(MAPPLS_STATIC_KEY.trim());
}

export function loadMapplsSdk(): Promise<MapplsGlobal> {
  if (typeof window === "undefined") {
    return Promise.reject(new Error("Mappls SDK can only be loaded in the browser."));
  }
  if (window.mappls) {
    return Promise.resolve(window.mappls);
  }
  if (!hasPublicMapplsKey()) {
    return Promise.reject(new Error("NEXT_PUBLIC_MAPPLS_STATIC_KEY is not configured."));
  }
  if (mapplsPromise) {
    return mapplsPromise;
  }

  const existingScript = document.querySelector<HTMLScriptElement>("script[data-mappls-sdk='web-js']");
  mapplsPromise = new Promise<MapplsGlobal>((resolve, reject) => {
    const handleReady = () => {
      if (window.mappls) {
        resolve(window.mappls);
      } else {
        reject(new Error("Mappls SDK loaded but did not expose window.mappls."));
      }
    };

    if (existingScript) {
      existingScript.addEventListener("load", handleReady, { once: true });
      existingScript.addEventListener("error", () => reject(new Error("Mappls SDK failed to load.")), {
        once: true
      });
      return;
    }

    const script = document.createElement("script");
    const params = new URLSearchParams({
      v: MAPPLS_WEB_SDK_VERSION,
      layer: MAPPLS_MAP_LAYER,
      access_token: MAPPLS_STATIC_KEY
    });
    script.src = `https://sdk.mappls.com/map/sdk/web?${params.toString()}`;
    script.async = true;
    script.defer = true;
    script.dataset.mapplsSdk = "web-js";
    script.addEventListener("load", handleReady, { once: true });
    script.addEventListener("error", () => reject(new Error("Mappls SDK failed to load.")), {
      once: true
    });
    document.head.appendChild(script);
  });

  return mapplsPromise;
}
