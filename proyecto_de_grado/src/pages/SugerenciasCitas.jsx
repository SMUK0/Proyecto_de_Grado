import { useEffect, useMemo, useState } from "react";
import { getCitasSugeridas, crearCita } from "../services/psicologos";
import "../styles/home.css";

// ⚠️ Si ya mapeaste el psicólogo logueado, cambia esto por el real
const PSICOLOGO_ID = 1;

const WEEK_DAYS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"];

function startOfWeekMonday(d) {
  const x = new Date(d);
  const day = (x.getDay() + 6) % 7; // 0=lunes … 6=domingo
  x.setDate(x.getDate() - day);
  x.setHours(0, 0, 0, 0);
  return x;
}

function sameDay(a, b) {
  return (
    a.getFullYear() === b.getFullYear() &&
    a.getMonth() === b.getMonth() &&
    a.getDate() === b.getDate()
  );
}

export default function SugerenciasCitas() {
  const [loading, setLoading] = useState(true);
  const [slots, setSlots] = useState([]); // ISO strings
  const [selected, setSelected] = useState(new Set()); // ISO seleccionados
  const [msg, setMsg] = useState("");
  const [saving, setSaving] = useState(false);

  // Semana base: si hay sugerencias, usamos la del primer slot; si no, la semana actual
  const weekBase = useMemo(() => {
    const pick = slots[0] ? new Date(slots[0]) : new Date();
    return startOfWeekMonday(pick);
  }, [slots]);

  // Sugerencias agrupadas por día (lun-sab)
  const grouped = useMemo(() => {
    const g = Array.from({ length: 6 }, () => []);
    slots.forEach((iso) => {
      const d = new Date(iso);
      const wd = (d.getDay() + 6) % 7; // 0=lunes … 6=domingo
      if (wd <= 5) g[wd].push({ iso, date: d });
    });
    // ordenar por hora
    g.forEach((arr) => arr.sort((a, b) => a.date - b.date));
    return g;
  }, [slots]);

  // Cargar sugerencias al entrar
  useEffect(() => {
    (async () => {
      setLoading(true);
      try {
        const r = await getCitasSugeridas(PSICOLOGO_ID);
        setSlots(r.sugerencias || []);
        setMsg("");
      } catch (e) {
        setMsg("No se pudieron generar sugerencias.");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  async function onGenerar() {
    setLoading(true);
    try {
      const r = await getCitasSugeridas(PSICOLOGO_ID);
      setSlots(r.sugerencias || []);
      setSelected(new Set());
      setMsg("Sugerencias actualizadas.");
    } catch {
      setMsg("No se pudieron generar sugerencias.");
    } finally {
      setLoading(false);
    }
  }

  function toggle(iso) {
    const nxt = new Set(selected);
    if (nxt.has(iso)) nxt.delete(iso);
    else nxt.add(iso);
    setSelected(nxt);
  }

  async function onAprobar() {
    if (selected.size === 0) {
      alert("Selecciona uno o más horarios para aprobar.");
      return;
    }
    const pacienteStr = prompt("ID del paciente para crear las citas seleccionadas:");
    const paciente = parseInt(pacienteStr || "", 10);
    if (!paciente) return;

    setSaving(true);
    try {
      const toCreate = Array.from(selected).sort(); // ordenados por fecha
      for (const iso of toCreate) {
        await crearCita({
          fecha_hora: iso,
          paciente,
          psicologo: PSICOLOGO_ID,
          estado: "pendiente",
        });
      }
      alert("Citas creadas correctamente.");
      // refrescamos sugerencias por si cambian
      await onGenerar();
    } catch (e) {
      alert("No se pudieron crear algunas citas.");
    } finally {
      setSaving(false);
    }
  }

  // Render
  return (
    <div className="site-container">
      <h1 style={{ marginBottom: 6 }}>Psicólogo</h1>

      <div className="card card--glass" style={{ padding: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <h2 style={{ margin: 0 }}>Mi citas</h2>
          <div style={{ display: "flex", gap: 8 }}>
            <button className="btn btn--ghost" onClick={onGenerar} disabled={loading}>
              {loading ? "Generando…" : "Generar citas sugeridas"}
            </button>
            <button className="btn btn--ghost" onClick={onAprobar} disabled={saving || selected.size === 0}>
              {saving ? "Aprobando…" : "Aprobar citas sugeridas"}
            </button>
            <a
              className="btn btn--ghost"
              href="http://127.0.0.1:8000/admin/api/cita/"
              target="_blank"
              rel="noreferrer"
            >
              Editar citas
            </a>
          </div>
        </div>

        {msg && <p className="muted" style={{ marginTop: 6 }}>{msg}</p>}

        {/* Encabezados */}
        <div className="sug-grid-head">
          <div className="sug-day-head">Día</div>
          {WEEK_DAYS.map((d) => (
            <div key={d} className="sug-day-head">{d}</div>
          ))}
        </div>

        {/* Grilla de tarjetas por día */}
        <div className="sug-grid-body">
          {/* Columna “Día” con etiquetas de fechas (lun-sab) */}
          <div className="sug-day-col">
            {Array.from({ length: 6 }).map((_, i) => {
              const dt = new Date(weekBase);
              dt.setDate(weekBase.getDate() + i);
              const label = dt.toLocaleDateString([], { day: "2-digit", month: "2-digit" });
              return (
                <div key={i} className="sug-day-label">{label}</div>
              );
            })}
          </div>

          {/* Columnas lunes-sábado */}
          {grouped.map((items, ci) => (
            <div key={ci} className="sug-col">
              {items.length === 0 ? (
                <div className="sug-empty">—</div>
              ) : (
                items.map(({ iso, date }) => {
                  const h = date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
                  const isSel = selected.has(iso);
                  return (
                    <button
                      key={iso}
                      className={`sug-slot ${isSel ? "sug-slot--sel" : ""}`}
                      onClick={() => toggle(iso)}
                      title={new Date(iso).toLocaleString()}
                    >
                      {h}
                    </button>
                  );
                })
              )}
              {/* Relleno visual para parecer “rejilla” alta del mockup */}
              {items.length < 10 &&
                Array.from({ length: Math.max(0, 10 - items.length) }).map((_, k) => (
                  <div key={`fill-${k}`} className="sug-fill" />
                ))}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
