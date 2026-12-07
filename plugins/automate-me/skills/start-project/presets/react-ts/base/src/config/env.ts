const rawApiUrl = import.meta.env.VITE_API_URL;

export const config = {
  apiUrl:
    typeof rawApiUrl === "string" && rawApiUrl.length > 0
      ? rawApiUrl
      : "http://localhost:3000",
} as const;

export const apiUrl = config.apiUrl;
