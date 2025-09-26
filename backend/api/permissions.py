# backend/api/permissions.py
from rest_framework.permissions import BasePermission, SAFE_METHODS

class IsOwnerOrStaff(BasePermission):
    """
    - Staff/superuser: acceso total.
    - Paciente autenticado: sólo sus propias entradas.
    """

    def has_permission(self, request, view):
        # Permisos a nivel de vista:
        # - Staff puede listar/crear/editar
        # - Usuario normal también, pero el queryset/perform_* lo filtran
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Lectura segura: sí para staff o dueño
        if request.user.is_staff or request.user.is_superuser:
            return True

        # Si el objeto tiene paciente, comparar con el mapeo que haga la vista
        # La vista ya evita que veas objetos de otros, esto es cinturón y tirantes.
        try:
            p = getattr(view, "_current_patient", None)  # la vista lo setea
            if p and obj.paciente_id == p.id_paciente:
                return True
        except Exception:
            pass

        # Para GET de detalle podríamos permitir si coincide por query param,
        # pero preferimos que el queryset ya lo filtre.
        return False
