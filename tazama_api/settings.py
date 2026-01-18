"""
Django settings for tazama_api project.
"""

from pathlib import Path
import os
import dj_database_url # Helper for Render Databases

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# --- 1. SECURITY SETTINGS ---
# Pull secret key from environment on Render, or use fallback locally
SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-j!^i*_@zhhbd3_=c$8d#5e%_er%xnx3h#4)gtc+=1^5lozdx06')

# Auto-disable DEBUG if running on Render
DEBUG = 'RENDER' not in os.environ

# Allow all hosts (Simplest for Mobile Apps + Cloud)
ALLOWED_HOSTS = ['*']


# --- 2. APPLICATION DEFINITION ---

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # --- 3rd Party Apps ---
    'django.contrib.gis',        # 1. PostGIS for Maps
    'rest_framework',            # 2. API Framework
    'corsheaders',               # 3. Allow Flutter Connection
    
    # --- Local Apps ---
    'rides',                     # 4. Your App
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    
    # [NEW] WhiteNoise: Handles static files on Render
    'whitenoise.middleware.WhiteNoiseMiddleware',
    
    # [IMPORTANT] CORS: Must be before CommonMiddleware
    'corsheaders.middleware.CorsMiddleware',
    
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'tazama_api.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'tazama_api.wsgi.application'


# --- 3. DATABASE CONFIGURATION ---
# Logic: If on Render, use their DB. If local, use your PostGIS config.

DATABASES = {
    'default': {
        'ENGINE': 'django.contrib.gis.db.backends.postgis',
        'NAME': 'tazama_ride',
        'USER': 'tazama_admin',
        'PASSWORD': 'strong_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}

# If we are on Render (DATABASE_URL exists), override the default
if 'DATABASE_URL' in os.environ:
    DATABASES['default'] = dj_database_url.config(
        conn_max_age=600,
        ssl_require=True
    )
    # Force PostGIS engine even on Render
    DATABASES['default']['ENGINE'] = 'django.contrib.gis.db.backends.postgis'


# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True


# --- 4. STATIC FILES (WhiteNoise Setup) ---
STATIC_URL = 'static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'


# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# --- CUSTOM SETTINGS ---

# 1. Use our Custom User Model
AUTH_USER_MODEL = 'rides.User'

# 2. CORS Settings (Allow Flutter to talk to Django)
CORS_ALLOW_ALL_ORIGINS = True  
CORS_ALLOW_CREDENTIALS = True

# 3. MEDIA FILES (User Uploads)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'