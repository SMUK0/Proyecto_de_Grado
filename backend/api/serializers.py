# api/serializers.py
from rest_framework import serializers

# Modelos base
from .models import (
    Psicologo, Paciente, Cita,
    Disponibilidad, SolicitudCita, DiarioPermiso,
)

# Modelos opcionales (nombres alternos)
try:
    from .models import DiarioEmocional
except Exception:  # pragma: no cover
    DiarioEmocional = None

try:
    from .models import Sesiones as Sesion
except Exception:  # pragma: no cover
    try:
        from .models import Sesion
    except Exception:
        Sesion = None

# ───────── Sugerencias (nuevo) ─────────
try:
    from .models import SugerenciaCita
except Exception:  # pragma: no cover
    SugerenciaCita = None


# ────────────────────────────────────────────────────────────────
# Utilidades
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
#  SERIALIZERS Módulo Psicólogo
# =================================================================
class PacienteCreateSerializer(serializers.ModelSerializer):
    """
    Alta simple de paciente. Validador tolerante para prioridad_clinica.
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

    def validate_prioridad_clinica(self, value):
        """
        Acepta variantes comunes (Alto/Alta, Medio/Media, Bajo/Baja, cualquier casing)
        y mapea a la clave real definida en los choices del modelo.
        Si el modelo usa claves numéricas (3/2/1), también intenta ese mapeo.
        """
        if value in (None, ""):
            return value

        raw = str(value).strip()
        lower = raw.lower()

        # Obtener choices reales
        try:
            field = Paciente._meta.get_field("prioridad_clinica")
            choices = list(getattr(field, "choices", []))  # [(clave, etiqueta), ...]
        except Exception:
            choices = []

        by_key_lower = {str(k).lower(): k for (k, _lbl) in choices}
        by_label_lower = {str(lbl).lower(): k for (k, lbl) in choices}

        # 1) coincide con clave
        if lower in by_key_lower:
            return by_key_lower[lower]
        # 2) coincide con etiqueta
        if lower in by_label_lower:
            return by_label_lower[lower]

        # 3) normalización habitual
        common_norm = {
            "alto": "alto", "alta": "alto",
            "medio": "medio", "media": "medio",
            "bajo": "bajo", "baja": "bajo",
        }
        if lower in common_norm:
            norm = common_norm[lower]  # alto/medio/bajo
            if norm in by_label_lower:
                return by_label_lower[norm]
            if norm in by_key_lower:
                return by_key_lower[norm]
            # si tus claves son numéricas 3/2/1:
            int_map = {"alto": "3", "medio": "2", "bajo": "1"}
            if norm in int_map and int_map[norm].lower() in by_key_lower:
                return by_key_lower[int_map[norm].lower()]

        if choices:
            legibles = [str(lbl) for (_k, lbl) in choices]
            raise serializers.ValidationError(
                f'prioridad_clinica inválida. Usa una de: {", ".join(legibles)}'
            )
        return value


class CitaLiteSerializer(serializers.ModelSerializer):
    """Versión compacta para agenda semanal."""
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
# Diario emocional (tolerante a 'contenido' o 'descripcion')
# ────────────────────────────────────────────────────────────────
if DiarioEmocional is not None:

    _CONTENT_FIELD = (
        "contenido" if _model_has_field(DiarioEmocional, "contenido")
        else "descripcion" if _model_has_field(DiarioEmocional, "descripcion")
        else None
    )
    _TITLE_FIELD = (
        "titulo" if _model_has_field(DiarioEmocional, "titulo")
        else "titulo_dia" if _model_has_field(DiarioEmocional, "titulo_dia")
        else None
    )
    _CREATED_FIELD = None
    for candidate in ("creado_en", "creado", "created_at", "fecha", "fecha_creacion"):
        if _model_has_field(DiarioEmocional, candidate):
            _CREATED_FIELD = candidate
            break

    class DiarioEmocionalSerializer(serializers.ModelSerializer):
        """
        Expone siempre 'titulo' y 'contenido' hacia el front, mapeando con
        los nombres reales del modelo.
        """
        id = serializers.SerializerMethodField(read_only=True)
        paciente_nombre = serializers.SerializerMethodField(read_only=True)

        titulo = serializers.CharField(required=False, allow_blank=True, allow_null=True, default="")
        contenido = serializers.CharField(required=False, allow_blank=True, allow_null=True, default="")
        descripcion = serializers.CharField(required=False, allow_blank=True, allow_null=True, default="")
        creado = serializers.SerializerMethodField(read_only=True)

        class Meta:
            model = DiarioEmocional
            fields = [
                "id", "paciente", "paciente_nombre",
                "titulo", "contenido", "descripcion",
                "creado",
            ]
            read_only_fields = ("paciente",)

        def get_id(self, obj):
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

        def create(self, validated_data):
            data = dict(validated_data)

            content_value = data.pop("contenido", None)
            descripcion_value = data.pop("descripcion", None)
            value = content_value if content_value not in (None, "") else descripcion_value
            if value in (None, ""):
                value = ""
            if _CONTENT_FIELD:
                data[_CONTENT_FIELD] = value

            titulo_value = data.pop("titulo", None)
            if titulo_value in (None, ""):
                titulo_value = ""
            if _TITLE_FIELD:
                data[_TITLE_FIELD] = titulo_value

            return super().create(data)

        def update(self, instance, validated_data):
            data = dict(validated_data)

            content_value = data.pop("contenido", None)
            descripcion_value = data.pop("descripcion", None)
            if _CONTENT_FIELD:
                value = content_value if content_value not in (None, "") else descripcion_value
                if value is not None:
                    setattr(instance, _CONTENT_FIELD, value)

            titulo_value = data.pop("titulo", None)
            if _TITLE_FIELD and titulo_value is not None:
                setattr(instance, _TITLE_FIELD, titulo_value)

            return super().update(instance, data)

        def to_representation(self, instance):
            data = super().to_representation(instance)

            if _TITLE_FIELD and not data.get("titulo"):
                data["titulo"] = getattr(instance, _TITLE_FIELD, "") or ""
            if _CONTENT_FIELD and not data.get("contenido"):
                data["contenido"] = getattr(instance, _CONTENT_FIELD, "") or ""

            if not data.get("creado"):
                if hasattr(instance, "fecha"):
                    data["creado"] = instance.fecha
                elif _CREATED_FIELD:
                    data["creado"] = getattr(instance, _CREATED_FIELD, None)
            return data


# ────────────────────────────────────────────────────────────────
# Sesiones (resumen/transcripción)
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


# ────────────────────────────────────────────────────────────────
# Sugerencias (nuevo)
# ────────────────────────────────────────────────────────────────
if SugerenciaCita is not None:
    class SugerenciaCitaSerializer(serializers.ModelSerializer):
        psicologo_nombre = serializers.SerializerMethodField(read_only=True)
        paciente_nombre = serializers.SerializerMethodField(read_only=True)

        class Meta:
            model = SugerenciaCita
            fields = [
                "id", "psicologo", "psicologo_nombre",
                "paciente", "paciente_nombre",
                "inicio", "fin", "score", "fuente", "estado", "notas",
                "creado_en", "actualizado_en",
            ]
            read_only_fields = ("estado", "creado_en", "actualizado_en")

        def get_psicologo_nombre(self, obj):
            try:
                return f"{obj.psicologo.nombre} {obj.psicologo.apellido}".strip()
            except Exception:
                return None

        def get_paciente_nombre(self, obj):
            try:
                p = obj.paciente
                return f"{p.nombre} {p.apellido}".strip() if p else None
            except Exception:
                return None
