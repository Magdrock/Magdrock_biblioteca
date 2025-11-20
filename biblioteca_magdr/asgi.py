"""
ASGI config for biblioteca_magdr project.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'biblioteca_magdr.settings')

application = get_asgi_application()