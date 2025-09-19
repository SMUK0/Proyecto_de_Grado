# api/serializers.py
from rest_framework import serializers

# Modelos base que ya usabas
from .models import (
    Psicologo, Paciente, Cita,
    Disponibilidad, SolicitudCita, DiarioPermiso,
)

# Posibles nombres alternos en tu proyecto
try:
    from .models import DiarioEmocional
except Exception:  # pragma: no cover
    DiarioEmocional = None

try:
    # si tu clase se llama "Sesiones"
    from .models import Sesiones as Sesion
except Exception:  # pragma: no cover
    try:
        from .models import Sesion  # si se llama "Sesion"
    except Exception:
        Sesion = None


# ────────────────────────────────────────────────────────────────
# Utilidades pequeñas para tolerar nombres distintos
# ────────────────────────────────────────────────────────────────
def _model_has_field(model, name: str) -> bool:
    try:
        return name in {f.name for f in model._meta.get_fields()}
    except Exception:
        return False


# ────────────────────────────────────────────────────────────────
# CRUD BÁSICOS
# ────────────────────────────────────────────────────────────────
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
        if getattr(obj, "paciente_id", None):
            return f"{obj.paciente.nombre} {obj.paciente.apellido}".strip()
        return None

    def get_psicologo_nombre(self, obj):
        if getattr(obj, "psicologo_id", None):
            return f"{obj.psicologo.nombre} {obj.psicologo.apellido}".strip()
        return None


# ────────────────────────────────────────────────────────────────
# HU #1: DECLARAR DISPONIBILIDAD
# ────────────────────────────────────────────────────────────────
class DisponibilidadSerializer(serializers.ModelSerializer):
    dia_semana_display = serializers.CharField(
        source="get_dia_semana_display", read_only=True
    )

    class Meta:
        model = Disponibilidad
        fields = "__all__"
        read_only_fields = ("id_disponibilidad", "paciente", "creado_en")


# ────────────────────────────────────────────────────────────────
# HU #6: SOLICITUDES DE CITA
# ────────────────────────────────────────────────────────────────
class SolicitudCitaSerializer(serializers.ModelSerializer):
    class Meta:
        model = SolicitudCita
        fields = "__all__"
        read_only_fields = ("id_solicitud", "paciente", "estado", "creado_en")


# ────────────────────────────────────────────────────────────────
# HU #16: PERMISO DEL DIARIO
# ────────────────────────────────────────────────────────────────
class DiarioPermisoSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiarioPermiso
        fields = "__all__"
        read_only_fields = ("id_permiso", "paciente", "psicologo", "actualizado_en")


# =================================================================
#  NUEVOS SERIALIZERS (módulo Psicólogo)
# =================================================================

class PacienteCreateSerializer(serializers.ModelSerializer):
    """
    Alta simple de paciente para el formulario del módulo Psicólogo.
    Ajusta nombres si tu modelo difiere.
    """
    class Meta:
        model = Paciente
        fields = [
            # "id_paciente",  # si tu PK se llama así y lo quieres ver (read_only)
            "nombre",
            "apellido",
            "numero_celular",
            "direccion",
            "fecha_nacimiento",
            "trastorno_salud_mental",
            "prioridad_clinica",
            "psicologo",
        ]


class CitaLiteSerializer(serializers.ModelSerializer):
    """
    Versión compacta para pintar en la agenda semanal.
    """
    id_cita = serializers.SerializerMethodField(read_only=True)
    paciente_nombre = serializers.SerializerMethodField(read_only=True)
    psicologo_nombre = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Cita
        fields = [
            "id_cita",
            "fecha_hora",
            "estado",
            "paciente",
            "psicologo",
            "paciente_nombre",
            "psicologo_nombre",
        ]

    def get_id_cita(self, obj):
        return getattr(obj, "id_cita", None) or getattr(obj, "id", None) or obj.pk

    def get_paciente_nombre(self, obj):
        if getattr(obj, "paciente_id", None):
            return f"{obj.paciente.nombre} {obj.paciente.apellido}".strip()
        return None

    def get_psicologo_nombre(self, obj):
        if getattr(obj, "psicologo_id", None):
            return f"{obj.psicologo.nombre} {obj.psicologo.apellido}".strip()
        return None


# ────────────────────────────────────────────────────────────────
# Diario emocional (tolerante a 'contenido' o 'descripcion', y a distintos campos de fecha)
# ────────────────────────────────────────────────────────────────
if DiarioEmocional is not None:

    # Detecta nombre real del campo de texto largo
    _CONTENT_FIELD = (
        "contenido" if _model_has_field(DiarioEmocional, "contenido")
        else "descripcion" if _model_has_field(DiarioEmocional, "descripcion")
        else None
    )

    # Campo de fecha de creación más probable
    _CREATED_FIELD = None
    for candidate in ("creado_en", "creado", "created_at", "fecha", "fecha_creacion"):
        if _model_has_field(DiarioEmocional, candidate):
            _CREATED_FIELD = candidate
            break

    class DiarioEmocionalSerializer(serializers.ModelSerializer):
        """
        Expone siempre 'titulo' y 'contenido' en la API del front.
        Si tu modelo usa 'descripcion', se mapea automáticamente.
        """
        id = serializers.SerializerMethodField(read_only=True)
        paciente_nombre = serializers.SerializerMethodField(read_only=True)

        # Alias de lectura/escritura para tolerar ambos nombres
        titulo = serializers.CharField(required=False, allow_blank=True)
        contenido = serializers.CharField(required=False, allow_blank=True)
        # si tu modelo tiene 'descripcion', también lo exponemos (opcional)
        descripcion = serializers.CharField(required=False, allow_blank=True)

        # campo de fecha normalizado de solo lectura
        creado = serializers.SerializerMethodField(read_only=True)

        class Meta:
            model = DiarioEmocional
            # Ojo: incluimos 'contenido' y 'descripcion' como campos del serializer,
            # aunque el modelo solo tenga uno; creamos el mapping en create/update.
            fields = [
                "id",
                "paciente",
                "paciente_nombre",
                "titulo",
                "contenido",
                "descripcion",
                "creado",
            ]

        # ── helpers
        def get_id(self, obj):
            return getattr(obj, "id", None) or getattr(obj, "pk", None)

        def get_paciente_nombre(self, obj):
            p = getattr(obj, "paciente", None)
            if p:
                return f"{p.nombre} {p.apellido}".strip()
            return None

        def get_creado(self, obj):
            if _CREATED_FIELD:
                return getattr(obj, _CREATED_FIELD, None)
            return None

        # ── escritura con mapeo flexible
        def create(self, validated_data):
            data = dict(validated_data)

            # Tomar el valor preferente del contenido
            content_value = data.pop("contenido", None)
            descripcion_value = data.pop("descripcion", None)

            if _CONTENT_FIELD:
                data[_CONTENT_FIELD] = (
                    content_value if content_value is not None else descripcion_value
                )
            # Si no hay _CONTENT_FIELD, seguimos sin escribirlo.

            return super().create(data)

        def update(self, instance, validated_data):
            data = dict(validated_data)

            content_value = data.pop("contenido", None)
            descripcion_value = data.pop("descripcion", None)

            if _CONTENT_FIELD:
                # si el front manda 'contenido', gana; si no, usamos 'descripcion'
                value = content_value if content_value is not None else descripcion_value
                if value is not None:
                    setattr(instance, _CONTENT_FIELD, value)

            # 'titulo' y otros pasan por defecto
            return super().update(instance, data)


# ────────────────────────────────────────────────────────────────
# Sesiones (resumen/transcripción) – ajusta si tu modelo difiere
# ────────────────────────────────────────────────────────────────
if Sesion is not None:
    class SesionSerializer(serializers.ModelSerializer):
        id = serializers.SerializerMethodField(read_only=True)
        paciente_nombre = serializers.SerializerMethodField(read_only=True)
        psicologo_nombre = serializers.SerializerMethodField(read_only=True)
        fecha = serializers.SerializerMethodField(read_only=True)

        class Meta:
            model = Sesion
            fields = [
                "id",
                "cita",
                "resumen",          # ajusta si tu campo se llama distinto
                "transcripcion",    # ajusta si tu campo se llama distinto
                "fecha",
                "paciente_nombre",
                "psicologo_nombre",
            ]

        def get_id(self, obj):
            return getattr(obj, "id", None) or getattr(obj, "pk", None)

        def get_paciente_nombre(self, obj):
            try:
                p = obj.cita.paciente
                return f"{p.nombre} {p.apellido}".strip()
            except Exception:
                return None

        def get_psicologo_nombre(self, obj):
            try:
                s = obj.cita.psicologo
                return f"{s.nombre} {s.apellido}".strip()
            except Exception:
                return None

        def get_fecha(self, obj):
            try:
                return getattr(obj.cita, "fecha_hora", None)
            except Exception:
                return None
