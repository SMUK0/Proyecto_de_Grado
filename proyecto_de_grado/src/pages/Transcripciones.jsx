// src/pages/Transcripciones.jsx
import { useEffect, useRef, useState } from "react";

const API = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api";

export default function Transcripciones() {
  const [isRecording, setIsRecording] = useState(false);
  const [mediaRecorder, setMediaRecorder] = useState(null);
  const [chunks, setChunks] = useState([]);
  const [elapsed, setElapsed] = useState(0);
  const [saving, setSaving] = useState(false);
  const [transcript, setTranscript] = useState("");

  // ⬇️ Toast state
  const [toast, setToast] = useState({ show: false, type: "ok", msg: "" });
  const hideToastTimeout = useRef(null);

  const timerRef = useRef(null);

  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      if (hideToastTimeout.current) clearTimeout(hideToastTimeout.current);
    };
  }, []);

  async function startRecording() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mr = new MediaRecorder(stream);
      mr.ondataavailable = (e) => setChunks((prev) => [...prev, e.data]);
      mr.start();
      setMediaRecorder(mr);
      setChunks([]);
      setIsRecording(true);
      setElapsed(0);
      timerRef.current = setInterval(() => setElapsed((s) => s + 1), 1000);
    } catch (e) {
      showToast("error", "No se pudo acceder al micrófono.");
    }
  }

  function pauseRecording() {
    if (!mediaRecorder) return;
    if (mediaRecorder.state === "recording") {
      mediaRecorder.pause();
    } else if (mediaRecorder.state === "paused") {
      mediaRecorder.resume();
    }
  }

  async function stopAndSave() {
    if (!mediaRecorder) return;
    if (timerRef.current) clearInterval(timerRef.current);

    return new Promise((resolve) => {
      mediaRecorder.onstop = async () => {
        setIsRecording(false);
        const blob = new Blob(chunks, { type: "audio/webm" });
        await saveTranscript(blob);
        resolve();
      };
      mediaRecorder.stop();
      setMediaRecorder(null);
    });
  }

  async function saveTranscript(audioBlob) {
    setSaving(true);
    try {
      // Si ya tienes texto en `transcript`, lo mandamos junto al audio (si existe endpoint)
      const form = new FormData();
      if (audioBlob && audioBlob.size > 0) {
        form.append("audio", audioBlob, `grabacion_${Date.now()}.webm`);
      }
      form.append("transcripcion", transcript);

      // 🔧 Ajusta este endpoint a tu backend real (si aún no lo tienes, el fetch fallará y solo se mostrará un error)
      const res = await fetch(`${API}/transcripciones/`, {
        method: "POST",
        headers: {
          Authorization: localStorage.getItem("access")
            ? `Bearer ${localStorage.getItem("access")}`
            : undefined,
        },
        body: form,
      });

      if (!res.ok) {
        // Si tu backend aún no existe, dejamos feedback legible
        showToast("error", "No se pudo guardar la transcripción.");
        return;
      }

      // Ok!
      showToast("ok", "Transcripción guardada correctamente.");
      // Limpia el buffer de audio para siguientes grabaciones
      setChunks([]);
    } catch (e) {
      showToast("error", "No se pudo guardar la transcripción.");
    } finally {
      setSaving(false);
    }
  }

  // Utilidad de formato mm:ss
  const mmss = (s) => {
    const mm = String(Math.floor(s / 60)).padStart(2, "0");
    const ss = String(s % 60).padStart(2, "0");
    return `${mm}:${ss}`;
  };

  // ⬇️ Utilidad para mostrar/ocultar toast
  function showToast(type = "ok", msg = "") {
    setToast({ show: true, type, msg });
    if (hideToastTimeout.current) clearTimeout(hideToastTimeout.current);
    hideToastTimeout.current = setTimeout(
      () => setToast((t) => ({ ...t, show: false })),
      2200
    );
  }

  return (
    <div className="site-container">
      <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 12 }}>
        <h1 style={{ margin: 0 }}>Transcripciones</h1>

        <button
          className="btn btn--ghost"
          onClick={startRecording}
          disabled={isRecording}
          title="Empezar la transcripción"
        >
          Empezar la transcripción
        </button>

        <button
          className="btn btn--ghost"
          onClick={pauseRecording}
          disabled={!isRecording || !mediaRecorder}
          title="Pausar / reanudar"
        >
          Pausar la transcripción
        </button>

        <button
          className="btn"
          onClick={stopAndSave}
          disabled={!isRecording || saving}
          title="Guardar la transcripción"
        >
          {saving ? "Guardando…" : "Guardar la transcripción"}
        </button>

        {/* Indicador simple de tiempo */}
        <div
          style={{
            marginLeft: "auto",
            padding: "6px 10px",
            borderRadius: 10,
            border: "1px solid rgba(255,255,255,.08)",
            background: "rgba(255,255,255,.06)",
            fontWeight: 700,
            display: "flex",
            alignItems: "center",
            gap: 8,
          }}
        >
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: "50%",
              background: isRecording ? "#ef4444" : "#9fb0c9",
              display: "inline-block",
            }}
          />
          {mmss(elapsed)}
        </div>
      </div>

      <div className="card card--glass" style={{ padding: 16 }}>
        <textarea
          className="input"
          rows={18}
          placeholder="Aquí aparecerá y puedes editar la transcripción…"
          value={transcript}
          onChange={(e) => setTranscript(e.target.value)}
          style={{
            width: "100%",
            resize: "vertical",
            minHeight: 420,
            background: "#0e1a2e",
          }}
        />
      </div>

      {/* Toast */}
      {toast.show && (
        <div className={`toast ${toast.type === "ok" ? "toast--ok" : "toast--error"}`}>
          {toast.msg}
        </div>
      )}
    </div>
  );
}
