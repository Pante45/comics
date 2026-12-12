from django.urls import path
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .api_views import ComicReadOnlyViewSet, EditorialListViewSet, ReservaViewSet

router = SimpleRouter()
router.register('editoriales', EditorialListViewSet, basename='api-editoriales')
router.register('comics', ComicReadOnlyViewSet, basename='api-comics')
router.register('reservas', ReservaViewSet, basename='api-reservas')

urlpatterns = [
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    *router.urls,
]
