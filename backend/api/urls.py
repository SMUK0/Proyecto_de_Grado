# backend/api/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

# ⬇️ Importa también los endpoints del módulo Pacientes que agregamos
from .views import (
    home_info, me,
    PsicologoViewSet, PacienteViewSet, CitaViewSet,
    DisponibilidadViewSet, SolicitudCitaViewSet,
    proxima_cita, diario_permiso,
)

router = DefaultRouter()
router.register(r"psicologos", PsicologoViewSet, basename="psicologo")
router.register(r"pacientes", PacienteViewSet, basename="paciente")
router.register(r"citas", CitaViewSet, basename="cita")
# ⬇️ Nuevos routers para HU #1 y #6
router.register(r"disponibilidades", DisponibilidadViewSet, basename="disponibilidad")
router.register(r"solicitudes-cita", SolicitudCitaViewSet, basename="solicitud-cita")

urlpatterns = [
    path("", include(router.urls)),

    # Inicio (JSON para el Home del frontend)
    path("home/", home_info, name="home-info"),

    # Auth (JWT)
    path("auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/me/", me, name="auth-me"),

    # ⬇️ Endpoints específicos del Paciente
    path("pacientes/proxima-cita/", proxima_cita, name="proxima-cita"),        # HU #5
    path("pacientes/diario/permiso/", diario_permiso, name="diario-permiso"),   # HU #16
]
