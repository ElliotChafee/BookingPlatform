import os
import django
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from myapp.routing import websocket_urlpatterns

# ✅ Ensure Django settings are loaded
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "AmandaEverythingPets.settings")
django.setup()  # ✅ Initialize Django manually

application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AuthMiddlewareStack(
        URLRouter(websocket_urlpatterns)
    ),
})
