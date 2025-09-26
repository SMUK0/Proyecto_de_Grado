// src/services/diario.js
import { apiFetch } from "./auth";

const BASE = "/diario-emocional";

/**
 * Lista entradas del diario emocional.
 * Normaliza la respuesta: si el backend responde paginado
 * ({results: [...]}) devuelve results; si responde un array directo,
 * devuelve ese array tal cual.
 */
export const listEntries = async (pacienteId, search = "") => {
  const qs = new URLSearchParams();
  if (pacienteId) qs.set("paciente_id", pacienteId);
  if (search) qs.set("search", search);

  const res = await apiFetch(`${BASE}/?${qs.toString()}`);
  if (!res.ok) throw new Error("No se pudo listar entradas");

  const data = await res.json();
  return Array.isArray(data) ? data : (data.results ?? []);
};

/**
 * Crea una nueva entrada del diario.
 * payload esperado:
 * { paciente: <id> (opcional si el backend lo mapea), titulo?: string, contenido?: string }
 */
export const createEntry = async (payload) => {
  const res = await apiFetch(`${BASE}/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("No se pudo crear la entrada");
  return res.json();
};

/**
 * Actualiza parcialmente una entrada del diario.
 * payload: { titulo?, contenido? }
 */
export const updateEntry = async (id, payload) => {
  const res = await apiFetch(`${BASE}/${id}/`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("No se pudo actualizar la entrada");
  return res.json();
};

/**
 * Elimina una entrada del diario.
 */
export const deleteEntry = async (id) => {
  const res = await apiFetch(`${BASE}/${id}/`, { method: "DELETE" });
  if (!res.ok) throw new Error("No se pudo eliminar la entrada");
  return true;
};
