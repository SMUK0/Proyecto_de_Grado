# backend/api/views.py
from datetime import datetime, timedelta, time

from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework import viewsets, filters, status, pagination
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
           trastorno_salud_mental, prioridad_clinica, psicologo? }

    Si no llega 'psicologo', se intenta inferir desde:
      1) ?psicologo_id= en la URL
      2) Usuario logueado (por email) -> Psicologo
    """
    data = request.data.copy()

    # 1) si viene por query
    if not data.get("psicologo"):
        qid = request.query_params.get("psicologo_id")
        if qid:
            data["psicologo"] = qid

    # 2) inferir por usuario/email si aún no hay valor
    if not data.get("psicologo"):
        ps = None
        try:
            try:
                ps = Psicologo.objects.filter(correo_electronico=request.user.email).first()
            except Exception:
                ps = None
            if not ps:
                try:
                    ps = Psicologo.objects.filter(email=request.user.email).first()
                except Exception:
                    ps = None
        except Exception:
            ps = None

        if not ps:
            try:
                u = Usuario.objects.filter(correo_electronico=request.user.email).first()
                if u:
                    ps = getattr(u, "psicologo", None)
            except Exception:
                ps = None

        if ps:
            data["psicologo"] = getattr(ps, "id_psicologo", getattr(ps, "pk", None))

    s = PacienteCreateSerializer(data=data)
    if s.is_valid():
        obj = s.save()
        return Response(PacienteCreateSerializer(obj).data, status=201)
    return Response(s.errors, status=400)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def diarios_psicologo(request):
    """
    GET /api/psicologos/diarios/?psicologo_id=1
    Lista diarios de pacientes del psicólogo.
    - Staff: ve todos los diarios de sus pacientes.
    - Psicólogo normal: sólo si DiarioPermiso.permitido=True (HU #16).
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
    Reglas:
      - Un paciente ve/crea/edita SOLO sus entradas.
      - Staff puede filtrar por ?paciente_id o ver todas.
      - Soporta búsqueda por diferentes posibles nombres de campos.
    """
    serializer_class = DiarioEmocionalSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    # tolera modelos con 'titulo/contenido' o 'titulo_dia/descripcion'
    search_fields = ["titulo", "contenido", "titulo_dia", "descripcion"]
    ordering = ["-pk"]
    pagination_class = SmallPage

    # ------- resolver paciente para create (staff y no staff) -------
    def _resolve_paciente(self):
        pid = self.request.query_params.get("paciente_id") \
              or self.request.data.get("paciente") \
              or self.request.data.get("paciente_id")
        if pid:
            try:
                return Paciente.objects.get(pk=int(pid))
            except Exception:
                raise PermissionDenied("Paciente no encontrado.")
        # si no vino en query/body, probar mapeo por usuario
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
        """
<<<<<<< Updated upstream
        Siempre setea 'paciente'. Si el modelo tiene FK 'psicologo', también la completa
        con el psicólogo asignado del paciente.
        """
        p = self._resolve_paciente()
=======
        - Staff/superuser: puede mandar paciente y/o psicologo en el body.
        - Paciente normal: se mapea por helper y, si el modelo tiene FK 'psicologo',
          se setea automáticamente con el psicólogo asignado al paciente.
        """
        if self.request.user.is_staff or self.request.user.is_superuser:
            serializer.save()
            return

        # paciente autenticado o via ?paciente_id/body.paciente
        try:
            p = _get_paciente_from_request(self.request)
        except PermissionDenied:
            p = None

        if p is None:
            pid = (self.request.data.get("paciente")
                   or self.request.data.get("paciente_id")
                   or self.request.query_params.get("paciente_id"))
            if pid:
                p = Paciente.objects.filter(pk=pid).first()

>>>>>>> Stashed changes
        if not p:
            raise PermissionDenied(
                "Paciente no identificado. Envía ?paciente_id= o body.paciente, "
                "o vincula tu usuario a un Paciente."
            )

        extra = {"paciente": p}
<<<<<<< Updated upstream
=======
        # si el modelo real tiene FK psicologo y el paciente lo tiene asignado → setear
>>>>>>> Stashed changes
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
