// src/services/auth.js
const API = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api";

export async function login(identifier, password) {
  const res = await fetch(`${API}/auth/token/`, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({ username: identifier, password })
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || "Credenciales inválidas");
  }
  localStorage.setItem("access", data.access);
  localStorage.setItem("refresh", data.refresh);
  return data;
}

export function logout() {
  localStorage.removeItem("access");
  localStorage.removeItem("refresh");
  // limpia posibles metadatos de sesión
  localStorage.removeItem("psicologo_id");
  localStorage.removeItem("paciente_id");
  // opcional: redirige
  if (location.pathname !== "/login") {
    location.replace("/login");
  }
}

export const getAccess = () => localStorage.getItem("access");
export const getRefresh = () => localStorage.getItem("refresh");

export async function refreshToken() {
  const refresh = getRefresh();
  if (!refresh) throw new Error("No refresh token");
  const res = await fetch(`${API}/auth/token/refresh/`, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({ refresh })
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || !data.access) {
    throw new Error(data.detail || "Refresh inválido");
  }
  localStorage.setItem("access", data.access);
  return data.access;
}

/**
 * apiFetch: añade Authorization y reintenta una vez si el token está vencido
 */
export async function apiFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const addAuth = (token) => token ? { ...headers, Authorization: `Bearer ${token}` } : headers;

  // 1) primer intento con access token actual (si existe)
  let access = getAccess();
  let res = await fetch(`${API}${path}`, { ...options, headers: addAuth(access) });

  // 2) ¿401 o token_not_valid? intentamos refrescar UNA vez y reintentar
  if (res.status === 401) {
    try {
      // intenta leer el detalle (si viene)
      const clone = res.clone();
      const json = await clone.json().catch(() => ({}));
      const tokenInvalid =
        json?.code === "token_not_valid" ||
        json?.detail?.toLowerCase?.().includes("token") ||
        json?.detail?.toLowerCase?.().includes("credentials");

      if (tokenInvalid || true) {
        access = await refreshToken(); // lanza si falla
        res = await fetch(`${API}${path}`, { ...options, headers: addAuth(access) });
      }
    } catch (e) {
      // refresh falló: cerramos sesión y devolvemos el 401 original
      logout();
      throw new Error("Tu sesión expiró. Vuelve a iniciar sesión.");
    }
  }

  // 3) si sigue siendo 401, cerramos sesión para evitar loops
  if (res.status === 401) {
    logout();
    throw new Error("No autorizado. Vuelve a iniciar sesión.");
  }

  return res;
}
