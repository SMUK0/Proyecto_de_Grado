from rest_framework import serializers
from .models import (
    Psicologo, Paciente, Cita,
    Disponibilidad, SolicitudCita, DiarioPermiso
)

# ---- CRUD básicos ----
class PsicologoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Psicologo
        fields = "__all__"


class PacienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Paciente
        fields = "__all__"


class CitaSerializer(serializers.ModelSerializer):
    paciente_nombre = serializers.SerializerMethodField(read_only=True)
    psicologo_nombre = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Cita
        fields = "__all__"

    def get_paciente_nombre(self, obj):
        if obj.paciente_id:
            return f"{obj.paciente.nombre} {obj.paciente.apellido}".strip()
        return None

    def get_psicologo_nombre(self, obj):
        if obj.psicologo_id:
            return f"{obj.psicologo.nombre} {obj.psicologo.apellido}".strip()
        return None


# ---- HU #1: Disponibilidad ----
class DisponibilidadSerializer(serializers.ModelSerializer):
    dia_semana_display = serializers.CharField(source="get_dia_semana_display", read_only=True)

    class Meta:
        model = Disponibilidad
        fields = "__all__"
        read_only_fields = ("id_disponibilidad", "paciente", "creado_en")


# ---- HU #6: Solicitudes de cita ----
class SolicitudCitaSerializer(serializers.ModelSerializer):
    class Meta:
        model = SolicitudCita
        fields = "__all__"
        read_only_fields = ("id_solicitud", "paciente", "estado", "creado_en")


# ---- HU #16: Permiso del diario ----
class DiarioPermisoSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiarioPermiso
        fields = "__all__"
        read_only_fields = ("id_permiso", "paciente", "psicologo", "actualizado_en")
