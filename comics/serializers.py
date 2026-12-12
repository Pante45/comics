from rest_framework import serializers

from .models import Comic, Editorial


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
