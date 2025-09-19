import { apiFetch } from "./auth";
const BASE = "/diario-emocional";

export const listEntries = async (pacienteId, search = "") => {
  const qs = new URLSearchParams();
  if (pacienteId) qs.set("paciente_id", pacienteId);
  if (search) qs.set("search", search);
  const res = await apiFetch(`${BASE}/?${qs.toString()}`);
  if (!res.ok) throw new Error("No se pudo listar entradas");
  return res.json();
};

export const createEntry = async (payload) => {
  const res = await apiFetch(`${BASE}/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("No se pudo crear la entrada");
  return res.json();
};

export const updateEntry = async (id, payload) => {
  const res = await apiFetch(`${BASE}/${id}/`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("No se pudo actualizar la entrada");
  return res.json();
};

export const deleteEntry = async (id) => {
  const res = await apiFetch(`${BASE}/${id}/`, { method: "DELETE" });
  if (!res.ok) throw new Error("No se pudo eliminar la entrada");
  return true;
};
