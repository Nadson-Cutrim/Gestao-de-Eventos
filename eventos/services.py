"""Regras de negócio de venda e cancelamento de ingressos.
"""
import secrets
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import F

from .models import Evento, Ingresso


class ConflitoNegocio(Exception):
    """Uma regra de negócio impediu a operação (a API responde 409)."""


def gerar_codigo():
    return 'ING-' + secrets.token_hex(6).upper()  # 16 caracteres (limite do campo: 20)


def calcular_valor(evento, tipo):
    """Meia-entrada paga 50% do preço do evento; os demais tipos pagam o preço cheio."""
    if tipo == Ingresso.Tipo.MEIA:
        return (evento.preco_ingresso / 2).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return evento.preco_ingresso


def vender_ingressos(evento_id, participante, tipo=Ingresso.Tipo.PISTA, quantidade=1):
    """Registra `quantidade` ingressos. Devolve (evento_atualizado, [ingressos])."""
    with transaction.atomic():
        # select_for_update trava a linha: duas vendas simultâneas não passam da capacidade.
        evento = Evento.objects.select_for_update().get(pk=evento_id)

        if evento.status != Evento.Status.ABERTO:
            raise ConflitoNegocio('Evento não está aberto para venda de ingressos.')
        if evento.lotado:
            raise ConflitoNegocio('Evento lotado: não há ingressos disponíveis.')
        disponiveis = evento.capacidade - evento.ingressos_vendidos
        if quantidade > disponiveis:
            raise ConflitoNegocio(f'Só restam {disponiveis} ingresso(s) disponível(is).')

        valor = calcular_valor(evento, tipo)
        ingressos = [
            Ingresso.objects.create(
                codigo=gerar_codigo(), tipo=tipo, valor_pago=valor,
                evento=evento, participante=participante,
            )
            for _ in range(quantidade)
        ]
        Evento.objects.filter(pk=evento.pk).update(
            ingressos_vendidos=F('ingressos_vendidos') + quantidade
        )
        evento.refresh_from_db()
    return evento, ingressos


def cancelar_ingresso(ingresso):
    """Remove o ingresso e devolve a vaga ao evento."""
    with transaction.atomic():
        evento = Evento.objects.select_for_update().get(pk=ingresso.evento_id)
        ingresso = Ingresso.objects.get(pk=ingresso.pk)
        if ingresso.usado:
            raise ConflitoNegocio('Ingresso já utilizado não pode ser cancelado.')
        ingresso.delete()
        Evento.objects.filter(pk=evento.pk).update(
            ingressos_vendidos=F('ingressos_vendidos') - 1
        )
