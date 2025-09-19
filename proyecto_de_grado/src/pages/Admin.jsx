import { useEffect, useMemo, useState } from "react";
import { getMe, getKpis, getCitas, getSolicitudes } from "../services/admin";
import "../styles/home.css";

export default function Admin() {
  const [me, setMe] = useState(null);
  const [kpis, setKpis] = useState(null);
  const [citas, setCitas] = useState([]);
  const [solicitudes, setSolicitudes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const m = await getMe();
        setMe(m);
        if (!m.is_staff) { setErr("No autorizado"); setLoading(false); return; }
        const [k, c, s] = await Promise.all([getKpis(), getCitas(), getSolicitudes()]);
        setKpis(k); setCitas(c); setSolicitudes(s);
      } catch (e) {
        setErr("No se pudo cargar el panel");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const proximas7d = useMemo(() => {
    const now = new Date();
    const in7 = new Date(now.getTime() + 7*24*60*60*1000);
    return (citas || [])
      .filter(c => c.estado === "pendiente" && new Date(c.fecha_hora) >= now && new Date(c.fecha_hora) <= in7)
      .sort((a,b)=> new Date(a.fecha_hora) - new Date(b.fecha_hora))
      .slice(0,8);
  }, [citas]);

  const solicitudesPend = useMemo(() =>
    (solicitudes || []).filter(s => s.estado === "pendiente").slice(0,8)
  , [solicitudes]);

  if (loading) return <div className="container" style={{marginTop:24}}><p>Cargando…</p></div>;
  if (err) return <div className="container" style={{marginTop:24}}><h2>Panel de administración</h2><p className="muted">{err}</p></div>;

  return (
    <div className="container" style={{marginTop: 20, marginBottom: 40}}>
      <header style={{display:"flex",justifyContent:"space-between",alignItems:"center"}}>
        <div>
          <h1 style={{margin:"4px 0"}}>Panel de administración</h1>
          <p className="muted">Hola {me?.username}. Gestiona citas, pacientes y solicitudes.</p>
        </div>
        <div style={{display:"flex", gap:8}}>
          <a className="btn btn--ghost" href="http://127.0.0.1:8000/admin/" target="_blank">Abrir Django Admin</a>
        </div>
      </header>

      {/* KPIs */}
      <section className="grid-4" style={{marginTop:14}}>
        <Kpi title="Pacientes" value={kpis?.total_pacientes ?? "-"} subtitle="Total registrados" />
        <Kpi title="Citas hoy" value={kpis?.citas_hoy ?? "-"} subtitle="Agenda del día" />
        <Kpi title="Citas pendientes" value={kpis?.citas_pendientes ?? "-"} subtitle="En todo el sistema" />
        <Kpi title="Solicitudes" value={kpis?.solicitudes_pendientes ?? "-"} subtitle="Pendientes de revisión" />
      </section>

      <div className="grid-2" style={{marginTop:16}}>
        {/* Próximas citas */}
        <div className="card card--glass" style={{padding:16}}>
          <div style={{display:"flex",justifyContent:"space-between",alignItems:"center"}}>
            <h2 style={{margin:0}}>Próximas citas (7 días)</h2>
            <a className="btn btn--ghost" href="http://127.0.0.1:8000/admin/api/cita/" target="_blank">Ver todas</a>
          </div>
          {proximas7d.length === 0 ? (
            <p className="muted" style={{marginTop:8}}>No hay citas próximas.</p>
          ) : (
            <table className="table">
              <thead><tr><th>Fecha y hora</th><th>Paciente</th><th>Psicólogo</th><th>Estado</th></tr></thead>
              <tbody>
                {proximas7d.map(c => (
                  <tr key={c.id_cita}>
                    <td>{new Date(c.fecha_hora).toLocaleString()}</td>
                    <td>{c.paciente_nombre ?? c.paciente}</td>
                    <td>{c.psicologo_nombre ?? c.psicologo}</td>
                    <td><Badge>{c.estado}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        {/* Solicitudes pendientes */}
        <div className="card card--glass" style={{padding:16}}>
          <div style={{display:"flex",justifyContent:"space-between",alignItems:"center"}}>
            <h2 style={{margin:0}}>Solicitudes de cita</h2>
            <a className="btn btn--ghost" href="http://127.0.0.1:8000/admin/api/solicitudcita/" target="_blank">Ver todas</a>
          </div>
          {solicitudesPend.length === 0 ? (
            <p className="muted" style={{marginTop:8}}>Sin solicitudes pendientes.</p>
          ) : (
            <table className="table">
              <thead><tr><th>Tipo</th><th>Motivo</th><th>Cita</th><th>Creado</th></tr></thead>
              <tbody>
                {solicitudesPend.map(s => (
                  <tr key={s.id_solicitud}>
                    <td style={{textTransform:"capitalize"}}>{s.tipo}</td>
                    <td className="truncate">{s.motivo ?? "—"}</td>
                    <td>#{s.cita}</td>
                    <td>{new Date(s.creado_en).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Acciones rápidas */}
      <section className="card card--glass" style={{padding:16, marginTop:16}}>
        <h2 style={{marginTop:0}}>Acciones rápidas</h2>
        <div className="quick-actions">
          <a className="chip" href="http://127.0.0.1:8000/admin/api/paciente/add/" target="_blank">➕ Nuevo paciente</a>
          <a className="chip" href="http://127.0.0.1:8000/admin/api/cita/add/" target="_blank">🗓️ Nueva cita</a>
          <a className="chip" href="http://127.0.0.1:8000/admin/api/psicologo/add/" target="_blank">👩‍⚕️ Nuevo psicólogo</a>
        </div>
      </section>
    </div>
  );
}

function Kpi({title, value, subtitle}) {
  return (
    <div className="card card--glass kpi">
      <div className="kpi-value">{value}</div>
      <div className="kpi-title">{title}</div>
      <div className="kpi-sub">{subtitle}</div>
    </div>
  );
}

function Badge({children}) {
  return <span className="badge">{children}</span>;
}
