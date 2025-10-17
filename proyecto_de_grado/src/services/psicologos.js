// src/services/psicologos.js
import { apiFetch } from "./auth";

/** Lee el id del psicólogo guardado después del login */
export const getPsicologoIdFromStorage = () =>
  Number(localStorage.getItem("psicologo_id") || 0) || null;

/** Aplana errores típicos de DRF a un string legible */
const stringifyDRFError = (text) => {
  try {
    const j = JSON.parse(text);
    if (typeof j === "string") return j;
    if (Array.isArray(j)) return j.join(" · ");
    return Object.entries(j)
      .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(", ") : String(v)}`)
      .join(" · ");
  } catch {
    return text || "Error inesperado";
  }
};

/**
 * Agenda semanal del psicólogo
 * @param {number|string|null} psicologoId
 * @param {string} startISO (YYYY-MM-DD) opcional
 */
export const getAgendaSemana = async (psicologoId, startISO = "") => {
  const id = psicologoId || getPsicologoIdFromStorage();
  const url = `/psicologos/agenda/?psicologo_id=${encodeURIComponent(id)}${
    startISO ? `&start=${encodeURIComponent(startISO)}` : ""
  }`;
  const res = await apiFetch(url);
  if (!res.ok) throw new Error("No se pudo cargar la agenda");
  return res.json();
};

/** Citas sugeridas para el psicólogo (siguiente semana, ventanas de 1h) */
export const getCitasSugeridas = async (psicologoId) => {
  const id = psicologoId || getPsicologoIdFromStorage();
  const res = await apiFetch(`/citas/sugeridas/?psicologo_id=${encodeURIComponent(id)}`);
  if (!res.ok) throw new Error("No se pudieron obtener sugerencias");
  return res.json();
};

/**
 * Crear una cita
 * payload ejemplo:
 * { paciente: 1, psicologo: 2, fecha_hora: "2025-09-15T14:00:00", estado: "pendiente" }
 */
export const crearCita = async (payload) => {
  const res = await apiFetch(`/citas/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const text = await res.text();
  if (!res.ok) {
    throw new Error(stringifyDRFError(text) || "No se pudo crear la cita.");
  }
  return text ? JSON.parse(text) : {};
};

/**
 * Crear paciente desde el panel del psicólogo
 * Si no envías `psicologo` en payload, el backend intenta inferirlo por el usuario.
 * Devuelve el JSON del paciente creado (para mostrar alerta con nombre/apellido).
 */
export const crearPaciente = async (payload) => {
  const res = await apiFetch(`/pacientes/crear/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const text = await res.text();
  if (!res.ok) {
    throw new Error(stringifyDRFError(text) || "No se pudo crear el paciente.");
  }
  return text ? JSON.parse(text) : {};
};

/** Diarios emocionales visibles para el psicólogo (resp: {results: [...]}) */
export const getDiarios = async (psicologoId) => {
  const id = psicologoId || getPsicologoIdFromStorage();
  const res = await apiFetch(`/psicologos/diarios/?psicologo_id=${encodeURIComponent(id)}`);
  if (!res.ok) throw new Error("No se pudieron cargar los diarios");
  return res.json();
};

/** Sesiones del psicólogo (resp: {results: [...]}) */
export const getSesiones = async (psicologoId) => {
  const id = psicologoId || getPsicologoIdFromStorage();
  const res = await apiFetch(`/psicologos/sesiones/?psicologo_id=${encodeURIComponent(id)}`);
  if (!res.ok) throw new Error("No se pudieron cargar las sesiones");
  return res.json();
};

/**
 * 🔎 Buscar pacientes por nombre/apellido/celular (SearchFilter en el ViewSet)
 */
export const buscarPacientesPorNombre = async (q) => {
  const res = await apiFetch(`/pacientes/?search=${encodeURIComponent(q)}`);
  if (!res.ok) throw new Error("No se pudo buscar pacientes");
  return res.json();
};
