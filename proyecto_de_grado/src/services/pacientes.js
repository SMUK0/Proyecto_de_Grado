// src/services/pacientes.js
import { apiFetch } from "./auth";

/**
 * ⚠️ Parche temporal para probar como "ese" paciente
 * Cambia PID por el id real del paciente (ej. 1, 2, 3…).
 * Cuando enlaces el usuario logueado → Usuario (tu modelo) → Paciente,
 * pon PID = 0 para desactivar el parámetro.
 */
const PID = 1; // <-- CAMBIA ESTO (0 = desactivar)
const withPid = (path) =>
  PID
    ? (path.includes("?") ? `${path}&paciente_id=${PID}` : `${path}?paciente_id=${PID}`)
    : path;

// ---------------- Disponibilidades (HU #1) ----------------
export const getDisponibilidades = async () =>
  (await apiFetch(withPid(`/disponibilidades/`))).json();

export const createDisponibilidad = async (payload) => {
  const res = await apiFetch(withPid(`/disponibilidades/`), {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("No se pudo crear la disponibilidad");
  return res.json();
};

export const deleteDisponibilidad = async (id) => {
  const res = await apiFetch(withPid(`/disponibilidades/${id}/`), {
    method: "DELETE",
  });
  if (!res.ok) throw new Error("No se pudo borrar");
};

// ---------------- Próxima cita (HU #5) ----------------
export const getProximaCita = async () =>
  (await apiFetch(withPid(`/pacientes/proxima-cita/`))).json();

// ---------------- Solicitudes (HU #6) ----------------
export const crearSolicitudCita = async (payload) => {
  const res = await apiFetch(withPid(`/solicitudes-cita/`), {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("No se pudo registrar la solicitud");
  return res.json();
};

// ---------------- Permiso Diario (HU #16) ----------------
export const getPermisoDiario = async () =>
  (await apiFetch(withPid(`/pacientes/diario/permiso/`))).json();

export const setPermisoDiario = async (permitido) => {
  const res = await apiFetch(withPid(`/pacientes/diario/permiso/`), {
    method: "PUT",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({ permitido }),
  });
  if (!res.ok) throw new Error("No se pudo actualizar el permiso");
  return res.json();
};

// ---------------- Cancelar cita (nuevo) ----------------
export const cancelarCita = async (
  citaId,
  motivo = "Cancelada por paciente — esperando reprogramación"
) => {
  // Este endpoint es de acción sobre la cita, no necesita paciente_id.
  const res = await apiFetch(`/citas/${citaId}/cancelar/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ motivo }),
  });
  if (!res.ok) throw new Error("No se pudo cancelar la cita");
  return res.json(); // devuelve la cita actualizada
};
