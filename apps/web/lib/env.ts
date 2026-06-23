export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

export const MAP_PROVIDER = process.env.NEXT_PUBLIC_MAP_PROVIDER ?? "mappls";

export const MAPPLS_STATIC_KEY = process.env.NEXT_PUBLIC_MAPPLS_STATIC_KEY ?? "";

export const MAPPLS_WEB_SDK_VERSION =
  process.env.NEXT_PUBLIC_MAPPLS_WEB_SDK_VERSION ?? "3.0";

export const MAPPLS_MAP_LAYER = process.env.NEXT_PUBLIC_MAPPLS_MAP_LAYER ?? "vector";
