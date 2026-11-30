from django.urls import path
from rest_framework.routers import SimpleRouter

from apps.auths.views import TokenRefreshHeaderView, UserViewSet

router = SimpleRouter(trailing_slash=False)
router.register("users", UserViewSet, basename="user")

urlpatterns = [
    path("token/refresh", TokenRefreshHeaderView.as_view(), name="token-refresh"),
    *router.urls,
]
