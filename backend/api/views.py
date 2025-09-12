# backend/api/views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import viewsets, filters, status
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils import timezone
from django.core.exceptions import PermissionDenied

# Modelos y serializers existentes
from .models import Psicologo, Paciente, Cita
from .serializers import PsicologoSerializer, PacienteSerializer, CitaSerializer

# >>> NUEVO: modelos/serializers del módulo Pacientes
from .models import Disponibilidad, SolicitudCita, DiarioPermiso, Usuario
from .serializers import (
    DisponibilidadSerializer,
    SolicitudCitaSerializer,
    DiarioPermisoSerializer,
)

# ----------------- Lo que ya tenías -----------------
@api_view(["GET"])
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

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    u = request.user
    return Response({"username": u.username, "email": u.email})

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
    search_fields = ["paciente__nombre","paciente__apellido","psicologo__nombre","psicologo__apellido"]


# ----------------- NUEVO: helper para mapear request -> Paciente -----------------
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


# ----------------- NUEVO (HU #1): Disponibilidad del Paciente -----------------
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


# ----------------- NUEVO (HU #5): Próxima cita (para notificación) -----------------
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
        "id_cita": cita.id_cita,
        "fecha_hora": cita.fecha_hora,
        "psicologo": f"{cita.psicologo.nombre} {cita.psicologo.apellido}",
        "estado": cita.estado
    })


# ----------------- NUEVO (HU #6): Solicitud reprogramación/cancelación -----------------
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


# ----------------- NUEVO (HU #16): Permiso para ver diario -----------------
@api_view(["GET", "PUT"])
@permission_classes([IsAuthenticated])
def diario_permiso(request):
    p = _get_paciente_from_request(request)
    psic = p.psicologo
    if not psic:
        return Response({"detail": "El paciente no tiene psicólogo asignado."}, status=status.HTTP_400_BAD_REQUEST)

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
