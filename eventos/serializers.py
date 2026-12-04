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

    def validate_capacidade(self, valor):
        if valor <= 0:
            raise serializers.ValidationError('A capacidade deve ser maior que 0.')
        return valor

    def validate_data_evento(self, valor):
        # Só exige data futura na criação (não bloqueia edição de eventos antigos).
        if self.instance is None and valor <= timezone.now():
            raise serializers.ValidationError('A data do evento deve estar no futuro.')
        return valor

    def validate_preco_ingresso(self, valor):
            if valor < 0:
                raise serializers.ValidationError('O preço do ingresso não pode ser negativo.')
            return valor
     
    def validate(self, dados):
            capacidade = dados.get('capacidade', getattr(self.instance, 'capacidade', None))
            if self.instance and capacidade is not None and capacidade < self.instance.ingressos_vendidos:
                raise serializers.ValidationError(
                    {'capacidade': 'A capacidade não pode ser menor que os ingressos já vendidos.'}
                )
            return dados
