// src/pages/Psicologo.jsx
import { useEffect, useMemo, useRef, useState, useCallback } from "react";
import {
  getAgendaSemana,
  getCitasSugeridas,
  crearCita,
  crearPaciente,
  getDiarios,
  getSesiones,
} from "../services/psicologos";
import "../styles/home.css";

const PSICOLOGO_ID = Number(localStorage.getItem("psicologo_id") || 0) || 1;
const weekNames = ["Lunes","Martes","Miércoles","Jueves","Viernes","Sábado","Domingo"];

/* ---------- Toasts ---------- */
function Toasts({ items, onClose }) {
  return (
    <div style={{
      position:"fixed", top:16, right:16, display:"flex",
      flexDirection:"column", gap:10, zIndex:9999
    }}>
      {items.map(t => (
        <div key={t.id}
          style={{
            minWidth:280, padding:"12px 14px", borderRadius:12,
            boxShadow:"0 8px 24px rgba(0,0,0,.35)",
            border: t.type==="error" ? "1px solid #b23b3b55"
                 : t.type==="success" ? "1px solid #2d8a5555"
                 : "1px solid #3b82f655",
            background:
              t.type==="error"   ? "linear-gradient(180deg,#1d2228,#171b20)"
            : t.type==="success" ? "linear-gradient(180deg,#17241c,#121a14)"
            :                       "linear-gradient(180deg,#141a23,#0f141b)",
            color:"#e9f0f5",
          }}
        >
          <div style={{display:"flex",justifyContent:"space-between",alignItems:"center", marginBottom:6}}>
            <strong style={{fontWeight:800}}>
              {t.type === "error" ? "Error" : t.type === "success" ? "Listo" : "Aviso"}
            </strong>
            <button onClick={()=>onClose(t.id)} style={{
              background:"transparent", color:"#c7d2da", border:"none",
              fontSize:16, cursor:"pointer", lineHeight:1
            }}>×</button>
          </div>
          {/* Solo mostramos título si viene (así evitas el “Error” duplicado) */}
          {t.title && <div style={{fontWeight:700, marginBottom:4}}>{t.title}</div>}
          <div style={{opacity:.95}}>{t.message}</div>
        </div>
      ))}
    </div>
  );
}
/* --------------------------- */

export default function Psicologo() {
  const [agenda, setAgenda] = useState(null);
  const [sugeridas, setSugeridas] = useState([]);
  const [diarios, setDiarios] = useState([]);
  const [sesiones, setSesiones] = useState([]);
  const [loading, setLoading] = useState(true);

  const [toasts, setToasts] = useState([]);
  const pushToast = useCallback((payload) => {
    const id = crypto.randomUUID();
    const t = {
      id,
      type: payload.type || "info",
      title: payload.title || "",
      message: payload.message || "",
      duration: payload.duration ?? 3800,
    };
    setToasts((p) => [...p, t]);
    setTimeout(() => setToasts((p) => p.filter((x) => x.id !== id)), t.duration);
  }, []);
  const closeToast = (id) => setToasts((p) => p.filter((x) => x.id !== id));

  const notifiedRef = useRef(false);

  // Helper para extraer status/mensaje del error lanzado por apiFetch
  const parseErr = (err) => {
    // apiFetch suele hacer: throw new Error(msg); podrías anexar status en err.status
    const status = err?.status ?? err?.response?.status ?? "";
    const msg = err?.message || "Fallo desconocido";
    return { status, msg };
  };

  useEffect(() => {
    let alive = true;
    (async () => {
      const results = await Promise.allSettled([
        getAgendaSemana(PSICOLOGO_ID), // 0
        getDiarios(PSICOLOGO_ID),      // 1
        getSesiones(PSICOLOGO_ID),     // 2
      ]);

      if (!alive) return;

      const [ag, di, se] = results;

      if (ag.status === "fulfilled") setAgenda(ag.value);
      if (di.status === "fulfilled") setDiarios(di.value?.results || []);
      if (se.status === "fulfilled") setSesiones(se.value?.results || []);

      // Construimos detalle de fallos para que sepas cuál fue
      const fails = [];
      if (ag.status === "rejected") {
        const p = parseErr(ag.reason);
        fails.push(`Agenda (${p.status || "?"})`);
      }
      if (di.status === "rejected") {
        const p = parseErr(di.reason);
        fails.push(`Diarios (${p.status || "?"})`);
      }
      if (se.status === "rejected") {
        const p = parseErr(se.reason);
        fails.push(`Sesiones (${p.status || "?"})`);
      }

      if (fails.length && !notifiedRef.current) {
        pushToast({
          type: "error",
          // sin title para evitar “Error” duplicado
          title: "",
          message: `No se pudo cargar la información inicial. Falló: ${fails.join(", ")}.`,
        });
        notifiedRef.current = true;
      }

      setLoading(false);
    })();

    return () => { alive = false; };
  }, [pushToast]);

  const days = useMemo(() => agenda?.days || [], [agenda]);

  const onVerSugeridas = async () => {
    try {
      const r = await getCitasSugeridas(PSICOLOGO_ID);
      setSugeridas(r.sugerencias || []);
      pushToast({ type: "info", message: "Sugerencias cargadas." });
    } catch (e) {
      const { status } = { status: e?.status ?? "" };
      pushToast({ type: "error", message: `No se pudieron obtener sugerencias. ${status && `(${status})`}` });
    }
  };

  const onAgregarCitaRapida = async () => {
    const when = prompt("Fecha/hora ISO (ej: 2025-09-15T15:00:00)");
    const paciente = prompt("ID del paciente");
    if (!when || !paciente) return;

    try {
      await crearCita({
        fecha_hora: when,
        paciente: parseInt(paciente, 10),
        psicologo: PSICOLOGO_ID,
        estado: "pendiente",
      });
      pushToast({ type: "success", message: "Cita creada." });
      const ag = await getAgendaSemana(PSICOLOGO_ID);
      setAgenda(ag);
    } catch (e) {
      pushToast({ type: "error", message: "Error al crear la cita." });
    }
  };

  if (loading) {
    return (
      <div className="container" style={{ marginTop: 24 }}>
        <p>Cargando…</p>
        <Toasts items={toasts} onClose={closeToast} />
      </div>
    );
  }

  return (
    <div className="site-container">
      <h1>Psicólogo</h1>

      <div className="card card--glass" style={{ padding: 16 }}>
        <div style={{ display:"flex", justifyContent:"space-between", alignItems:"center" }}>
          <h2 style={{ margin: 0 }}>Mis citas</h2>
          <div style={{ display:"flex", gap:8 }}>
            <button className="btn btn--ghost" onClick={onAgregarCitaRapida}>Agregar una cita</button>
            <button className="btn btn--ghost" onClick={onVerSugeridas}>Ver citas sugeridas</button>
            <a className="btn btn--ghost" href="http://127.0.0.1:8000/admin/api/cita/" target="_blank" rel="noreferrer">Editar citas</a>
          </div>
        </div>

        <div style={{ display:"grid", gridTemplateColumns:"repeat(7, 1fr)", gap:12, marginTop:12 }}>
          {days.map((d, idx) => (
            <div key={d.date} className="card" style={{ padding:10 }}>
              <div style={{ fontWeight:800, marginBottom:8 }}>{weekNames[idx]}</div>
              {(d.citas?.length ? d.citas : []).slice(0,5).map((c) => (
                <div key={c.id_cita} className="list-item" style={{ marginBottom:8 }}>
                  <div>
                    <div style={{ fontWeight:700 }}>
                      {new Date(c.fecha_hora).toLocaleTimeString([], { hour:"2-digit", minute:"2-digit" })}
                    </div>
                    <div className="muted" style={{ fontSize:13 }}>
                      {c.paciente_nombre || `Paciente #${c.paciente}`}
                    </div>
                  </div>
                  <span className="badge">{c.estado}</span>
                </div>
              ))}
              {(!d.citas || d.citas.length === 0) && <div className="muted">Sin citas</div>}
            </div>
          ))}
        </div>

        {sugeridas.length > 0 && (
          <div style={{ marginTop:12 }}>
            <div className="label">Sugerencias (próximos 7 días):</div>
            <div className="quick-actions">
              {sugeridas.slice(0,12).map((s) => (
                <span key={s} className="chip">{new Date(s).toLocaleString()}</span>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="grid-3" style={{ marginTop:16 }}>
        <NuevoPaciente psicologoId={PSICOLOGO_ID} pushToast={pushToast} />
        <PanelDiarios diarios={diarios} />
        <PanelSesiones sesiones={sesiones} />
      </div>

      <Toasts items={toasts} onClose={closeToast} />
    </div>
  );
}

function NuevoPaciente({ psicologoId, pushToast }) {
  const psicoId = Number(psicologoId || localStorage.getItem("psicologo_id") || 0) || 1;

  const [form, setForm] = useState({
    nombre: "", apellido: "", numero_celular: "", direccion: "",
    fecha_nacimiento: "", trastorno_salud_mental: "",
    prioridad_clinica: "Medio",
    psicologo: psicoId,
  });
  const [sending, setSending] = useState(false);
  const onChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!form.psicologo) return pushToast({ type:"error", message:"No se detectó el psicólogo." });
    if (!form.nombre.trim() || !form.apellido.trim())
      return pushToast({ type:"error", message:"Nombre y apellido son obligatorios." });

    try {
      setSending(true);
      await crearPaciente(form);
      pushToast({ type:"success", message:"Paciente creado correctamente." });
      setForm((p) => ({
        ...p,
        nombre:"", apellido:"", numero_celular:"", direccion:"",
        fecha_nacimiento:"", trastorno_salud_mental:"",
      }));
    } catch (e) {
      const msg = e?.message || "No se pudo crear el paciente.";
      pushToast({ type:"error", message: msg });
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="card card--glass" style={{ padding:16 }}>
      <h3>Nuevo paciente</h3>
      <form onSubmit={onSubmit} className="form-grid">
        <input className="input" placeholder="Nombre" name="nombre" value={form.nombre} onChange={onChange}/>
        <input className="input" placeholder="Apellido" name="apellido" value={form.apellido} onChange={onChange}/>
        <input className="input" placeholder="Número de celular" name="numero_celular" value={form.numero_celular} onChange={onChange}/>
        <input className="input" placeholder="Dirección" name="direccion" value={form.direccion} onChange={onChange}/>
        <input className="input" placeholder="Fecha de nacimiento (YYYY-MM-DD)" name="fecha_nacimiento" value={form.fecha_nacimiento} onChange={onChange}/>
        <input className="input" placeholder="Trastorno de salud mental" name="trastorno_salud_mental" value={form.trastorno_salud_mental} onChange={onChange}/>
        <select className="input" name="prioridad_clinica" value={form.prioridad_clinica} onChange={onChange}>
          <option value="Alto">Alto</option>
          <option value="Medio">Medio</option>
          <option value="Bajo">Bajo</option>
        </select>
        <button className="btn" type="submit" disabled={sending}>
          {sending ? "Guardando…" : "Agregar paciente"}
        </button>
      </form>
    </div>
  );
}

function PanelDiarios({ diarios=[] }) {
  return (
    <div className="card card--glass" style={{ padding:16 }}>
      <h3>Diarios emocionales</h3>
      {diarios.length === 0 ? <p className="muted">Sin entradas recientes.</p> :
        <ul className="list">
          {diarios.slice(0,8).map(d => (
            <li key={d.id} className="list-item">
              <div>
                <div style={{fontWeight:700}}>{d.titulo || "(sin título)"}</div>
                <div className="muted" style={{fontSize:13}}>
                  {d.paciente_nombre} • {new Date(d.creado || d.creado_en || d.fecha).toLocaleString()}
                </div>
              </div>
            </li>
          ))}
        </ul>
      }
    </div>
  );
}

function PanelSesiones({ sesiones=[] }) {
  return (
    <div className="card card--glass" style={{ padding:16 }}>
      <h3>Transcripciones y resúmenes de las citas</h3>
      {sesiones.length === 0 ? <p className="muted">No hay sesiones recientes.</p> :
        <ul className="list">
          {sesiones.slice(0,8).map(s => (
            <li key={s.id} className="list-item">
              <div>
                <div style={{fontWeight:700}}>{s.paciente_nombre}</div>
                <div className="muted" style={{fontSize:13}}>
                  {new Date(s.fecha).toLocaleString()}
                </div>
                {s.resumen && <div className="muted" style={{marginTop:6}}>
                  {s.resumen.slice(0,140)}{s.resumen.length>140?"…":""}
                </div>}
              </div>
            </li>
          ))}
        </ul>
      }
    </div>
  );
}
