from django.urls import path, include
from ..views.worker_views import CustomLoginView, update_has_met, create_admin_user
from django.contrib.auth import views as auth_views
from django.views.generic import TemplateView




urlpatterns = [

    path("create-admin/", create_admin_user),

    path("client/", include(("myapp.urls.client_urls", "client"), namespace="client")),
    path("worker/", include(("myapp.urls.worker_urls", "worker"), namespace="worker")),


    # Auth
    path('login/', CustomLoginView.as_view(template_name='login.html'), name='login'),
    path('accounts/login/', CustomLoginView.as_view(template_name='login.html')),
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
