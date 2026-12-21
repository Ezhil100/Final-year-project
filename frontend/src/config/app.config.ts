/** Centralized frontend configuration — env-driven, never scattered. */
export const appConfig = {
  appName: "Evidence-Aware Intelligent File Management",
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000",
} as const;
