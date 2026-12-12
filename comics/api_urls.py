from rest_framework.routers import SimpleRouter

from .api_views import ComicReadOnlyViewSet, EditorialListViewSet

router = SimpleRouter()
router.register('editoriales', EditorialListViewSet, basename='api-editoriales')
router.register('comics', ComicReadOnlyViewSet, basename='api-comics')

urlpatterns = router.urls
