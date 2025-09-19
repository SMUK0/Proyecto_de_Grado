// src/services/psicologo.js
import { apiFetch } from "./auth";

/**
 * Agenda semanal del psicólogo
 * @param {number|string} psicologoId
 * @param {string} startISO - (opcional) fecha inicio ISO (YYYY-MM-DD)
 */
export const getAgendaSemana = async (psicologoId, startISO = "") =>
  (await apiFetch(
    `/psicologos/agenda/?psicologo_id=${psicologoId}${startISO ? `&start=${startISO}` : ""}`
  )).json();

/**
 * Citas sugeridas para el psicólogo
 */
export const getCitasSugeridas = async (psicologoId) =>
  (await apiFetch(`/citas/sugeridas/?psicologo_id=${psicologoId}`)).json();

/**
 * Crear una cita
 * payload esperado (ejemplo):
 * { paciente: 1, psicologo: 2, fecha_hora: "2025-09-15T14:00:00", estado: "pendiente" }
 */
export const crearCita = async (payload) => {
  const res = await apiFetch(`/citas/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("No se pudo crear la cita");
  return res.json();
};

/**
 * Crear paciente desde el panel del psicólogo
 */
export const crearPaciente = async (payload) => {
  const res = await apiFetch(`/pacientes/crear/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("No se pudo crear el paciente");
  return res.json();
};

/**
 * Diarios emocionales visibles para el psicólogo
 */
export const getDiarios = async (psicologoId) =>
  (await apiFetch(`/psicologos/diarios/?psicologo_id=${psicologoId}`)).json();

/**
 * Sesiones del psicólogo
 */
export const getSesiones = async (psicologoId) =>
  (await apiFetch(`/psicologos/sesiones/?psicologo_id=${psicologoId}`)).json();

/**
 * 🔎 Buscar pacientes por nombre/apellido/email/celular
 * Requiere que el PacienteViewSet tenga SearchFilter habilitado en el backend.
 *
 * Uso:
 *   const lista = await buscarPacientesPorNombre("Juan");
 *   // lista -> [{id, nombre, apellido, ...}, ...]
 */
export const buscarPacientesPorNombre = async (q) => {
  const res = await apiFetch(`/pacientes/?search=${encodeURIComponent(q)}`);
  if (!res.ok) throw new Error("No se pudo buscar pacientes");
  return res.json();
};
