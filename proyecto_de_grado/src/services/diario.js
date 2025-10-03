// src/services/diario.js

import { apiFetch } from "./auth";
 
const BASE = "/diario-emocional";
 
async function readError(res, fallback = "Error de red") {

  try {

    const data = await res.json();

    if (typeof data === "string") return data;

    if (data?.detail) return data.detail;

    const msg = Object.entries(data || {})

      .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(", ") : v}`)

      .join(" · ");

    return msg || fallback;

  } catch {

    return fallback;

  }

}
 
export const listEntries = async (pacienteId, search = "") => {

  const qs = new URLSearchParams();

  if (pacienteId) qs.set("paciente_id", pacienteId);

  if (search) qs.set("search", search);
 
  const res = await apiFetch(`${BASE}/?${qs.toString()}`);

  if (!res.ok) throw new Error(await readError(res, "No se pudo listar entradas"));
 
  const data = await res.json();

  return Array.isArray(data) ? data : (data.results ?? []);

};
 
/**

* Crea nueva entrada.

* ACEPTA: payload { paciente?, paciente_id?, titulo?, contenido? }

* ENVÍA:

*  - Query: ?paciente_id=...

*  - Body:  paciente, paciente_id, y alias (titulo_dia, descripcion)

*/

export const createEntry = async (payload = {}) => {

  const pid = payload.paciente_id ?? payload.paciente ?? null;
 
  const qs = new URLSearchParams();

  if (pid) qs.set("paciente_id", pid);
 
  const body = {

    ...payload,

    // aseguramos ambos nombres para backend flex

    paciente: pid ?? payload.paciente,

    paciente_id: pid ?? payload.paciente_id,

    titulo_dia:

      payload.titulo !== undefined ? payload.titulo : payload.titulo_dia,

    descripcion:

      payload.contenido !== undefined ? payload.contenido : payload.descripcion,

  };
 
  const res = await apiFetch(`${BASE}/?${qs.toString()}`, {

    method: "POST",

    headers: { "Content-Type": "application/json" },

    body: JSON.stringify(body),

  });

  if (!res.ok) throw new Error(await readError(res, "No se pudo crear la entrada"));

  return res.json();

};
 
/**

* Actualiza entrada. Envía alias por compatibilidad.

*/

export const updateEntry = async (id, payload = {}) => {

  const body = {

    ...payload,

    titulo_dia:

      payload.titulo !== undefined ? payload.titulo : payload.titulo_dia,

    descripcion:

      payload.contenido !== undefined ? payload.contenido : payload.descripcion,

  };
 
  const res = await apiFetch(`${BASE}/${id}/`, {

    method: "PATCH",

    headers: { "Content-Type": "application/json" },

    body: JSON.stringify(body),

  });

  if (!res.ok) throw new Error(await readError(res, "No se pudo actualizar la entrada"));

  return res.json();

};
 
export const deleteEntry = async (id) => {

  const res = await apiFetch(`${BASE}/${id}/`, { method: "DELETE" });

  if (!res.ok) throw new Error(await readError(res, "No se pudo eliminar la entrada"));

  return true;

};

 