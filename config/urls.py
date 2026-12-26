from django.contrib import admin
from django.urls import path, include

from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/v1/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/laundry/", include("apps.laundry_services.urls")),
    path("api/v1/customers/", include("apps.customers.urls")),
    path("api/v1/bookings/", include("apps.bookings.urls")),
    path("api/v1/logistics/", include("apps.logistics.urls")),
    path("api/v1/laundry-operations/", include("apps.orders.urls")),
]
