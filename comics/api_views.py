from rest_framework import mixins, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication

from .models import Comic, Editorial, Reserva
from .serializers import (
    ComicEdicionSerializer,
    ComicPublicoSerializer,
    EditorialSerializer,
    ReservaCreateSerializer,
    ReservaReadSerializer,
)


class EditorialListViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = Editorial.objects.all()
    serializer_class = EditorialSerializer
    authentication_classes = ()
    permission_classes = (permissions.AllowAny,)


class ComicStaffEditPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        if request.method != 'PATCH':
            return True
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_staff
        )


class ComicReadOnlyViewSet(
    mixins.UpdateModelMixin,
    viewsets.ReadOnlyModelViewSet,
):
    authentication_classes = (JWTAuthentication,)
    permission_classes = (ComicStaffEditPermission,)

    def get_serializer_class(self):
        if self.action in {'update', 'partial_update'}:
            return ComicEdicionSerializer
        return ComicPublicoSerializer

    def update(self, request, *args, **kwargs):
        if not kwargs.get('partial'):
            return Response(status=status.HTTP_405_METHOD_NOT_ALLOWED)
        return super().update(request, *args, **kwargs)

    def get_queryset(self):
        comics = Comic.objects.select_related('editorial')
        if not (
            self.request.user.is_authenticated
            and self.request.user.is_staff
        ):
            comics = comics.filter(disponible=True)
        if self.action != 'list':
            return comics

        editorial_id = self.request.query_params.get('editorial')
        if editorial_id:
            comics = comics.filter(editorial_id=editorial_id)

        buscar = self.request.query_params.get('buscar', '').strip()
        if buscar:
            comics = comics.filter(titulo__icontains=buscar)

        return comics


class ReservaViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    authentication_classes = (JWTAuthentication,)
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return Reserva.objects.filter(
            usuario=self.request.user,
        ).select_related('comic').order_by('-fecha_reserva', '-pk')

    def get_serializer_class(self):
        if self.action == 'create':
            return ReservaCreateSerializer
        return ReservaReadSerializer
