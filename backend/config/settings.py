"""
Django settings for config project.
"""

from pathlib import Path
from datetime import timedelta

BASE_DIR = Path(__file__).resolve().parent.parent

# ────────────────────────────────────────────────────────────────
# Seguridad (solo desarrollo)
SECRET_KEY = "django-insecure-l45@^1p$(w$_knxew=@v9j26w079-f!f#!o$scv6g=jx)*2iqt"
DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]

# ────────────────────────────────────────────────────────────────
# Apps
INSTALLED_APPS = [
    # Tema moderno para /admin (debe ir antes que 'django.contrib.admin')
    "jazzmin",

    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Terceros
    "rest_framework",
    "corsheaders",
    
    # Propias
    "api",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",

    # CORS antes de CommonMiddleware
    "corsheaders.middleware.CorsMiddleware",

    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# ────────────────────────────────────────────────────────────────
# Base de datos (PostgreSQL)
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "consultorio",
        "USER": "postgres",
        "PASSWORD": "",           # en tu caso, vacío
        "HOST": "127.0.0.1",
        "PORT": "5432",
    }
}

# ────────────────────────────────────────────────────────────────
# Passwords
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ────────────────────────────────────────────────────────────────
# Internacionalización
LANGUAGE_CODE = "es"
TIME_ZONE = "America/La_Paz"
USE_I18N = True
USE_TZ = True

# ────────────────────────────────────────────────────────────────
# Estáticos
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ────────────────────────────────────────────────────────────────
# CORS (Vite)
CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
CSRF_TRUSTED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

# ────────────────────────────────────────────────────────────────
# DRF + JWT
REST_FRAMEWORK = {
    # Puedes dejar AllowAny y proteger por-vista con @permission_classes
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=120),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "AUTH_HEADER_TYPES": ("Bearer",),
    "AUTH_TOKEN_CLASSES": ("rest_framework_simplejwt.tokens.AccessToken",),
}

# ────────────────────────────────────────────────────────────────
# Jazzmin (look moderno del admin)
JAZZMIN_SETTINGS = {
    "site_title": "Administración • Resoluciones Integrales",
    "site_header": "Resoluciones Integrales",
    "site_brand": "Panel de administración",
    "welcome_sign": "Bienvenido/a",
    "copyright": "© 2025 Resoluciones Integrales",

    "search_model": ["api.Paciente", "api.Cita", "auth.User"],

    "topmenu_links": [
        {"name": "Inicio", "url": "admin:index", "permissions": ["auth.view_user"]},
        {"name": "API (DRF)", "url": "/api/", "new_window": True},
        {"name": "Frontend", "url": "http://localhost:5173/", "new_window": True},
    ],

    "icons": {
        "api.Paciente": "fas fa-user-injured",
        "api.Psicologo": "fas fa-user-md",
        "api.Cita": "fas fa-calendar-check",
        "api.SolicitudCita": "fas fa-envelope-open-text",
        "api.Disponibilidad": "fas fa-clock",
        "api.DiarioEmocional": "fas fa-book",
        "auth.User": "fas fa-user",
        "auth.Group": "fas fa-users",
    },

    "order_with_respect_to": ["api", "auth"],
    "changeform_format": "horizontal_tabs",
    "related_modal_active": True,
    "show_ui_builder": False,
    "show_sidebar": True,
    "navigation_expanded": True,
}

JAZZMIN_UI_TWEAKS = {
    "theme": "darkly",  # prueba "cyborg" o "solar" si te gusta más
    "navbar": "navbar-dark",
    "brand_colour": "navbar-dark bg-primary",
    "accent": "accent-info",
    "button_classes": {
        "primary": "btn-primary",
        "secondary": "btn-secondary",
        "info": "btn-info",
        "warning": "btn-warning",
        "danger": "btn-danger",
        "success": "btn-success",
    },
}
