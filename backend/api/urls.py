# backend/api/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import (
    # Home / Auth
    home_info, me,

    # ViewSets existentes
    PsicologoViewSet, PacienteViewSet, CitaViewSet,
    DisponibilidadViewSet, SolicitudCitaViewSet,

    # Endpoints Paciente
    proxima_cita, diario_permiso,

    # Panel del Psicólogo
    agenda_semanal, citas_sugeridas, crear_paciente,
    diarios_psicologo, sesiones_psicologo,

    # Diario emocional (ViewSet)
    DiarioEmocionalViewSet,

    # KPIs admin (usado por tu Admin.jsx)
    admin_kpis,
)

router = DefaultRouter()
router.register(r"psicologos", PsicologoViewSet, basename="psicologo")
router.register(r"pacientes", PacienteViewSet, basename="paciente")
router.register(r"citas", CitaViewSet, basename="cita")

# HU #1 y #6 (paciente)
router.register(r"disponibilidades", DisponibilidadViewSet, basename="disponibilidad")
router.register(r"solicitudes-cita", SolicitudCitaViewSet, basename="solicitud-cita")

# Diario emocional (CRUD)
router.register(r"diario-emocional", DiarioEmocionalViewSet, basename="diario-emocional")

urlpatterns = [
    # Rutas REST de los ViewSets
    path("", include(router.urls)),

    # Inicio (JSON para el Home del frontend)
    path("home/", home_info, name="home-info"),

    # Auth (JWT)
    path("auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/me/", me, name="auth-me"),

    # Endpoints específicos del Paciente
    path("pacientes/proxima-cita/", proxima_cita, name="proxima-cita"),          # HU #5
    path("pacientes/diario/permiso/", diario_permiso, name="diario-permiso"),    # HU #16

    # ====== Panel del Psicólogo ======
    path("psicologos/agenda/", agenda_semanal, name="agenda-semanal"),
    path("citas/sugeridas/", citas_sugeridas, name="citas-sugeridas"),
    path("pacientes/crear/", crear_paciente, name="crear-paciente"),
    path("psicologos/diarios/", diarios_psicologo, name="diarios-psicologo"),
    path("psicologos/sesiones/", sesiones_psicologo, name="sesiones-psicologo"),

    # ====== Admin KPIs (para Admin.jsx) ======
    path("admin/kpis/", admin_kpis, name="admin-kpis"),
]
