from django.db.models import Count, Sum
from django.db.models.deletion import ProtectedError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Evento, Ingresso, Local, Participante
from .serializers import (
    EventoSerializer, IngressoSerializer, LocalSerializer,
    ParticipanteSerializer, VendaSerializer,
)
from .services import ConflitoNegocio, cancelar_ingresso, vender_ingressos


class ProtegidoMixin:
    """Apagar um registro que está em uso (on_delete=PROTECT) devolve 409, e não 500."""

    mensagem_protegido = 'Não é possível apagar: o registro está em uso.'

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError as erro:
            return Response(
                {'detail': f'{self.mensagem_protegido} '
                           f'({len(erro.protected_objects)} registro(s) dependente(s)).'},
                status=status.HTTP_409_CONFLICT,
            )

class LocalViewSet(ProtegidoMixin, viewsets.ModelViewSet):
    queryset = Local.objects.all()
    serializer_class = LocalSerializer
    search_fields = ['nome', 'cidade', 'endereco']
    ordering_fields = ['nome', 'cidade', 'capacidade_maxima']
    mensagem_protegido = 'Não é possível apagar este local: existem eventos cadastrados nele.'

    def get_queryset(self):
        qs = super().get_queryset()
        cidade = self.request.query_params.get('cidade')
        return qs.filter(cidade__icontains=cidade) if cidade else qs

class ParticipanteViewSet(ProtegidoMixin, viewsets.ModelViewSet):
    queryset = Participante.objects.all()
    serializer_class = ParticipanteSerializer
    search_fields = ['nome', 'email', 'cpf']
    ordering_fields = ['nome', 'email']
    mensagem_protegido = 'Não é possível apagar este participante: ele possui ingressos.'

class EventoViewSet(ProtegidoMixin, viewsets.ModelViewSet):
    """CRUD de eventos (ModelViewSet + DefaultRouter)."""

    queryset = Evento.objects.select_related('local')
    serializer_class = EventoSerializer
    search_fields = ['nome', 'local__nome', 'local__cidade']
    ordering_fields = ['data_evento', 'preco_ingresso', 'nome']
    mensagem_protegido = 'Não é possível apagar este evento: existem ingressos vendidos para ele.'

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        if params.get('status'):
            qs = qs.filter(status=params['status'])
        local = params.get('local')
        if local:
            # ?local=1 filtra pelo id do Local (relacionamento);
            # ?local=castelao continua funcionando como busca pelo nome (Entrega 1).
            if local.isdigit():
                qs = qs.filter(local_id=int(local))
            else:
                qs = qs.filter(local__nome__icontains=local)
        if params.get('cidade'):
            qs = qs.filter(local__cidade__icontains=params['cidade'])
        return qs

    @action(detail=True, methods=['post'])
    def vender_ingresso(self, request, pk=None):
        """Registra a venda de ingresso(s) para um participante."""
        evento = self.get_object()  # 404 se o evento não existir
        entrada = VendaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        dados = entrada.validated_data

        try:
            evento, ingressos = vender_ingressos(
                evento.pk, dados['participante'], dados['tipo'], dados['quantidade']
            )
        except ConflitoNegocio as erro:
            return Response({'detail': str(erro)}, status=status.HTTP_409_CONFLICT)

        return Response(
            {
                'evento': self.get_serializer(evento).data,
                'ingressos': IngressoSerializer(ingressos, many=True).data,
            },
            status=status.HTTP_201_CREATED,
        )


class IngressoViewSet(viewsets.ModelViewSet):
    queryset = Ingresso.objects.select_related('evento', 'participante')
    serializer_class = IngressoSerializer
    search_fields = ['codigo', 'participante__nome', 'participante__email', 'evento__nome']
    ordering_fields = ['data_compra', 'valor_pago']

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        for campo in ('evento', 'participante'):
            if params.get(campo, '').isdigit():
                qs = qs.filter(**{f'{campo}_id': int(params[campo])})
        if params.get('tipo'):
            qs = qs.filter(tipo=params['tipo'])
        if params.get('usado') in ('true', 'false'):
            qs = qs.filter(usado=params['usado'] == 'true')
        return qs

    def create(self, request, *args, **kwargs):
        try:
            return super().create(request, *args, **kwargs)
        except ConflitoNegocio as erro:
            return Response({'detail': str(erro)}, status=status.HTTP_409_CONFLICT)

    def destroy(self, request, *args, **kwargs):
        try:
            cancelar_ingresso(self.get_object())
        except ConflitoNegocio as erro:
            return Response({'detail': str(erro)}, status=status.HTTP_409_CONFLICT)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ResumoEventosView(APIView):
    """Rota auxiliar : GET /api/eventos/resumo/"""

    def get(self, request):
        por_status = {
            item['status']: item['total']
            for item in Evento.objects.values('status').annotate(total=Count('id'))
        }
        totais = Evento.objects.aggregate(
            total_eventos=Count('id'),
            ingressos_vendidos=Sum('ingressos_vendidos'),
            capacidade_total=Sum('capacidade'),
        )
        receita_estimada = sum(e.ingressos_vendidos * e.preco_ingresso for e in Evento.objects.all())

        # Consultas agregadas sobre os relacionamentos (annotate + Count/Sum).
        eventos_por_local = list(
            Local.objects.annotate(total=Count('eventos'))
            .order_by('-total', 'nome').values('id', 'nome', 'total')
        )
        ingressos_por_tipo = list(
            Ingresso.objects.values('tipo')
            .annotate(total=Count('id'), receita=Sum('valor_pago')).order_by('tipo')
        )
        for linha in ingressos_por_tipo:
            linha['receita'] = str(linha['receita'])

        return Response({
            'total_eventos': totais['total_eventos'],
            'por_status': {s: por_status.get(s, 0) for s, _ in Evento.Status.choices},
            'ingressos_vendidos': totais['ingressos_vendidos'] or 0,
            'capacidade_total': totais['capacidade_total'] or 0,
            'receita_estimada': str(receita_estimada),
            'total_locais': Local.objects.count(),
            'total_participantes': Participante.objects.count(),
            'receita_registrada': str(
                Ingresso.objects.aggregate(r=Sum('valor_pago'))['r'] or 0
            ),
            'eventos_por_local': eventos_por_local,
            'ingressos_por_tipo': ingressos_por_tipo,
        })