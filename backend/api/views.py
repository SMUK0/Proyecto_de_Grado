# backend/api/views.py
from datetime import datetime, timedelta, time

from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework import viewsets, filters, status
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils import timezone
from django.core.exceptions import PermissionDenied

# Modelos y serializers existentes (CRUD base)
from .models import Psicologo, Paciente, Cita
from .serializers import PsicologoSerializer, PacienteSerializer, CitaSerializer

# >>> Módulo Pacientes (HU #1, #5, #6, #16)
from .models import Disponibilidad, SolicitudCita, DiarioPermiso, Usuario
from .serializers import (
    DisponibilidadSerializer,
    SolicitudCitaSerializer,
    DiarioPermisoSerializer,
)

# >>> Módulo Psicólogo (agenda, diarios, sesiones)
# Serializers “lite”/panel
from .serializers import (
    PacienteCreateSerializer,
    CitaLiteSerializer,
    DiarioEmocionalSerializer,
    SesionSerializer,
)
# Modelos usados por el panel
from .models import DiarioEmocional
try:
    # en varios proyectos tu tabla aparece como “sesiones”
    from .models import Sesiones as Sesion
except Exception:
    # o a veces como “Sesion”
    from .models import Sesion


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
    # ⬇️ activamos búsqueda por nombre, apellido, celular (útil para seleccionar por NOMBRE desde el front)
    filter_backends = [filters.SearchFilter]
    search_fields = ["nombre", "apellido", "numero_celular"]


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
        Marca la cita como 'cancelada'. Solo el paciente dueño o staff puede hacerlo.
        """
        cita = self.get_object()

        # Permitir staff/superuser; si no, validar que el user sea el paciente dueño
        if not (request.user.is_staff or request.user.is_superuser):
            p = _get_paciente_from_request(request)
            if cita.paciente_id != p.id_paciente:
                raise PermissionDenied("No puedes cancelar una cita que no es tuya.")

        # Cambiar estado (opcional: evitar repetir)
        if cita.estado != "cancelada":
            cita.estado = "cancelada"
            cita.save(update_fields=["estado"])

        return Response(self.get_serializer(cita).data, status=status.HTTP_200_OK)


# ----------------- Helper: resolver paciente -----------------
def _get_paciente_from_request(request):
    """
    Mapea request.user.email -> Usuario.correo_electronico -> Paciente.
    Alternativamente acepta ?paciente_id=... (útil en pruebas/admin).
    """
    user = getattr(request, "user", None)
    if user and getattr(user, "email", None):
        u = Usuario.objects.filter(correo_electronico=user.email).first()
        if u:
            p = Paciente.objects.filter(usuario=u).first()
            if p:
                return p

    pid = request.query_params.get("paciente_id") or request.data.get("paciente_id")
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
        "id": cita.id_cita,          # ayuda al front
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
    """Devuelve el lunes (00:00) de la semana del datetime 'dt_aware' (tz-aware)."""
    d = dt_aware.date()
    monday = d - timedelta(days=d.weekday())
    return datetime.combine(monday, time(0, 0), tzinfo=dt_aware.tzinfo)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def agenda_semanal(request):
    """
    GET /api/psicologos/agenda/?psicologo_id=1&start=YYYY-MM-DD
    Retorna agenda de 7 días (lunes-domingo) con las citas del psicólogo.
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
            # acepta "YYYY-MM-DD"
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

    # Agrupar por día
    days = []
    for i in range(7):
        d0 = start_week + timedelta(days=i)
        d1 = d0 + timedelta(days=1)
        cday = [CitaLiteSerializer(c).data for c in citas if d0 <= c.fecha_hora < d1]
        days.append({
            "date": d0.date().isoformat(),
            "weekday": d0.weekday(),  # 0=lunes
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
    Sugiere slots (cada 60 min) próximos 7 días de 9-17h sin choques con citas existentes.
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
        # solo horarios de 9 a 17, cada 60 min
        if 9 <= cur.hour <= 16:
            cand = cur.replace(minute=0, second=0, microsecond=0)
            if cand not in existentes_set and cand >= tznow:
                slots.append(cand.isoformat())
        cur += timedelta(hours=1)

    return Response({"psicologo_id": psicologo_id, "sugerencias": slots[:20]})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def crear_paciente(request):
    """
    POST /api/pacientes/crear/
    Body: {nombre, apellido, numero_celular, direccion, fecha_nacimiento,
           trastorno_salud_mental, prioridad_clinica, psicologo}
    """
    s = PacienteCreateSerializer(data=request.data)
    if s.is_valid():
        obj = s.save()
        return Response(PacienteCreateSerializer(obj).data, status=201)
    return Response(s.errors, status=400)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def diarios_psicologo(request):
    """
    GET /api/psicologos/diarios/?psicologo_id=1
    Lista los diarios de pacientes del psicólogo.
    Si manejas permisos de diario por 'DiarioPermiso' o similar,
    aquí podrías filtrar sólo los permitidos.
    """
    try:
        psicologo_id = int(request.GET.get("psicologo_id", "0"))
    except Exception:
        return Response({"detail": "psicologo_id inválido"}, status=400)

    qs = (DiarioEmocional.objects
          .filter(paciente__psicologo_id=psicologo_id)
          .order_by("-creado_en")[:50])
    data = DiarioEmocionalSerializer(qs, many=True).data
    return Response({"results": data})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def sesiones_psicologo(request):
    """
    GET /api/psicologos/sesiones/?psicologo_id=1
    Últimas sesiones (resúmenes/transcripciones).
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

class DiarioEmocionalViewSet(viewsets.ModelViewSet):
    """
    Endpoints:
      - GET    /api/diario-emocional/?paciente_id=#
      - POST   /api/diario-emocional/
      - PATCH  /api/diario-emocional/{id}/
      - DELETE /api/diario-emocional/{id}/
    Reglas:
      - Un paciente ve/crea/edita SOLO sus entradas.
      - Staff puede filtrar por ?paciente_id o ver todas.
      - Soporta búsqueda por 'search' en título y contenido.
    """
    serializer_class = DiarioEmocionalSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["titulo", "contenido"]
    ordering = ["-id"]

    def get_queryset(self):
        qs = DiarioEmocional.objects.all().order_by("-id")

        # staff/superuser puede ver todo o filtrar por paciente_id
        if self.request.user.is_staff or self.request.user.is_superuser:
            pid = self.request.query_params.get("paciente_id")
            if pid:
                qs = qs.filter(paciente_id=pid)
            return qs

        # paciente normal -> filtrar por su propio paciente
        try:
            p = _get_paciente_from_request(self.request)
            return qs.filter(paciente=p)
        except Exception:
            # si no podemos mapear y no es staff, no devolvemos nada
            return qs.none()

    def perform_create(self, serializer):
        # staff puede enviar paciente en body; paciente normal se mapea por helper
        if self.request.user.is_staff or self.request.user.is_superuser:
            return serializer.save()
        p = _get_paciente_from_request(self.request)
        serializer.save(paciente=p)

    def perform_update(self, serializer):
        # evitar que un paciente edite el diario de otro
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
