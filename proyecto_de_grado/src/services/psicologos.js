// src/services/psicologos.js
import { apiFetch } from "./auth";

/** Obtiene el id del psicólogo guardado tras el login (si existe) */
export const getPsicologoIdFromStorage = () =>
  Number(localStorage.getItem("psicologo_id") || 0);

/**
 * Agenda semanal del psicólogo
 * @param {number|string} psicologoId
 * @param {string} startISO - (opcional) fecha inicio ISO (YYYY-MM-DD)
 */
export const getAgendaSemana = async (psicologoId, startISO = "") => {
  const id = psicologoId || getPsicologoIdFromStorage();
  const url = `/psicologos/agenda/?psicologo_id=${id}${
    startISO ? `&start=${startISO}` : ""
  }`;
  const res = await apiFetch(url);
  if (!res.ok) throw new Error("No se pudo cargar la agenda");
  return res.json();
};

/** Citas sugeridas para el psicólogo */
export const getCitasSugeridas = async (psicologoId) => {
  const id = psicologoId || getPsicologoIdFromStorage();
  const res = await apiFetch(`/citas/sugeridas/?psicologo_id=${id}`);
  if (!res.ok) throw new Error("No se pudieron obtener sugerencias");
  return res.json();
};

/**
 * Crear una cita
 * payload (ejemplo):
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
    let msg = "No se pudo crear la cita.";
    try {
      const j = JSON.parse(text);
      msg = Object.entries(j)
        .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(", ") : v}`)
        .join(" · ");
    } catch {}
    throw new Error(msg);
  }
  return JSON.parse(text);
};

/**
 * Crear paciente desde el panel del psicólogo
 * Si no envías `psicologo` en payload, el backend intentará inferirlo por el usuario.
 */
export const crearPaciente = async (payload) => {
  const res = await apiFetch(`/pacientes/crear/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const text = await res.text();
  if (!res.ok) {
    let msg = "No se pudo crear el paciente.";
    try {
      const j = JSON.parse(text);
      // Aplanar errores del DRF: {campo: ["err1","err2"], ...}
      msg = Object.entries(j)
        .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(", ") : v}`)
        .join(" · ");
    } catch {}
    throw new Error(msg);
  }
  return JSON.parse(text);
};

/** Diarios emocionales visibles para el psicólogo */
export const getDiarios = async (psicologoId) => {
  const id = psicologoId || getPsicologoIdFromStorage();
  const res = await apiFetch(`/psicologos/diarios/?psicologo_id=${id}`);
  if (!res.ok) throw new Error("No se pudieron cargar los diarios");
  return res.json();
};

/** Sesiones del psicólogo */
export const getSesiones = async (psicologoId) => {
  const id = psicologoId || getPsicologoIdFromStorage();
  const res = await apiFetch(`/psicologos/sesiones/?psicologo_id=${id}`);
  if (!res.ok) throw new Error("No se pudieron cargar las sesiones");
  return res.json();
};

/**
 * 🔎 Buscar pacientes por nombre/apellido/email/celular
 * Requiere que el PacienteViewSet tenga SearchFilter habilitado en el backend.
 */
export const buscarPacientesPorNombre = async (q) => {
  const res = await apiFetch(`/pacientes/?search=${encodeURIComponent(q)}`);
  if (!res.ok) throw new Error("No se pudo buscar pacientes");
  return res.json();
};
