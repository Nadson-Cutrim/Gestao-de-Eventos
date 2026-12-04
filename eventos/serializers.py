from django.utils import timezone
from rest_framework import serializers

from .models import Evento

class EventoSerializer(serializers.ModelSerializer):
    ingressos_disponiveis = serializers.SerializerMethodField()

    class Meta:
        model = Evento
        fields = [
            'id', 'nome', 'local', 'data_evento', 'capacidade',
            'ingressos_vendidos', 'ingressos_disponiveis',
            'preco_ingresso', 'status', 'criado_em',
        ]
        read_only_fields = ['id', 'ingressos_vendidos', 'ingressos_disponiveis', 'criado_em']

    def get_ingressos_disponiveis(self, obj):
        return max(obj.capacidade - obj.ingressos_vendidos, 0)