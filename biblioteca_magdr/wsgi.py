"""
WSGI config for biblioteca_magdr project.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'biblioteca_magdr.settings')

application = get_wsgi_application()