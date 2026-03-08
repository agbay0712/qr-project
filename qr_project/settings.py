"""
Django settings for qr_project project.
"""

from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-ikjg9_^lcpx%-2ku=yzl(#jfltaja2@j-n7ux6)um7^fo4@bwu'

DEBUG = True

ALLOWED_HOSTS = []


# ══════════════════════════════════════════════
# INSTALLED APPS
# ══════════════════════════════════════════════
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',       # required by allauth

    'generator',

    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
]


# ══════════════════════════════════════════════
# MIDDLEWARE
# ══════════════════════════════════════════════
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',  # required by allauth
]


# ══════════════════════════════════════════════
# TEMPLATES
# ══════════════════════════════════════════════
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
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

ROOT_URLCONF = 'qr_project.urls'
WSGI_APPLICATION = 'qr_project.wsgi.application'


# ══════════════════════════════════════════════
# DATABASE
# ══════════════════════════════════════════════
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# ══════════════════════════════════════════════
# AUTH
# ══════════════════════════════════════════════
AUTH_USER_MODEL = "generator.User"

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

AUTHENTICATION_BACKENDS = [
    # Default Django backend — keeps your existing username/password login working
    'django.contrib.auth.backends.ModelBackend',
    # allauth backend — handles Google OAuth
    'allauth.account.auth_backends.AuthenticationBackend',
]


# ══════════════════════════════════════════════
# ALLAUTH SETTINGS
# ══════════════════════════════════════════════
SITE_ID = 1
LOGIN_URL = '/qr/login/'
LOGIN_REDIRECT_URL = '/qr/home'           # where to go after successful login
ACCOUNT_LOGOUT_REDIRECT_URL = '/qr/login/'

SOCIALACCOUNT_LOGIN_ON_GET = True  # skip the "confirm" screen after Google login
SOCIALACCOUNT_AUTO_SIGNUP = True   # auto-create account on first Google login

# Tell allauth not to require email verification or a username form
# so Google login works smoothly without interrupting the user
ACCOUNT_EMAIL_REQUIRED = True
ACCOUNT_USERNAME_REQUIRED = False
ACCOUNT_AUTHENTICATION_METHOD = 'username_email'
ACCOUNT_EMAIL_VERIFICATION = 'none'

SOCIALACCOUNT_ADAPTER     = 'generator.adapter.SocialAccountAdapter'
ACCOUNT_ADAPTER           = 'generator.adapter.AccountAdapter'
ACCOUNT_SIGNUP_FORM_CLASS = None
SOCIALACCOUNT_FORMS       = {}
# Force allauth to never show the intermediate signup page
ACCOUNT_UNIQUE_EMAIL      = True
SOCIALACCOUNT_STORE_TOKENS = False

SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'SCOPE': ['profile', 'email'],
        'AUTH_PARAMS': {'access_type': 'online'},
        'FETCH_USERINFO': True,
    }
}


# ══════════════════════════════════════════════
# INTERNATIONALIZATION
# ══════════════════════════════════════════════
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True


# ══════════════════════════════════════════════
# STATIC FILES
# ══════════════════════════════════════════════
STATIC_URL = '/static/'
STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')


# ══════════════════════════════════════════════
# EMAIL
# ══════════════════════════════════════════════
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'you663319@gmail.com'
EMAIL_HOST_PASSWORD = 'vsqsekzfyuugoqow'




from dotenv import load_dotenv
load_dotenv()

SECRET_KEY = os.environ.get('SECRET_KEY')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD')