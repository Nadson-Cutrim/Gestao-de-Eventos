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
