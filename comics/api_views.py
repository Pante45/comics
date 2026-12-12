from rest_framework import mixins, permissions, viewsets

from .models import Comic, Editorial
from .serializers import ComicPublicoSerializer, EditorialSerializer


class EditorialListViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = Editorial.objects.all()
    serializer_class = EditorialSerializer
    authentication_classes = ()
    permission_classes = (permissions.AllowAny,)


class ComicReadOnlyViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ComicPublicoSerializer
    authentication_classes = ()
    permission_classes = (permissions.AllowAny,)

    def get_queryset(self):
        comics = Comic.objects.filter(disponible=True).select_related('editorial')
        if self.action != 'list':
            return comics

        editorial_id = self.request.query_params.get('editorial')
        if editorial_id:
            comics = comics.filter(editorial_id=editorial_id)

        buscar = self.request.query_params.get('buscar', '').strip()
        if buscar:
            comics = comics.filter(titulo__icontains=buscar)

        return comics
