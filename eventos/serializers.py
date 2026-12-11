from django.db.models import Max
from django.utils import timezone
from rest_framework import serializers

from .models import Evento, Ingresso, Local, Participante


class LocalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Local
        fields = ['id', 'nome', 'endereco', 'cidade', 'capacidade_maxima']
        read_only_fields = ['id']

    def validate_capacidade_maxima(self, valor):
        if valor <= 0:
            raise serializers.ValidationError('A capacidade máxima deve ser maior que 0.')
        if self.instance:
            maior = self.instance.eventos.aggregate(m=Max('capacidade'))['m'] or 0
            if valor < maior:
                raise serializers.ValidationError(
                    f'Há evento neste local com capacidade {maior}; '
                    'a capacidade máxima não pode ser menor que ela.'
                )
        return valor


class ParticipanteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Participante
        fields = ['id', 'nome', 'email', 'cpf', 'telefone']
        read_only_fields = ['id']

    def validate_cpf(self, valor):
        # CPF é opcional: texto vazio vira NULL, para vários participantes sem CPF
        # não colidirem na regra de unicidade.
        if valor in (None, ''):
            return None
        if not (valor.isdigit() and len(valor) == 11):
            raise serializers.ValidationError('O CPF deve ter exatamente 11 dígitos numéricos.')
        return valor


class EventoSerializer(serializers.ModelSerializer):
    ingressos_disponiveis = serializers.SerializerMethodField()
    local_nome = serializers.CharField(source='local.nome', read_only=True)

    class Meta:
        model = Evento
        fields = [
            'id', 'nome', 'local', 'local_nome', 'data_evento', 'capacidade',
            'ingressos_vendidos', 'ingressos_disponiveis',
            'preco_ingresso', 'status', 'criado_em',
        ]
        read_only_fields = [
            'id', 'local_nome', 'ingressos_vendidos', 'ingressos_disponiveis', 'criado_em',
        ]
        extra_kwargs = {
            'local': {
                'error_messages': {
                    'does_not_exist': 'O local informado não existe.',
                    'incorrect_type': 'Informe o id do local (um número).',
                    'required': 'Informe o id do local.',
                    'null': 'Informe o id do local.',
                }
            }
        }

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
        # O evento precisa caber no local escolhido.
        if 'local' in dados or 'capacidade' in dados:
            local = dados.get('local', getattr(self.instance, 'local', None))
            if local is not None and capacidade is not None and capacidade > local.capacidade_maxima:
                raise serializers.ValidationError({
                    'capacidade': (
                        f'A capacidade do evento ({capacidade}) excede a capacidade '
                        f'máxima do local ({local.capacidade_maxima}).'
                    )
                })
        return dados


class IngressoSerializer(serializers.ModelSerializer):
    evento_nome = serializers.CharField(source='evento.nome', read_only=True)
    participante_nome = serializers.CharField(source='participante.nome', read_only=True)

    class Meta:
        model = Ingresso
        fields = [
            'id', 'codigo', 'tipo', 'valor_pago', 'usado', 'data_compra',
            'evento', 'evento_nome', 'participante', 'participante_nome',
        ]
        read_only_fields = [
            'id', 'codigo', 'valor_pago', 'data_compra', 'evento_nome', 'participante_nome',
        ]
        extra_kwargs = {
            'evento': {'error_messages': {
                'does_not_exist': 'O evento informado não existe.',
                'incorrect_type': 'Informe o id do evento (um número).',
                'required': 'Informe o id do evento.',
                'null': 'Informe o id do evento.',
            }},
            'participante': {'error_messages': {
                'does_not_exist': 'O participante informado não existe.',
                'incorrect_type': 'Informe o id do participante (um número).',
                'required': 'Informe o id do participante.',
                'null': 'Informe o id do participante.',
            }},
        }

    def validate(self, dados):
        if self.instance:
            for campo in ('evento', 'participante'):
                if campo in dados and dados[campo] != getattr(self.instance, campo):
                    raise serializers.ValidationError(
                        {campo: f'O {campo} de um ingresso já vendido não pode ser alterado.'}
                    )
        return dados

    def create(self, validated_data):
        # Criar ingresso = vender ingresso: passa pela mesma regra de negócio da ação.
        from .services import vender_ingressos
        _, ingressos = vender_ingressos(
            validated_data['evento'].pk, validated_data['participante'],
            validated_data.get('tipo', Ingresso.Tipo.PISTA), 1,
        )
        return ingressos[0]


class VendaSerializer(serializers.Serializer):
    """Entrada da ação POST /api/eventos/{id}/vender_ingresso/."""

    participante = serializers.PrimaryKeyRelatedField(
        queryset=Participante.objects.all(),
        error_messages={
            'required': 'Informe o id do participante que está comprando.',
            'null': 'Informe o id do participante que está comprando.',
            'does_not_exist': 'O participante informado não existe.',
            'incorrect_type': 'Informe o id do participante (um número).',
        },
    )
    tipo = serializers.ChoiceField(
        choices=Ingresso.Tipo.choices, default=Ingresso.Tipo.PISTA,
        error_messages={'invalid_choice': 'Tipo inválido. Use pista, vip ou meia.'},
    )
    quantidade = serializers.IntegerField(
        default=1, min_value=1,
        error_messages={
            'invalid': 'A quantidade deve ser um inteiro maior que 0.',
            'min_value': 'A quantidade deve ser um inteiro maior que 0.',
        },
    )