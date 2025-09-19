import { apiFetch } from "./auth";

export const getMe = async () => (await apiFetch(`/auth/me/`)).json();
export const getKpis = async () => (await apiFetch(`/admin/kpis/`)).json();

export const getCitas = async () => (await apiFetch(`/citas/`)).json();
export const getSolicitudes = async () => (await apiFetch(`/solicitudes-cita/`)).json();
export const getPacientes = async () => (await apiFetch(`/pacientes/`)).json();
