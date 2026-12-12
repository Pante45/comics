from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Comic, Editorial, Reserva
from .services import crear_reserva
from .validators import normalizar_rut, validar_rut


class EditorialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Editorial
        fields = ('id', 'nombre')


class ComicPublicoSerializer(serializers.ModelSerializer):
    editorial = EditorialSerializer(read_only=True)
    estado = serializers.SerializerMethodField()
    imagen_portada = serializers.SerializerMethodField()

    class Meta:
        model = Comic
        fields = (
            'id',
            'titulo',
            'editorial',
            'precio',
            'numero_tomo',
            'tapa_dura',
            'stock',
            'disponible',
            'estado',
            'imagen_portada',
        )

    def get_estado(self, comic):
        return 'Agotado' if comic.stock == 0 else 'Disponible'

    def get_imagen_portada(self, comic):
        if not comic.imagen_portada:
            return None
        request = self.context['request']
        return request.build_absolute_uri(comic.imagen_portada.url)


class ComicEdicionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comic
        fields = ('precio', 'stock', 'disponible')


class ReservaReadSerializer(serializers.ModelSerializer):
    titulo_comic = serializers.CharField(source='comic.titulo', read_only=True)
    total = serializers.DecimalField(
        max_digits=12,
        decimal_places=0,
        read_only=True,
    )

    class Meta:
        model = Reserva
        fields = (
            'id',
            'comic',
            'titulo_comic',
            'nombre',
            'correo',
            'rut',
            'cantidad',
            'fecha_reserva',
            'codigo',
            'precio_unitario',
            'total',
        )


class ReservaCreateSerializer(serializers.Serializer):
    comic = serializers.PrimaryKeyRelatedField(
        queryset=Comic.objects.all(),
    )
    rut = serializers.CharField(max_length=12)
    cantidad = serializers.IntegerField(min_value=1, max_value=3)

    def validate_rut(self, value):
        rut = normalizar_rut(value)
        try:
            validar_rut(rut)
        except DjangoValidationError as error:
            raise serializers.ValidationError(
                {'detail': error.messages}
            ) from error
        return rut

    def validate(self, attrs):
        comic = attrs['comic']
        cantidad = attrs['cantidad']
        if not comic.disponible:
            raise serializers.ValidationError({
                'detail': 'El cómic solicitado no está disponible.',
            })
        if comic.stock < cantidad:
            raise serializers.ValidationError({
                'detail': 'No hay stock suficiente para esa cantidad.',
            })
        return attrs

    def create(self, validated_data):
        try:
            return crear_reserva(
                comic_id=validated_data['comic'].pk,
                usuario=self.context['request'].user,
                rut=validated_data['rut'],
                cantidad=validated_data['cantidad'],
            )
        except DjangoValidationError as error:
            raise serializers.ValidationError({
                'detail': error.messages,
            }) from error

    def to_representation(self, instance):
        return ReservaReadSerializer(
            instance,
            context=self.context,
        ).data
