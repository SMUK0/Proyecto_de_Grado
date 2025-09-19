// src/pages/Pacientes.jsx
import { useEffect, useState } from "react";
import {
  getDisponibilidades, createDisponibilidad, deleteDisponibilidad,
  getProximaCita, crearSolicitudCita,
  getPermisoDiario, setPermisoDiario,
  cancelarCita,                               // ⬅️ NUEVO
} from "../services/pacientes";
import { useNavigate } from "react-router-dom";
import "../styles/home.css";

const DIAS = ["Lunes","Martes","Miércoles","Jueves","Viernes","Sábado"];

export default function Pacientes() {
  const [slots, setSlots] = useState([]);
  const [dia, setDia] = useState(0);
  const [hi, setHi] = useState("08:00");
  const [hf, setHf] = useState("09:00");
  const [loadingSlots, setLoadingSlots] = useState(true);

  const [nextAppt, setNextAppt] = useState(null);
  const [cancelLoading, setCancelLoading] = useState(false);   // ⬅️ NUEVO

  const [solTipo, setSolTipo] = useState("reprogramacion");
  const [solMotivo, setSolMotivo] = useState("");
  const [solOk, setSolOk] = useState("");

  const [permiso, setPermiso] = useState(false);
  const [permisoMsg, setPermisoMsg] = useState("");
  const nav = useNavigate();

  // Cargar data inicial
  useEffect(() => {
    (async () => {
      setLoadingSlots(true);
      try {
        const s = await getDisponibilidades();
        setSlots(s);
      } catch {}
      finally { setLoadingSlots(false); }

      try {
        const ap = await getProximaCita();
        // normalizamos: si no trae cita, dejamos null
        setNextAppt(ap && ap.has_next ? ap : (ap?.id ? ap : null));
      } catch {}

      try {
        const p = await getPermisoDiario();
        if (p && typeof p.permitido === "boolean") setPermiso(p.permitido);
      } catch {}
    })();
  }, []);

  async function addSlot(e) {
    e.preventDefault();
    if (hi >= hf) { alert("La hora de inicio debe ser menor a la fin"); return; }
    try {
      const created = await createDisponibilidad({
        dia_semana: Number(dia),
        hora_inicio: hi,
        hora_fin: hf
      });
      setSlots((prev) => [...prev, created].sort(sortSlots));
      setSolOk("");
    } catch (e) { alert(e.message); }
  }

  async function delSlot(id) {
    if (!confirm("¿Eliminar este horario?")) return;
    try {
      await deleteDisponibilidad(id);
      setSlots((prev) => prev.filter(s => s.id_disponibilidad !== id));
    } catch (e) { alert(e.message); }
  }

  function sortSlots(a,b){
    if (a.dia_semana !== b.dia_semana) return a.dia_semana - b.dia_semana;
    if (a.hora_inicio < b.hora_inicio) return -1;
    if (a.hora_inicio > b.hora_inicio) return 1;
    return 0;
  }

  async function enviarSolicitud(e){
    e.preventDefault();
    setSolOk("");
    if (!nextAppt?.has_next && !nextAppt?.id_cita) { alert("No tienes una cita pendiente."); return; }
    try {
      await crearSolicitudCita({
        tipo: solTipo,
        motivo: solMotivo,
        cita: nextAppt.id_cita ?? nextAppt.id,   // por si el backend responde como id
      });
      setSolOk("Solicitud enviada. Te avisaremos por el mismo medio.");
      setSolMotivo("");
    } catch (e) { alert(e.message); }
  }

  async function togglePermiso(){
    try {
      const r = await setPermisoDiario(!permiso);
      setPermiso(r.permitido);
      setPermisoMsg("Permiso actualizado.");
      setTimeout(()=>setPermisoMsg(""), 1500);
    } catch (e) { alert(e.message); }
  }

  // ⬇️ NUEVO: cancelar cita con confirmación
  async function onCancelAppointment() {
    if (!nextAppt || (!nextAppt.has_next && !nextAppt.id_cita)) return;
    const ok = confirm(
      "¿Seguro que deseas cancelar tu cita?\nQuedará como 'cancelada' y el consultorio te reprogramará."
    );
    if (!ok) return;

    try {
      setCancelLoading(true);
      const citaId = nextAppt.id_cita ?? nextAppt.id;
      const updated = await cancelarCita(
        citaId,
        "Cancelada por paciente — esperando reprogramación"
      );

      // Actualizamos la UI. Mantenemos la forma original y añadimos estado.
      setNextAppt(prev => ({
        ...(prev || {}),
        has_next: true,                           // seguimos mostrando el bloque
        id_cita: prev?.id_cita ?? updated?.id ?? citaId,
        fecha_hora: prev?.fecha_hora ?? updated?.fecha_hora ?? updated?.inicio ?? updated?.fecha ?? new Date().toISOString(),
        psicologo: prev?.psicologo ?? updated?.psicologo_nombre ?? updated?.psicologo ?? "—",
        estado: updated?.estado ?? "cancelada",
      }));
    } catch (e) {
      alert("No se pudo cancelar la cita.");
    } finally {
      setCancelLoading(false);
    }
  }

  const fechaStr = (iso) => new Date(iso).toLocaleString();

  return (
    <div className="container" style={{marginTop: 24, marginBottom: 40}}>
      <h1 style={{marginBottom: 8}}>Paciente</h1>
      <p className="muted">Declara tu disponibilidad, revisa tu próxima cita y entra a tu diario emocional.</p>

      {/* Disponibilidad */}
      <section className="card card--glass" style={{padding: 16, marginTop: 14}}>
        <h2 style={{marginTop:0}}>Mi disponibilidad</h2>
        <form onSubmit={addSlot} style={{display:"grid", gridTemplateColumns:"1fr 1fr 1fr auto", gap: 10, alignItems:"end"}}>
          <div>
            <label className="label">Día</label>
            <select className="input" value={dia} onChange={(e)=>setDia(e.target.value)}>
              {DIAS.map((d, i)=> <option key={i} value={i}>{d}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Desde</label>
            <input className="input" type="time" value={hi} onChange={e=>setHi(e.target.value)} />
          </div>
          <div>
            <label className="label">Hasta</label>
            <input className="input" type="time" value={hf} onChange={e=>setHf(e.target.value)} />
          </div>
          <button className="btn btn--primary" type="submit">Agregar</button>
        </form>

        <div style={{marginTop: 12}}>
          <h3 style={{margin:"12px 0 6px"}}>Horarios disponibles</h3>
          {loadingSlots ? <p>Cargando…</p> :
            slots.length === 0 ? <p className="muted">Aún no registraste horarios.</p> :
            <ul className="list">
              {slots.sort(sortSlots).map(s => (
                <li key={s.id_disponibilidad} className="list-item">
                  <span>{DIAS[s.dia_semana]}: {s.hora_inicio}–{s.hora_fin}</span>
                  <button className="btn btn--ghost" onClick={()=>delSlot(s.id_disponibilidad)}>Eliminar</button>
                </li>
              ))}
            </ul>
          }
        </div>
      </section>

      {/* Próxima cita + cancelar + solicitud */}
      <section className="card card--glass" style={{padding: 16, marginTop: 16}}>
        <h2 style={{marginTop:0}}>Mi próxima cita</h2>

        {!nextAppt || (!nextAppt.has_next && !nextAppt.id_cita) ? (
          <p className="muted">No tienes una cita pendiente.</p>
        ) : (
          <>
            {/* fila superior con datos y botón cancelar */}
            <div style={{display:"flex", justifyContent:"space-between", alignItems:"center", gap:12}}>
              <div>
                <p style={{margin:"0 0 6px"}}><b>Fecha y hora:</b> {fechaStr(nextAppt.fecha_hora)}</p>
                <p style={{margin:"0 0 6px"}}><b>Psicólogo(a):</b> {nextAppt.psicologo}</p>
                {nextAppt.estado && (
                  <p style={{margin:0}}>
                    <b>Estado:</b>{" "}
                    <span
                      className={`badge ${nextAppt.estado === "cancelada" ? "badge--danger" : "badge--ok"}`}
                    >
                      {nextAppt.estado === "cancelada"
                        ? "Cancelada (esperando reprogramación)"
                        : (nextAppt.estado || "Pendiente")}
                    </span>
                  </p>
                )}
              </div>

              {nextAppt.estado !== "cancelada" && (
                <button
                  className="btn btn--danger"
                  onClick={onCancelAppointment}
                  disabled={cancelLoading}
                  title="Cancelar esta cita"
                >
                  {cancelLoading ? "Cancelando…" : "Cancelar cita"}
                </button>
              )}
            </div>

            {/* Si ya está cancelada, ocultamos el formulario de solicitud */}
            {nextAppt.estado !== "cancelada" && (
              <form onSubmit={enviarSolicitud} style={{marginTop: 16, display:"grid", gap:10}}>
                <div style={{display:"flex", gap:10}}>
                  <label>
                    <input
                      type="radio"
                      name="tipo"
                      value="reprogramacion"
                      checked={solTipo==="reprogramacion"}
                      onChange={()=>setSolTipo("reprogramacion")}
                    />{" "}
                    Reprogramación
                  </label>
                  <label>
                    <input
                      type="radio"
                      name="tipo"
                      value="cancelacion"
                      checked={solTipo==="cancelacion"}
                      onChange={()=>setSolTipo("cancelacion")}
                    />{" "}
                    Cancelación
                  </label>
                </div>
                <textarea
                  className="input"
                  rows={3}
                  placeholder="Motivo (opcional)"
                  value={solMotivo}
                  onChange={e=>setSolMotivo(e.target.value)}
                />
                <button className="btn btn--primary">Enviar solicitud</button>
                {solOk && <span className="muted">{solOk}</span>}
              </form>
            )}
          </>
        )}
      </section>

      {/* Permiso diario + Ir al diario (HU 15 solo botón) */}
      <section className="card card--glass" style={{padding: 16, marginTop: 16}}>
        <h2 style={{marginTop:0}}>Diario emocional</h2>
        <div style={{display:"flex", alignItems:"center", gap:12}}>
          <label className="switch">
            <input type="checkbox" checked={permiso} onChange={togglePermiso} />
            <span className="slider" />
          </label>
          <span>Permitir que mi psicólogo vea mi diario</span>
          {permisoMsg && <span className="muted"> · {permisoMsg}</span>}
        </div>

        <div style={{marginTop: 12}}>
          <button className="btn" onClick={()=>nav("/diario")}>
            Ir al Diario emocional
          </button>
        </div>
      </section>
    </div>
  );
}
