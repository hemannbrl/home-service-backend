"""Root URL configuration."""
from django.conf import settings
from django.contrib import admin
from django.urls import include, path

from shared.views import health_check

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health_check, name="health-check"),
    path("metrics/", include("django_prometheus.urls")),  # HSI-35
    path("api/v1/", include("config.api_urls")),
]

if settings.DEBUG:
    # Local dev storage endpoints (back the in-memory storage backend).
    from shared.storage.dev_views import dev_media, dev_upload

    urlpatterns += [
        path("_dev_upload/<path:storage_key>", dev_upload),
        path("_dev_media/<path:storage_key>", dev_media),
    ]
    try:
        import debug_toolbar

        urlpatterns += [path("__debug__/", include(debug_toolbar.urls))]
    except ImportError:
        pass
