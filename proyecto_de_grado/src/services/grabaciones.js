import { apiFetch } from "./auth";

/**
 * Lista las sesiones/grabaciones para el psicólogo.
 * Usa tu endpoint: GET /api/psicologos/sesiones/?psicologo_id=#
 * (Devuelve { results: [...] } con: id, cita, resumen, transcripcion, fecha, paciente_nombre, psicologo_nombre)
 * Si luego agregas audio, incluye audio_url en el serializer.
 */
export async function listarGrabaciones({ psicologoId }) {
  const res = await apiFetch(`/psicologos/sesiones/?psicologo_id=${psicologoId}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
