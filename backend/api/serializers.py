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
# Diario emocional (tolerante a 'contenido' o 'descripcion', y a distintos campos de fecha/título)
# ────────────────────────────────────────────────────────────────
if DiarioEmocional is not None:

    # Detecta nombre real del campo de texto largo
    _CONTENT_FIELD = (
        "contenido" if _model_has_field(DiarioEmocional, "contenido")
        else "descripcion" if _model_has_field(DiarioEmocional, "descripcion")
        else None
    )

    # Detecta nombre real del campo de título
    _TITLE_FIELD = (
        "titulo" if _model_has_field(DiarioEmocional, "titulo")
        else "titulo_dia" if _model_has_field(DiarioEmocional, "titulo_dia")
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
        Si tu modelo usa 'descripcion' o 'titulo_dia', se mapea automáticamente.
        """
        id = serializers.SerializerMethodField(read_only=True)
        paciente_nombre = serializers.SerializerMethodField(read_only=True)

        # Alias de lectura/escritura (tolerantes con null y con default seguro)
        titulo = serializers.CharField(
            required=False, allow_blank=True, allow_null=True, default=""
        )
        contenido = serializers.CharField(
            required=False, allow_blank=True, allow_null=True, default=""
        )
        # si tu modelo tiene 'descripcion', también lo exponemos (opcional)
        descripcion = serializers.CharField(
            required=False, allow_blank=True, allow_null=True, default=""
        )

        # campo de fecha normalizado de solo lectura
        creado = serializers.SerializerMethodField(read_only=True)

        class Meta:
            model = DiarioEmocional
            # Incluimos 'contenido' y 'descripcion' como campos del serializer,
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
            # El paciente lo asigna la vista para usuarios no staff
            read_only_fields = ("paciente",)

        # ── helpers
        def get_id(self, obj):
            # contempla PK llamada id_diario
            return getattr(obj, "id", None) or getattr(obj, "id_diario", None) or getattr(obj, "pk", None)

        def get_paciente_nombre(self, obj):
            p = getattr(obj, "paciente", None)
            if p:
                return f"{p.nombre} {p.apellido}".strip()
            return None

        def get_creado(self, obj):
            if _CREATED_FIELD:
                return getattr(obj, _CREATED_FIELD, None)
            return None

        # ── escritura con mapeo flexible + defaults seguros
        def create(self, validated_data):
            data = dict(validated_data)

            # contenido/descripcion
            content_value = data.pop("contenido", None)
            descripcion_value = data.pop("descripcion", None)
            value = content_value if content_value not in (None, "") else descripcion_value
            if value in (None, ""):
                value = ""  # default seguro
            if _CONTENT_FIELD:
                data[_CONTENT_FIELD] = value

            # título
            titulo_value = data.pop("titulo", None)
            if titulo_value in (None, ""):
                titulo_value = ""
            if _TITLE_FIELD:
                data[_TITLE_FIELD] = titulo_value

            return super().create(data)

        def update(self, instance, validated_data):
            data = dict(validated_data)

            # contenido/descripcion
            content_value = data.pop("contenido", None)
            descripcion_value = data.pop("descripcion", None)
            if _CONTENT_FIELD:
                value = content_value if content_value not in (None, "") else descripcion_value
                if value is not None:
                    setattr(instance, _CONTENT_FIELD, value)

            # título
            titulo_value = data.pop("titulo", None)
            if _TITLE_FIELD and titulo_value is not None:
                setattr(instance, _TITLE_FIELD, titulo_value)

            return super().update(instance, data)

        # ← Normaliza los nombres al LEER (para que el front siempre reciba lo mismo)
        def to_representation(self, instance):
            data = super().to_representation(instance)

            # Normaliza 'titulo' desde el campo real del modelo
            if _TITLE_FIELD and not data.get("titulo"):
                data["titulo"] = getattr(instance, _TITLE_FIELD, "") or ""

            # Normaliza 'contenido' desde el campo real del modelo
            if _CONTENT_FIELD and not data.get("contenido"):
                data["contenido"] = getattr(instance, _CONTENT_FIELD, "") or ""

            # Normaliza 'creado'
            if not data.get("creado"):
                if hasattr(instance, "fecha"):
                    data["creado"] = instance.fecha
                elif _CREATED_FIELD:
                    data["creado"] = getattr(instance, _CREATED_FIELD, None)

            return data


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
                "resumen",
                "transcripcion",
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

