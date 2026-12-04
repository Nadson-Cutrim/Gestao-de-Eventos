from django.shortcuts import render

# Create your views here.
# Projeto Gestão de Eventos
from django.db import transaction
from django.db.models import Count, Sum, F
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Evento
from .serializers import EventoSerializer


class EventoViewSet(viewsets.ModelViewSet):
    """CRUD de eventos (ModelViewSet + DefaultRouter)."""

    queryset = Evento.objects.all()
    serializer_class = EventoSerializer
    search_fields = ['nome', 'local']
    ordering_fields = ['data_evento', 'preco_ingresso', 'nome']

    def get_queryset(self):
        qs = super().get_queryset()
        status_param = self.request.query_params.get('status')
        local = self.request.query_params.get('local')
        if status_param:
            qs = qs.filter(status=status_param)
        if local:
            qs = qs.filter(local__icontains=local)
        return qs

    @action(detail=True, methods=['post'])
    def vender_ingresso(self, request, pk=None):
        """Vende 1 ingresso (ou `quantidade` ingressos). 409 se lotado ou não aberto."""
        quantidade = request.data.get('quantidade', 1)
        try:
            quantidade = int(quantidade)
            if quantidade < 1:
                raise ValueError
        except (TypeError, ValueError):
            return Response(
                {'detail': 'A quantidade deve ser um inteiro maior que 0.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            evento = self.get_object()
            evento = Evento.objects.select_for_update().get(pk=evento.pk)

            if evento.status != Evento.Status.ABERTO:
                return Response(
                    {'detail': 'Evento não está aberto para venda de ingressos.'},
                    status=status.HTTP_409_CONFLICT,
                )
            if evento.lotado:
                return Response(
                    {'detail': 'Evento lotado: não há ingressos disponíveis.'},
                    status=status.HTTP_409_CONFLICT,
                )
            if evento.ingressos_vendidos + quantidade > evento.capacidade:
                disponiveis = evento.capacidade - evento.ingressos_vendidos
                return Response(
                    {'detail': f'Só restam {disponiveis} ingresso(s) disponível(is).'},
                    status=status.HTTP_409_CONFLICT,
                )
            evento.ingressos_vendidos = F('ingressos_vendidos') + quantidade
            evento.save(update_fields=['ingressos_vendidos'])
            evento.refresh_from_db()

        return Response(self.get_serializer(evento).data, status=status.HTTP_200_OK)


class ResumoEventosView(APIView):
    """Rota auxiliar escrita com APIView: GET /api/eventos/resumo/"""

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
        receita = sum(e.ingressos_vendidos * e.preco_ingresso for e in Evento.objects.all())
        return Response({
            'total_eventos': totais['total_eventos'],
            'por_status': {s: por_status.get(s, 0) for s, _ in Evento.Status.choices},
            'ingressos_vendidos': totais['ingressos_vendidos'] or 0,
            'capacidade_total': totais['capacidade_total'] or 0,
            'receita_estimada': str(receita),
        })
