/** Base URL of the Django backend, without a trailing slash. */
export function apiBaseUrl(): string {
  const fromEnv = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  if (fromEnv) return fromEnv.replace(/\/+$/, "");

  // Runtime fallback for Render when the env var was not baked at build time.
  if (typeof window !== "undefined") {
    const { hostname, protocol } = window.location;
    if (hostname.includes("meta-ads-web") && hostname.endsWith(".onrender.com")) {
      return "https://meta-ads-api-yx0j.onrender.com";
    }
    if (hostname === "localhost" || hostname === "127.0.0.1") {
      return "http://127.0.0.1:8000";
    }
    if (protocol === "https:" || protocol === "http:") {
      return `${protocol}//${hostname}:8000`;
    }
  }

  return "http://127.0.0.1:8000";
}
