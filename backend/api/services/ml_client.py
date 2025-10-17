from datetime import timedelta
from django.utils import timezone

# Si vas a llamar una API externa, usa requests y configura TIMEOUTS.
# import requests

class RandomForestClient:
    """
    Stub para integrar tu API de Random Forest.
    Reemplaza `predict_slots` con tu llamada real.
    """

    def predict_slots(self, psicologo_id: int, start, end, duration_min=60):
        """
        Debe devolver una lista de dicts:
        [{"inicio": datetime, "fin": datetime, "score": float}, ...]
        """
        # ───────────── MOCK / PLACEHOLDER ─────────────
        # Genera candidatos cada hora de 08:00–21:00, próximos 7 días, con score dummy.
        slots = []
        cur = start
        while cur < end:
            if 8 <= cur.hour <= 20:
                inicio = cur.replace(minute=0, second=0, microsecond=0)
                fin = inicio + timedelta(minutes=duration_min)
                # score simple: más alto por la tarde como ejemplo
                score = 60.0 + (inicio.hour - 12) * 2.5  # [-, +]
                slots.append({"inicio": inicio, "fin": fin, "score": round(max(0, min(99.99, score)), 2)})
            cur += timedelta(hours=1)
        return slots

        # ───────── Ejemplo real (cuando conectes) ─────────
        # url = f"https://TU_API_RF/suggestions"
        # payload = {
        #     "psicologo_id": psicologo_id,
        #     "start": start.isoformat(),
        #     "end": end.isoformat(),
        #     "duration_min": duration_min,
        # }
        # r = requests.post(url, json=payload, timeout=10)
        # r.raise_for_status()
        # data = r.json()  # Normaliza a [{"inicio": "...", "fin": "...", "score": 87.3}, ...]
        # return [
        #     {"inicio": parse_dt(x["inicio"]), "fin": parse_dt(x["fin"]), "score": float(x.get("score", 0))}
        #     for x in data
        # ]
