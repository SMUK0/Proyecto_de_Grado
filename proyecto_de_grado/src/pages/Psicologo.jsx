// src/pages/Psicologo.jsx
import { useEffect, useMemo, useState } from "react";
import {
  getAgendaSemana, getCitasSugeridas, crearCita,
  crearPaciente, getDiarios, getSesiones
} from "../services/psicologos";
import "../styles/home.css";

// ID dinámico del psicólogo desde el login
const PSICOLOGO_ID =
  Number(localStorage.getItem("psicologo_id") || 0) || 1; // fallback 1 por si aún no guardaste

const weekNames = ["Lunes","Martes","Miércoles","Jueves","Viernes","Sábado","Domingo"];

export default function Psicologo() {
  const [agenda, setAgenda] = useState(null);
  const [sugeridas, setSugeridas] = useState([]);
  const [diarios, setDiarios] = useState([]);
  const [sesiones, setSesiones] = useState([]);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const [ag, di, se] = await Promise.all([
          getAgendaSemana(PSICOLOGO_ID),
          getDiarios(PSICOLOGO_ID),
          getSesiones(PSICOLOGO_ID),
        ]);
        setAgenda(ag);
        setDiarios(di.results || []);
        setSesiones(se.results || []);
      } catch (e) {
        setMsg("No se pudo cargar la información.");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const days = useMemo(() => agenda?.days || [], [agenda]);

  const onVerSugeridas = async () => {
    try {
      const r = await getCitasSugeridas(PSICOLOGO_ID);
      setSugeridas(r.sugerencias || []);
      setMsg("");
    } catch (e) {
      setMsg("No se pudieron obtener sugerencias.");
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
      setMsg("Cita creada.");
      // refrescar agenda
      const ag = await getAgendaSemana(PSICOLOGO_ID);
      setAgenda(ag);
    } catch (e) {
      setMsg("Error al crear la cita.");
    }
  };

  if (loading) return <div className="container" style={{marginTop:24}}><p>Cargando…</p></div>;

  return (
    <div className="site-container">
      <h1>Psicólogo</h1>

      {/* Agenda semanal */}
      <div className="card card--glass" style={{padding:16}}>
        <div style={{display:"flex",justifyContent:"space-between",alignItems:"center"}}>
          <h2 style={{margin:0}}>Mi citas</h2>
          <div style={{display:"flex", gap:8}}>
            <button className="btn btn--ghost" onClick={onAgregarCitaRapida}>Agregar una cita</button>
            <button className="btn btn--ghost" onClick={onVerSugeridas}>Ver citas sugeridas</button>
            <a className="btn btn--ghost" href="http://127.0.0.1:8000/admin/api/cita/" target="_blank" rel="noreferrer">Editar citas</a>
          </div>
        </div>

        {msg && <p className="muted" style={{marginTop:8}}>{msg}</p>}

        {/* tabla/ grilla semanal */}
        <div style={{display:"grid", gridTemplateColumns:"repeat(7, 1fr)", gap:12, marginTop:12}}>
          {days.map((d, idx) => (
            <div key={d.date} className="card" style={{padding:10}}>
              <div style={{fontWeight:800, marginBottom:8}}>{weekNames[idx]}</div>
              {(d.citas?.length ? d.citas : []).slice(0,5).map(c => (
                <div key={c.id_cita} className="list-item" style={{marginBottom:8}}>
                  <div>
                    <div style={{fontWeight:700}}>
                      {new Date(c.fecha_hora).toLocaleTimeString([], {hour:"2-digit", minute:"2-digit"})}
                    </div>
                    <div className="muted" style={{fontSize:13}}>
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

        {/* sugerencias simples */}
        {sugeridas.length > 0 && (
          <div style={{marginTop:12}}>
            <div className="label">Sugerencias (próximos 7 días):</div>
            <div className="quick-actions">
              {sugeridas.slice(0,12).map(s => (
                <span key={s} className="chip">{new Date(s).toLocaleString()}</span>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* 3 columnas: nuevo paciente / diarios / sesiones */}
      <div className="grid-3" style={{marginTop:16}}>
        <NuevoPaciente />
        <PanelDiarios diarios={diarios} />
        <PanelSesiones sesiones={sesiones} />
      </div>
    </div>
  );
}


/* ====== Subcomponentes ====== */

function NuevoPaciente(){
  const psicoId = Number(localStorage.getItem("psicologo_id") || 0) || PSICOLOGO_ID;

  const [form, setForm] = useState({
    nombre:"", apellido:"", numero_celular:"", direccion:"",
    fecha_nacimiento:"", trastorno_salud_mental:"",
    prioridad_clinica:"Medio",
    psicologo: psicoId, // aseguramos que viaja
  });
  const [ok, setOk] = useState("");
  const [err, setErr] = useState("");

  const onChange = (e) => setForm({...form, [e.target.name]: e.target.value});

  const onSubmit = async (e) => {
    e.preventDefault();
    setOk(""); setErr("");

    if (!form.psicologo) {
      setErr("No se pudo detectar el psicólogo de la sesión.");
      return;
    }

    try {
      await crearPaciente(form);
      setOk("Paciente creado correctamente.");
      setForm({
        ...form,
        nombre:"", apellido:"", numero_celular:"", direccion:"",
        fecha_nacimiento:"", trastorno_salud_mental:"",
        // mantenemos prioridad y psicologo
        prioridad_clinica: form.prioridad_clinica,
        psicologo: form.psicologo,
      });
    } catch (e) {
      setErr(e.message || "No se pudo crear el paciente.");
    }
  };

  return (
    <div className="card card--glass" style={{padding:16}}>
      <h3>Nuevo paciente</h3>
      {ok && <p className="muted">{ok}</p>}
      {err && <p className="alert">{err}</p>}
      <form onSubmit={onSubmit} className="form-grid">
        <input className="input" placeholder="Nombre" name="nombre" value={form.nombre} onChange={onChange}/>
        <input className="input" placeholder="Apellido" name="apellido" value={form.apellido} onChange={onChange}/>
        <input className="input" placeholder="Número de celular" name="numero_celular" value={form.numero_celular} onChange={onChange}/>
        <input className="input" placeholder="Dirección" name="direccion" value={form.direccion} onChange={onChange}/>
        <input className="input" placeholder="Fecha de nacimiento (YYYY-MM-DD)" name="fecha_nacimiento" value={form.fecha_nacimiento} onChange={onChange}/>
        <input className="input" placeholder="Trastorno de salud mental" name="trastorno_salud_mental" value={form.trastorno_salud_mental} onChange={onChange}/>
        <select className="input" name="prioridad_clinica" value={form.prioridad_clinica} onChange={onChange}>
          <option>Alto</option><option>Medio</option><option>Bajo</option>
        </select>
        {/* Si quieres mostrar/editar el psicólogo manualmente, descomenta: */}
        {/* <input className="input" placeholder="ID psicólogo" name="psicologo" value={form.psicologo} onChange={onChange}/> */}
        <button className="btn" type="submit">Agregar paciente</button>
      </form>
    </div>
  );
}

function PanelDiarios({diarios=[]}){
  return (
    <div className="card card--glass" style={{padding:16}}>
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

function PanelSesiones({sesiones=[]}){
  return (
    <div className="card card--glass" style={{padding:16}}>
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
                {s.resumen && <div className="muted" style={{marginTop:6}}>{s.resumen.slice(0,140)}{s.resumen.length>140?"…":""}</div>}
              </div>
            </li>
          ))}
        </ul>
      }
    </div>
  );
}
