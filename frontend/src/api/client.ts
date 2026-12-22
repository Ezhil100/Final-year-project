import { appConfig } from "@/config/app.config";
import { client } from "@/api/sdk/client.gen";

/** Centralized API client configuration. Feature services call the
 * generated SDK (src/api/sdk) through this base URL — never hardcode
 * URLs in components or feature hooks. */
export const apiClientConfig = {
  baseUrl: appConfig.apiBaseUrl,
} as const;

client.setConfig({ baseUrl: apiClientConfig.baseUrl });
