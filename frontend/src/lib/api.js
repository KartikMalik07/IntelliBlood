/**
 * src/lib/api.js
 * Centralised API base URL.
 * In dev: proxied through Vite to localhost:8000
 * In production: set VITE_API_URL to your Render backend URL
 */

export const API_BASE = import.meta.env.VITE_API_URL
  ? import.meta.env.VITE_API_URL.replace(/\/$/, '')   // strip trailing slash
  : ''                                                  // dev: relative (Vite proxy)

/**
 * Convenience wrapper for fetch that prepends API_BASE.
 */
export function apiFetch(path, options) {
  return fetch(`${API_BASE}${path}`, options)
}
