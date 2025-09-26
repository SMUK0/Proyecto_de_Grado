import { useEffect, useMemo, useState } from "react";
import { useLocation } from "react-router-dom";
import "../styles/home.css";
import { getSesiones } from "../services/psicologos";

const PSICOLOGO_ID = 1;

function useQuery() {
  const { search } = useLocation();
  return useMemo(() => new URLSearchParams(search), [search]);
}

export default function HistorialGrabaciones() {
  const q = useQuery();
  const initialQ = q.get("q") || "";

  const [items, setItems] = useState([]);
  const [filter, setFilter] = useState(initialQ);
  const [sel, setSel] = useState(null);
  const [loading, setLoading] = useState(true);

  // Cargar sesiones
  useEffect(() => {
    (async () => {
      try {
        setLoading(true);
        const r = await getSesiones(PSICOLOGO_ID);
        const rows = (r?.results ?? []).map((s) => ({
          id: s.id,
          fecha: s.fecha,
          titulo:
            s.paciente_nombre ??
            `Sesión ${new Date(s.fecha).toLocaleDateString()}`,
          resumen: s.resumen ?? "",
          transcripcion: s.transcripcion ?? "",
          audio_url: s.audio_url || null,
        }));
        setItems(rows);
        if (!rows.length) setSel(null);
        else if (!sel) setSel(rows[0]);
      } finally {
        setLoading(false);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const list = useMemo(() => {
    const t = (filter || "").toLowerCase().trim();
    if (!t) return items;
    return items.filter(
      (i) =>
        i.titulo?.toLowerCase().includes(t) ||
        i.resumen?.toLowerCase().includes(t) ||
        i.transcripcion?.toLowerCase().includes(t)
    );
  }, [items, filter]);

  return (
    <div className="site-container">
      <h2 className="section-title" style={{ textAlign: "left", marginTop: 8 }}>
        Transcripciones, resúmenes y audios
      </h2>

      {/* Toolbar superior */}
      <div className="rec-toolbar">
        <input
          className="input rec-search"
          placeholder="Buscar"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        />
        <button
          className="btn btn--ghost rec-audio-btn"
          disabled={!sel?.audio_url}
          title={sel?.audio_url ? "Reproducir audio" : "Sin audio disponible"}
          onClick={() => {
            if (!sel?.audio_url) return;
            const a = new Audio(sel.audio_url);
            a.play().catch(() => {});
          }}
        >
          Audio
        </button>
      </div>

      {/* GRID: lista | transcripción | resumen */}
      <div className="rec-grid">
        {/* Lista izquierda */}
        <aside className="card rec-list">
          <div className="muted" style={{ marginBottom: 8 }}>
            Aquí están todas tus transcripciones y audios de las citas
          </div>

          {loading ? (
            <div className="loading">Cargando…</div>
          ) : list.length === 0 ? (
            <div className="muted">Sin resultados.</div>
          ) : (
            <ul className="list">
              {list.map((r) => (
                <li
                  key={r.id}
                  className={`list-item rec-item ${
                    sel?.id === r.id ? "active" : ""
                  }`}
                  onClick={() => setSel(r)}
                >
                  <div className="rec-item-title">
                    {r.titulo || "(sin título)"}
                  </div>
                  <div className="rec-item-meta">
                    {new Date(r.fecha).toLocaleString()}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </aside>

        {/* Panel Transcripción */}
        <section className="card rec-panel">
          <div className="rec-panel-title">{sel?.titulo || "Título"}</div>
          <div className="rec-box">
            {sel?.transcripcion ? (
              <pre className="rec-pre">{sel.transcripcion}</pre>
            ) : (
              <div className="muted">No hay transcripción disponible.</div>
            )}
          </div>
        </section>

        {/* Panel Resumen */}
        <section className="card rec-panel">
          <div className="rec-panel-title">Resumen</div>
          <div className="rec-box">
            {sel?.resumen ? (
              <pre className="rec-pre">{sel.resumen}</pre>
            ) : (
              <div className="muted">No hay resumen disponible.</div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
