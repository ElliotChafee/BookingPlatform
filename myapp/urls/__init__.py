from django.urls import path, include
from django.views.decorators.cache import never_cache
from ..views.worker_views import CustomLoginView, update_has_met, demo_login
from django.contrib.auth import views as auth_views
from django.views.generic import TemplateView




urlpatterns = [

    path("client/", include(("myapp.urls.client_urls", "client"), namespace="client")),
    path("worker/", include(("myapp.urls.worker_urls", "worker"), namespace="worker")),
    path('demo-login/<str:role>/', demo_login, name='demo_login'),


    # Auth
    path('login/', never_cache(CustomLoginView.as_view(template_name='login.html')), name='login'),
    path('accounts/login/', never_cache(CustomLoginView.as_view(template_name='login.html'))),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # AJAX
    path('update-has-met/', update_has_met, name='update_has_met'),

    path(
        "privacy/",
        TemplateView.as_view(template_name="privacy_policy.html"),
        name="privacy",
    ),

    path(
        "terms/",
        TemplateView.as_view(template_name="terms_of_service.html"),
        name="terms",


    ),
]
