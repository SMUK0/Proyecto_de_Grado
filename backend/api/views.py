# backend/api/views.py
from datetime import datetime, timedelta, time

from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework import viewsets, filters, status, pagination
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from django.utils.text import slugify

# ───────── modelos/serializers base ─────────
from .models import Psicologo, Paciente, Cita
from .serializers import PsicologoSerializer, PacienteSerializer, CitaSerializer

# Pacientes (HU #1, #5, #6, #16)
from .models import Disponibilidad, SolicitudCita, DiarioPermiso, Usuario
from .serializers import (
    DisponibilidadSerializer,
    SolicitudCitaSerializer,
    DiarioPermisoSerializer,
)

# Módulo Psicólogo (agenda, diarios, sesiones)
from .serializers import (
    PacienteCreateSerializer,
    CitaLiteSerializer,
    DiarioEmocionalSerializer,
    SesionSerializer,
)
from .models import DiarioEmocional
try:
    from .models import Sesiones as Sesion
except Exception:
    from .models import Sesion

# ───────── Sugerencias (nuevo) ─────────
from .models import SugerenciaCita
from .serializers import SugerenciaCitaSerializer
from .services.ml_client import RandomForestClient


# ----------------- Home (público) -----------------
@api_view(["GET"])
@permission_classes([AllowAny])
def home_info(request):
    return Response({
        "brand": "Resoluciones Integrales",
        "tagline": "Servicios de intervención terapéutica integral multidisciplinaria y personalizada.",
        "about": ("Somos un consultorio que brinda intervención terapéutica integral y personalizada. "
                  "Contáctanos para recibir apoyo profesional."),
        "services": [
            {"name": "Apoyo terapéutico por adicciones",
             "description": "Acompañamiento clínico y psicoeducativo orientado a la recuperación.",
             "slug": "adicciones"},
            {"name": "Intervención terapéutica integral",
             "description": "Atención multidisciplinaria centrada en la persona.",
             "slug": "intervencion-integral"},
        ],
        "contact": {"whatsapp": "https://walink.co/e3e2a6"},
    })


# ----------------- Auth / Perfil -----------------
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    u = request.user
    return Response({
        "username": u.username,
        "email": u.email,
        "is_staff": u.is_staff,
        "is_superuser": u.is_superuser,
    })


# ----------------- CRUD básicos -----------------
class PsicologoViewSet(viewsets.ModelViewSet):
    queryset = Psicologo.objects.all().order_by("id_psicologo")
    serializer_class = PsicologoSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["nombre", "apellido", "numero_matricula"]


class PacienteViewSet(viewsets.ModelViewSet):
    queryset = Paciente.objects.all().order_by("id_paciente")
    serializer_class = PacienteSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["nombre", "apellido", "numero_celular"]
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=["post"], url_path="crear")
    def crear(self, request):
        """
        POST /api/pacientes/crear/
        Body: {nombre, apellido, numero_celular, direccion, fecha_nacimiento,
               trastorno_salud_mental, prioridad_clinica?, psicologo? }

        - Si no llega 'psicologo', se infiere por ?psicologo_id o por el usuario logueado.
        - 'prioridad_clinica' se normaliza contra los choices reales del modelo
          (acepta valor de BD o label; case/acentos/variantes como 'medio/media'
           o traducciones tipo 'Medios de comunicación').
        """
        data = request.data.copy()

        # ---- resolver psicólogo si no viene en el body
        if not data.get("psicologo"):
            qid = request.query_params.get("psicologo_id")
            if qid:
                data["psicologo"] = qid
        if not data.get("psicologo"):
            ps = (Psicologo.objects.filter(correo_electronico=request.user.email).first()
                  or Psicologo.objects.filter(email=request.user.email).first())
            if not ps:
                u = Usuario.objects.filter(correo_electronico=request.user.email).first()
                if u and hasattr(u, "psicologo"):
                    ps = u.psicologo
            if ps:
                data["psicologo"] = getattr(ps, "id_psicologo", getattr(ps, "pk", None))

        # ---- normalizar prioridad_clinica
        try:
            f = Paciente._meta.get_field("prioridad_clinica")
            choices = list(f.choices)  # [(db_value, label)]
            default_val = getattr(f, "default", None)
            raw = (data.get("prioridad_clinica") or default_val or "").strip()

            def norm(s):
                return slugify(str(s), allow_unicode=True).replace("-", "")

            if raw:
                norm_raw = norm(raw)
                matched = None
                for db_val, label in choices:
                    if norm(db_val) == norm_raw or norm(label) == norm_raw:
                        matched = db_val
                        break
                if matched is None:
                    mapping = {
                        "alta": "alta", "alto": "alta",
                        "media": "media", "medio": "media",
                        "baja": "baja", "bajo": "baja",
                    }
                    mapped = mapping.get(norm_raw)
                    if mapped is not None:
                        for db_val, label in choices:
                            if norm(db_val) == norm(mapped) or norm(label) == norm(mapped):
                                matched = db_val
                                break
                data["prioridad_clinica"] = matched if matched is not None else default_val
            else:
                data["prioridad_clinica"] = default_val
        except Exception:
            pass

        s = PacienteCreateSerializer(data=data)
        if s.is_valid():
            obj = s.save()
            return Response(PacienteCreateSerializer(obj).data, status=status.HTTP_201_CREATED)
        return Response(s.errors, status=status.HTTP_400_BAD_REQUEST)


class CitaViewSet(viewsets.ModelViewSet):
    queryset = Cita.objects.select_related("paciente", "psicologo").order_by("-fecha_hora")
    serializer_class = CitaSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["paciente__nombre", "paciente__apellido", "psicologo__nombre", "psicologo__apellido"]
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=["post"], url_path="cancelar")
    def cancelar(self, request, pk=None):
        """
        POST /api/citas/{id}/cancelar/
        """
        cita = self.get_object()

        if not (request.user.is_staff or request.user.is_superuser):
            p = _get_paciente_from_request(request)
            if cita.paciente_id != p.id_paciente:
                raise PermissionDenied("No puedes cancelar una cita que no es tuya.")

        if cita.estado != "cancelada":
            cita.estado = "cancelada"
            cita.save(update_fields=["estado"])

        return Response(self.get_serializer(cita).data, status=status.HTTP_200_OK)


# ----------------- Helper: resolver paciente -----------------
def _get_paciente_from_request(request):
    """
    Mapea request.user.email -> Usuario -> Paciente.
    Alternativamente acepta:
      - ?paciente_id=
      - body.paciente (POST/PATCH)
    """
    # 1) por email del usuario autenticado
    user = getattr(request, "user", None)
    if user and getattr(user, "email", None):
        u = Usuario.objects.filter(correo_electronico=user.email).first()
        if u:
            p = Paciente.objects.filter(usuario=u).first()
            if p:
                return p

    # 2) por query param
    pid = request.query_params.get("paciente_id")
    # 3) por body
    if not pid:
        pid = request.data.get("paciente") or request.data.get("paciente_id")

    if pid:
        try:
            return Paciente.objects.get(pk=pid)
        except Paciente.DoesNotExist:
            raise PermissionDenied("Paciente no encontrado.")

    raise PermissionDenied("No se pudo identificar al paciente asociado al usuario.")


# ----------------- HU #1: Disponibilidad -----------------
class DisponibilidadViewSet(viewsets.ModelViewSet):
    serializer_class = DisponibilidadSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        p = _get_paciente_from_request(self.request)
        return Disponibilidad.objects.filter(paciente=p).order_by("dia_semana", "hora_inicio")

    def perform_create(self, serializer):
        p = _get_paciente_from_request(self.request)
        hi = serializer.validated_data["hora_inicio"]
        hf = serializer.validated_data["hora_fin"]
        if hi >= hf:
            raise PermissionDenied("La hora de inicio debe ser menor a la hora fin.")
        serializer.save(paciente=p)


# ----------------- HU #5: Próxima cita -----------------
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def proxima_cita(request):
    p = _get_paciente_from_request(request)
    cita = (
        Cita.objects
        .filter(paciente=p, fecha_hora__gte=timezone.now(), estado="pendiente")
        .select_related("psicologo")
        .order_by("fecha_hora")
        .first()
    )
    if not cita:
        return Response({"has_next": False})
    return Response({
        "has_next": True,
        "id": cita.id_cita,
        "id_cita": cita.id_cita,
        "fecha_hora": cita.fecha_hora,
        "psicologo": f"{cita.psicologo.nombre} {cita.psicologo.apellido}",
        "estado": cita.estado
    })


# ----------------- HU #6: Solicitud reprogramación/cancelación -----------------
class SolicitudCitaViewSet(viewsets.ModelViewSet):
    serializer_class = SolicitudCitaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        p = _get_paciente_from_request(self.request)
        return (
            SolicitudCita.objects
            .filter(paciente=p)
            .select_related("cita")
            .order_by("-creado_en")
        )

    def perform_create(self, serializer):
        p = _get_paciente_from_request(self.request)
        serializer.save(paciente=p, estado="pendiente")


# ----------------- HU #16: Permiso para ver diario -----------------
@api_view(["GET", "PUT"])
@permission_classes([IsAuthenticated])
def diario_permiso(request):
    p = _get_paciente_from_request(request)
    psic = p.psicologo
    if not psic:
        return Response({"detail": "El paciente no tiene psicólogo asignado."},
                        status=status.HTTP_400_BAD_REQUEST)

    obj, _ = DiarioPermiso.objects.get_or_create(
        paciente=p, psicologo=psic, defaults={"permitido": False}
    )

    if request.method == "PUT":
        permitido = bool(request.data.get("permitido"))
        obj.permitido = permitido
        obj.save()

    return Response({
        "paciente_id": p.id_paciente,
        "psicologo_id": psic.id_psicologo,
        "permitido": obj.permitido,
        "actualizado_en": obj.actualizado_en
    })


# ----------------- Panel Admin: KPIs -----------------
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def admin_kpis(request):
    if not request.user.is_staff:
        return Response({"detail": "No autorizado"}, status=403)

    now = timezone.now()
    today = now.date()

    total_pacientes = Paciente.objects.count()
    citas_hoy = Cita.objects.filter(fecha_hora__date=today).count()
    citas_pendientes = Cita.objects.filter(estado="pendiente").count()
    solicitudes_pendientes = SolicitudCita.objects.filter(estado="pendiente").count()

    return Response({
        "total_pacientes": total_pacientes,
        "citas_hoy": citas_hoy,
        "citas_pendientes": citas_pendientes,
        "solicitudes_pendientes": solicitudes_pendientes,
    })


# ======================================================================
# ======================  MÓDULO: PSICÓLOGO  ===========================
# ======================================================================

def _monday(dt_aware: datetime) -> datetime:
    d = dt_aware.date()
    monday = d - timedelta(days=d.weekday())
    return datetime.combine(monday, time(0, 0), tzinfo=dt_aware.tzinfo)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def agenda_semanal(request):
    """
    GET /api/psicologos/agenda/?psicologo_id=1&start=YYYY-MM-DD
    """
    try:
        psicologo_id = int(request.GET.get("psicologo_id", "0"))
    except Exception:
        return Response({"detail": "psicologo_id inválido"}, status=400)

    if not Psicologo.objects.filter(pk=psicologo_id).exists():
        return Response({"detail": "Psicólogo no existe"}, status=404)

    tznow = timezone.now()
    start_param = request.GET.get("start")

    if start_param:
        try:
            start_dt = timezone.make_aware(datetime.fromisoformat(start_param))
        except Exception:
            return Response({"detail": "start inválido (YYYY-MM-DD)"}, status=400)
    else:
        start_dt = tznow

    start_week = _monday(start_dt)
    end_week = start_week + timedelta(days=7)

    citas = (Cita.objects
             .filter(psicologo_id=psicologo_id,
                     fecha_hora__gte=start_week,
                     fecha_hora__lt=end_week)
             .order_by("fecha_hora"))

    days = []
    for i in range(7):
        d0 = start_week + timedelta(days=i)
        d1 = d0 + timedelta(days=1)
        cday = [CitaLiteSerializer(c).data for c in citas if d0 <= c.fecha_hora < d1]
        days.append({
            "date": d0.date().isoformat(),
            "weekday": d0.weekday(),
            "citas": cday
        })

    return Response({
        "psicologo_id": psicologo_id,
        "start": start_week.date().isoformat(),
        "end": (end_week - timedelta(days=1)).date().isoformat(),
        "days": days
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def citas_sugeridas(request):
    """
    GET /api/citas/sugeridas/?psicologo_id=1
    (simple/heurística; puede convivir con /api/sugerencias del modelo ML)
    """
    try:
        psicologo_id = int(request.GET.get("psicologo_id", "0"))
    except Exception:
        return Response({"detail": "psicologo_id inválido"}, status=400)

    if not Psicologo.objects.filter(pk=psicologo_id).exists():
        return Response({"detail": "Psicólogo no existe"}, status=404)

    tznow = timezone.now()
    start = _monday(tznow)
    end = start + timedelta(days=7)

    existentes = list(Cita.objects
                      .filter(psicologo_id=psicologo_id,
                              fecha_hora__gte=start, fecha_hora__lt=end)
                      .values_list("fecha_hora", flat=True))
    existentes_set = set([dt.replace(minute=0, second=0, microsecond=0) for dt in existentes])

    slots = []
    cur = start
    while cur < end:
        if 9 <= cur.hour <= 16:
            cand = cur.replace(minute=0, second=0, microsecond=0)
            if cand not in existentes_set and cand >= tznow:
                slots.append(cand.isoformat())
        cur += timedelta(hours=1)

    return Response({"psicologo_id": psicologo_id, "sugerencias": slots[:20]})


# ======= Vistas adicionales (compatibilidad) =======

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def crear_paciente(request):
    """
    Alternativa function-based para /api/pacientes/crear/
    (si tu urls.py aún la usa).
    """
    data = request.data.copy()

    if not data.get("psicologo"):
        qid = request.query_params.get("psicologo_id")
        if qid:
            data["psicologo"] = qid

    if not data.get("psicologo"):
        ps = (Psicologo.objects.filter(correo_electronico=request.user.email).first()
              or Psicologo.objects.filter(email=request.user.email).first())
        if not ps:
            u = Usuario.objects.filter(correo_electronico=request.user.email).first()
            if u and hasattr(u, "psicologo"):
                ps = u.psicologo
        if ps:
            data["psicologo"] = getattr(ps, "id_psicologo", getattr(ps, "pk", None))

    # normalizar prioridad_clinica (misma lógica)
    try:
        f = Paciente._meta.get_field("prioridad_clinica")
        choices = list(f.choices)
        default_val = getattr(f, "default", None)
        raw = (data.get("prioridad_clinica") or default_val or "").strip()

        def norm(s):
            return slugify(str(s), allow_unicode=True).replace("-", "")

        if raw:
            norm_raw = norm(raw)
            matched = None
            for db_val, label in choices:
                if norm(db_val) == norm_raw or norm(label) == norm_raw:
                    matched = db_val
                    break
            if matched is None:
                mapping = {
                    "alta": "alta", "alto": "alta",
                    "media": "media", "medio": "media",
                    "baja": "baja", "bajo": "baja",
                }
                mapped = mapping.get(norm_raw)
                if mapped is not None:
                    for db_val, label in choices:
                        if norm(db_val) == norm(mapped) or norm(label) == norm(mapped):
                            matched = db_val
                            break
            data["prioridad_clinica"] = matched if matched is not None else default_val
        else:
            data["prioridad_clinica"] = default_val
    except Exception:
        pass

    s = PacienteCreateSerializer(data=data)
    if s.is_valid():
        obj = s.save()
        return Response(PacienteCreateSerializer(obj).data, status=status.HTTP_201_CREATED)
    return Response(s.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def diarios_psicologo(request):
    """
    GET /api/psicologos/diarios/?psicologo_id=1
    """
    try:
        psicologo_id = int(request.GET.get("psicologo_id", "0"))
    except Exception:
        return Response({"detail": "psicologo_id inválido"}, status=400)

    if request.user.is_staff or request.user.is_superuser:
        qs = (DiarioEmocional.objects
              .filter(paciente__psicologo_id=psicologo_id)
              .order_by("-pk")[:100])
    else:
        qs = (DiarioEmocional.objects
              .filter(paciente__psicologo_id=psicologo_id)
              .filter(
                  paciente__permisos_diario__psicologo_id=psicologo_id,
                  paciente__permisos_diario__permitido=True
              )
              .order_by("-pk")[:100])

    data = DiarioEmocionalSerializer(qs, many=True).data
    return Response({"results": data})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def sesiones_psicologo(request):
    """
    GET /api/psicologos/sesiones/?psicologo_id=1
    """
    try:
        psicologo_id = int(request.GET.get("psicologo_id", "0"))
    except Exception:
        return Response({"detail": "psicologo_id inválido"}, status=400)

    qs = (Sesion.objects
          .filter(cita__psicologo_id=psicologo_id)
          .select_related("cita", "cita__paciente", "cita__psicologo")
          .order_by("-id")[:50])
    data = SesionSerializer(qs, many=True).data
    return Response({"results": data})


# ======================================================================
# =====================  DIARIO EMOCIONAL (CRUD)  ======================
# ======================================================================

class SmallPage(pagination.PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class DiarioEmocionalViewSet(viewsets.ModelViewSet):
    """
    Endpoints:
      - GET    /api/diario-emocional/?paciente_id=#
      - POST   /api/diario-emocional/
      - PATCH  /api/diario-emocional/{id}/
      - DELETE /api/diario-emocional/{id}/
    """
    serializer_class = DiarioEmocionalSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["titulo", "contenido", "titulo_dia", "descripcion"]
    ordering = ["-pk"]
    pagination_class = SmallPage

    def _resolve_paciente(self):
        pid = (self.request.query_params.get("paciente_id")
               or self.request.data.get("paciente")
               or self.request.data.get("paciente_id"))
        if pid:
            try:
                return Paciente.objects.get(pk=int(pid))
            except Exception:
                raise PermissionDenied("Paciente no encontrado.")
        try:
            return _get_paciente_from_request(self.request)
        except Exception:
            return None

    def get_queryset(self):
        qs = DiarioEmocional.objects.all().order_by("-pk")

        if self.request.user.is_staff or self.request.user.is_superuser:
            pid = self.request.query_params.get("paciente_id")
            if pid:
                qs = qs.filter(paciente_id=pid)
            return qs

        try:
            p = _get_paciente_from_request(self.request)
            return qs.filter(paciente=p)
        except Exception:
            return qs.none()

    def perform_create(self, serializer):
        p = self._resolve_paciente()
        if not p:
            raise PermissionDenied(
                "Paciente no identificado. Envía ?paciente_id= o body.paciente, "
                "o vincula tu usuario a un Paciente."
            )

        extra = {"paciente": p}
        if hasattr(DiarioEmocional, "psicologo") and getattr(p, "psicologo_id", None):
            extra["psicologo"] = p.psicologo

        serializer.save(**extra)

    def perform_update(self, serializer):
        obj = self.get_object()
        if not (self.request.user.is_staff or self.request.user.is_superuser):
            p = _get_paciente_from_request(self.request)
            if obj.paciente_id != p.id_paciente:
                raise PermissionDenied("No puedes modificar esta entrada.")
        serializer.save()

    def perform_destroy(self, instance):
        if not (self.request.user.is_staff or self.request.user.is_superuser):
            p = _get_paciente_from_request(self.request)
            if instance.paciente_id != p.id_paciente:
                raise PermissionDenied("No puedes eliminar esta entrada.")
        instance.delete()


# ======================================================================
# ================  SUGERENCIAS DE CITAS (para ML)  ====================
# ======================================================================

class SugerenciaCitaViewSet(viewsets.ModelViewSet):
    """
    Endpoints:
      - GET    /api/sugerencias/?psicologo_id=1&estado=pendiente
      - POST   /api/sugerencias/refresh/?psicologo_id=1&days=7&duration=60
      - POST   /api/sugerencias/{id}/aprobar/
      - POST   /api/sugerencias/{id}/rechazar/
      - POST   /api/sugerencias/aprobar-bulk/
          body: { "ids": [1,2,3], "paciente": <id opcional> }
    """
    serializer_class = SugerenciaCitaSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["notas", "psicologo__nombre", "psicologo__apellido", "paciente__nombre", "paciente__apellido"]
    ordering = ["-inicio"]
    queryset = SugerenciaCita.objects.all()

    def get_queryset(self):
        qs = super().get_queryset()
        pid = self.request.query_params.get("psicologo_id")
        estado = self.request.query_params.get("estado")
        if pid:
            qs = qs.filter(psicologo_id=pid)
        if estado:
            qs = qs.filter(estado=estado)

        # Si no es staff, limitar por el psicólogo vinculado al user (si aplica)
        if not (self.request.user.is_staff or self.request.user.is_superuser):
            ps = (Psicologo.objects.filter(correo_electronico=self.request.user.email).first()
                  or Psicologo.objects.filter(email=self.request.user.email).first())
            if ps:
                qs = qs.filter(psicologo_id=ps.id_psicologo)
        return qs

    # -------- helpers --------
    def _hay_choque(self, psicologo_id, inicio, fin):
        return Cita.objects.filter(
            psicologo_id=psicologo_id,
            fecha_hora__lt=fin,
            fecha_hora__gte=inicio.replace(minute=0, second=0, microsecond=0)
        ).exists()

    # -------- actions --------
    @action(detail=False, methods=["post"], url_path="refresh")
    def refresh(self, request):
        """
        Obtiene sugerencias del cliente ML y las upsertea en DB.
        params: ?psicologo_id=1&days=7&duration=60
        """
        try:
            psicologo_id = int(request.query_params.get("psicologo_id", "0"))
        except Exception:
            return Response({"detail": "psicologo_id inválido"}, status=400)

        if not Psicologo.objects.filter(pk=psicologo_id).exists():
            return Response({"detail": "Psicólogo no existe"}, status=404)

        days = int(request.query_params.get("days", "7"))
        duration = int(request.query_params.get("duration", "60"))

        tznow = timezone.now()
        start = tznow
        end = tznow + timedelta(days=days)

        client = RandomForestClient()
        slots = client.predict_slots(psicologo_id, start, end, duration_min=duration)

        creadas, actualizadas, saltadas = 0, 0, 0
        objs = []
        for s in slots:
            inicio, fin = s["inicio"], s["fin"]
            if self._hay_choque(psicologo_id, inicio, fin):
                saltadas += 1
                continue
            obj, created = SugerenciaCita.objects.update_or_create(
                psicologo_id=psicologo_id, inicio=inicio,
                defaults={
                    "fin": fin,
                    "score": s.get("score"),
                    "fuente": "ml",
                    "estado": "pendiente",
                }
            )
            if created: creadas += 1
            else: actualizadas += 1
            objs.append(obj)

        data = SugerenciaCitaSerializer(objs, many=True).data
        return Response({
            "creadas": creadas,
            "actualizadas": actualizadas,
            "saltadas_por_choque": saltadas,
            "results": data,
        })

    @action(detail=True, methods=["post"], url_path="aprobar")
    def aprobar(self, request, pk=None):
        sug = self.get_object()
        if sug.estado != "pendiente":
            return Response({"detail": "La sugerencia no está pendiente."}, status=400)

        pac_id = request.data.get("paciente") or (sug.paciente_id if sug.paciente_id else None)
        if not pac_id:
            return Response({"detail": "Debe indicar 'paciente'."}, status=400)

        if self._hay_choque(sug.psicologo_id, sug.inicio, sug.fin):
            return Response({"detail": "El horario choca con otra cita."}, status=409)

        cita = Cita.objects.create(
            paciente_id=pac_id,
            psicologo_id=sug.psicologo_id,
            fecha_hora=sug.inicio,
            estado="pendiente",
        )
        sug.estado = "aprobada"
        sug.save(update_fields=["estado", "actualizado_en"])

        return Response({
            "detail": "Sugerencia aprobada y cita creada.",
            "cita_id": getattr(cita, "id_cita", cita.pk),
        }, status=201)

    @action(detail=True, methods=["post"], url_path="rechazar")
    def rechazar(self, request, pk=None):
        sug = self.get_object()
        if sug.estado != "pendiente":
            return Response({"detail": "La sugerencia no está pendiente."}, status=400)
        sug.estado = "rechazada"
        sug.save(update_fields=["estado", "actualizado_en"])
        return Response({"detail": "Sugerencia rechazada."})

    @action(detail=False, methods=["post"], url_path="aprobar-bulk")
    def aprobar_bulk(self, request):
        """
        Aprueba múltiples sugerencias:
        body: { "ids": [1,2,3], "paciente": <id> }
        """
        ids = request.data.get("ids") or []
        pac_id = request.data.get("paciente")
        if not ids or not isinstance(ids, list):
            return Response({"detail": "Envia 'ids' como lista."}, status=400)
        if not pac_id:
            return Response({"detail": "Envia 'paciente'."}, status=400)

        creadas = []
        for sug in SugerenciaCita.objects.filter(id__in=ids, estado="pendiente"):
            if self._hay_choque(sug.psicologo_id, sug.inicio, sug.fin):
                continue
            cita = Cita.objects.create(
                paciente_id=pac_id, psicologo_id=sug.psicologo_id,
                fecha_hora=sug.inicio, estado="pendiente"
            )
            sug.estado = "aprobada"
            sug.save(update_fields=["estado", "actualizado_en"])
            creadas.append(getattr(cita, "id_cita", cita.pk))

        return Response({"creadas": creadas, "total": len(creadas)})
