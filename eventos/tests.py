from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Evento, Ingresso, Local, Participante

URL = '/api/eventos/'
URL_LOCAIS = '/api/locais/'
URL_PARTICIPANTES = '/api/participantes/'
URL_INGRESSOS = '/api/ingressos/'


# ---------- atalhos para criar dados ----------

def criar_local(**extra):
    campos = dict(nome='Arena Fortaleza', endereco='Av. Central, 100',
                  cidade='Fortaleza', capacidade_maxima=1000)
    campos.update(extra)
    return Local.objects.create(**campos)


def criar_participante(**extra):
    campos = dict(nome='Maria Silva', email='maria@exemplo.com', telefone='85999990000')
    campos.update(extra)
    return Participante.objects.create(**campos)


def criar_evento(**extra):
    campos = dict(
        nome='Festival', capacidade=2, preco_ingresso='50.00', status='aberto',
        data_evento=timezone.now() + timedelta(days=5),
    )
    campos.update(extra)
    if 'local' not in campos:
        campos['local'] = criar_local(nome=f"Local {Local.objects.count() + 1}")
    return Evento.objects.create(**campos)


def payload(local_obj, **extra):
    dados = {
        'nome': 'Show de Rock',
        'local': local_obj.id,
        'data_evento': (timezone.now() + timedelta(days=10)).isoformat(),
        'capacidade': 100,
        'preco_ingresso': '80.00',
        'status': 'aberto',
    }
    dados.update(extra)
    return dados


# ================= ENTREGA 1 (ajustada: local agora é chave estrangeira) =================

class CrudTests(APITestCase):
    def setUp(self):
        self.local = criar_local()

    def test_criar_201(self):
        r = self.client.post(URL, payload(self.local), format='json')
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r.data['ingressos_vendidos'], 0)
        self.assertEqual(r.data['local'], self.local.id)
        self.assertEqual(r.data['local_nome'], 'Arena Fortaleza')

    def test_listar_200(self):
        criar_evento(local=self.local)
        r = self.client.get(URL)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['count'], 1)

    def test_detalhar_200_e_404(self):
        e = criar_evento(local=self.local)
        self.assertEqual(self.client.get(f'{URL}{e.id}/').status_code, 200)
        self.assertEqual(self.client.get(f'{URL}9999/').status_code, 404)

    def test_put_200(self):
        e = criar_evento(local=self.local)
        r = self.client.put(f'{URL}{e.id}/', payload(self.local, nome='Novo'), format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['nome'], 'Novo')

    def test_put_incompleto_400(self):
        e = criar_evento(local=self.local)
        r = self.client.put(f'{URL}{e.id}/', {'nome': 'So nome'}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_patch_200(self):
        e = criar_evento(local=self.local)
        r = self.client.patch(f'{URL}{e.id}/', {'nome': 'Parcial'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['nome'], 'Parcial')
        self.assertEqual(r.data['local'], self.local.id)

    def test_delete_204(self):
        e = criar_evento(local=self.local)
        self.assertEqual(self.client.delete(f'{URL}{e.id}/').status_code, 204)
        self.assertFalse(Evento.objects.filter(id=e.id).exists())

    def test_405_verbo_nao_permitido(self):
        self.assertEqual(self.client.put(URL, {}, format='json').status_code, 405)
        self.assertEqual(self.client.delete(URL).status_code, 405)


class ValidacaoTests(APITestCase):
    def setUp(self):
        self.local = criar_local()

    def test_capacidade_zero_400(self):
        r = self.client.post(URL, payload(self.local, capacidade=0), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('maior que 0', str(r.data['capacidade'][0]))

    def test_data_passada_na_criacao_400(self):
        passado = (timezone.now() - timedelta(days=1)).isoformat()
        r = self.client.post(URL, payload(self.local, data_evento=passado), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('futuro', str(r.data['data_evento'][0]))

    def test_edicao_de_evento_passado_permitida(self):
        e = criar_evento(local=self.local, data_evento=timezone.now() - timedelta(days=3))
        r = self.client.patch(f'{URL}{e.id}/', {'status': 'encerrado'}, format='json')
        self.assertEqual(r.status_code, 200)

    def test_capacidade_menor_que_vendidos_400(self):
        e = criar_evento(local=self.local, capacidade=10, ingressos_vendidos=8)
        r = self.client.patch(f'{URL}{e.id}/', {'capacidade': 5}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_ingressos_vendidos_e_somente_leitura(self):
        r = self.client.post(URL, payload(self.local, ingressos_vendidos=50), format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['ingressos_vendidos'], 0)


class FiltroTests(APITestCase):
    def setUp(self):
        self.fortaleza = criar_local(nome='Fortaleza Arena', cidade='Fortaleza')
        self.recife = criar_local(nome='Recife Hall', cidade='Recife')
        criar_evento(nome='A', local=self.fortaleza, status='aberto')
        criar_evento(nome='B', local=self.recife, status='planejado')
        criar_evento(nome='C', local=self.fortaleza, status='encerrado')

    def test_filtro_status(self):
        r = self.client.get(URL, {'status': 'aberto'})
        self.assertEqual([e['nome'] for e in r.data['results']], ['A'])

    def test_filtro_local_por_texto_continua_funcionando(self):
        r = self.client.get(URL, {'local': 'fortaleza'})
        self.assertEqual(r.data['count'], 2)

    def test_filtros_combinados(self):
        r = self.client.get(URL, {'local': 'fortaleza', 'status': 'encerrado'})
        self.assertEqual([e['nome'] for e in r.data['results']], ['C'])

    def test_search_e_ordering(self):
        self.assertEqual(self.client.get(URL, {'search': 'recife'}).data['count'], 1)
        r = self.client.get(URL, {'ordering': '-nome'})
        self.assertEqual(r.data['results'][0]['nome'], 'C')


class ResumoTests(APITestCase):
    def test_resumo(self):
        criar_evento(capacidade=10, ingressos_vendidos=4, preco_ingresso='10.00')
        criar_evento(status='planejado')
        r = self.client.get(f'{URL}resumo/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['total_eventos'], 2)
        self.assertEqual(r.data['por_status']['aberto'], 1)
        self.assertEqual(r.data['ingressos_vendidos'], 4)
        self.assertEqual(r.data['receita_estimada'], '40.00')

    def test_resumo_agregado_por_relacionamento(self):
        local = criar_local(nome='Praia')
        e1 = criar_evento(local=local, capacidade=10, preco_ingresso='100.00')
        criar_evento(local=local, capacidade=10)
        p = criar_participante()
        self.client.post(f'{URL}{e1.id}/vender_ingresso/', {'participante': p.id, 'tipo': 'pista'}, format='json')
        self.client.post(f'{URL}{e1.id}/vender_ingresso/', {'participante': p.id, 'tipo': 'meia'}, format='json')
        r = self.client.get(f'{URL}resumo/')
        praia = next(x for x in r.data['eventos_por_local'] if x['nome'] == 'Praia')
        self.assertEqual(praia['total'], 2)
        self.assertEqual(r.data['receita_registrada'], '150.00')
        por_tipo = {x['tipo']: x for x in r.data['ingressos_por_tipo']}
        self.assertEqual(por_tipo['meia']['receita'], '50.00')
        self.assertEqual(r.data['total_participantes'], 1)


# ================= ENTREGA 2: relacionamentos =================

class EventoComLocalTests(APITestCase):
    """Chave estrangeira Evento.local -> Local."""

    def setUp(self):
        self.local = criar_local(capacidade_maxima=200)

    def test_local_inexistente_400_com_mensagem_clara(self):
        r = self.client.post(URL, payload(self.local, local=9999), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data['local'][0], 'O local informado não existe.')

    def test_local_ausente_400(self):
        dados = payload(self.local)
        del dados['local']
        r = self.client.post(URL, dados, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data['local'][0], 'Informe o id do local.')

    def test_local_com_tipo_errado_400(self):
        r = self.client.post(URL, payload(self.local, local='abc'), format='json')
        self.assertEqual(r.status_code, 400)

    def test_capacidade_maior_que_a_do_local_400(self):
        r = self.client.post(URL, payload(self.local, capacidade=201), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('excede', str(r.data['capacidade'][0]))

    def test_trocar_para_local_menor_400(self):
        pequeno = criar_local(nome='Pequeno', capacidade_maxima=10)
        e = criar_evento(local=self.local, capacidade=50)
        r = self.client.patch(f'{URL}{e.id}/', {'local': pequeno.id}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_editar_outro_campo_nao_revalida_local(self):
        e = criar_evento(local=self.local, capacidade=50)
        r = self.client.patch(f'{URL}{e.id}/', {'nome': 'Outro nome'}, format='json')
        self.assertEqual(r.status_code, 200)

    def test_filtro_pelo_relacionamento_por_id(self):
        outro = criar_local(nome='Outro', cidade='Sobral')
        criar_evento(nome='A', local=self.local)
        criar_evento(nome='B', local=outro)
        r = self.client.get(URL, {'local': outro.id})
        self.assertEqual([e['nome'] for e in r.data['results']], ['B'])

    def test_filtro_por_cidade_do_local(self):
        outro = criar_local(nome='Outro', cidade='Sobral')
        criar_evento(nome='A', local=self.local)
        criar_evento(nome='B', local=outro)
        r = self.client.get(URL, {'cidade': 'sobral'})
        self.assertEqual([e['nome'] for e in r.data['results']], ['B'])

    def test_apagar_evento_com_ingressos_409(self):
        e = criar_evento(local=self.local)
        p = criar_participante()
        self.client.post(f'{URL}{e.id}/vender_ingresso/', {'participante': p.id}, format='json')
        r = self.client.delete(f'{URL}{e.id}/')
        self.assertEqual(r.status_code, status.HTTP_409_CONFLICT)
        self.assertIn('ingressos', r.data['detail'])
        self.assertTrue(Evento.objects.filter(id=e.id).exists())


class LocalTests(APITestCase):
    def dados(self, **extra):
        d = {'nome': 'Teatro', 'endereco': 'Rua A, 1', 'cidade': 'Fortaleza', 'capacidade_maxima': 500}
        d.update(extra)
        return d

    def test_crud_completo(self):
        r = self.client.post(URL_LOCAIS, self.dados(), format='json')
        self.assertEqual(r.status_code, 201)
        pk = r.data['id']
        self.assertEqual(self.client.get(f'{URL_LOCAIS}{pk}/').status_code, 200)
        self.assertEqual(self.client.get(URL_LOCAIS).status_code, 200)
        r = self.client.put(f'{URL_LOCAIS}{pk}/', self.dados(nome='Teatro 2'), format='json')
        self.assertEqual(r.status_code, 200)
        r = self.client.patch(f'{URL_LOCAIS}{pk}/', {'cidade': 'Sobral'}, format='json')
        self.assertEqual(r.data['cidade'], 'Sobral')
        self.assertEqual(self.client.delete(f'{URL_LOCAIS}{pk}/').status_code, 204)
        self.assertEqual(self.client.get(f'{URL_LOCAIS}{pk}/').status_code, 404)

    def test_nome_e_cidade_nao_repetem_400(self):
        self.client.post(URL_LOCAIS, self.dados(), format='json')
        r = self.client.post(URL_LOCAIS, self.dados(endereco='Outra rua'), format='json')
        self.assertEqual(r.status_code, 400)

    def test_mesmo_nome_em_outra_cidade_permitido(self):
        self.client.post(URL_LOCAIS, self.dados(), format='json')
        r = self.client.post(URL_LOCAIS, self.dados(cidade='Recife'), format='json')
        self.assertEqual(r.status_code, 201)

    def test_capacidade_maxima_zero_400(self):
        r = self.client.post(URL_LOCAIS, self.dados(capacidade_maxima=0), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('maior que 0', str(r.data['capacidade_maxima'][0]))

    def test_reduzir_capacidade_abaixo_de_evento_existente_400(self):
        local = criar_local(capacidade_maxima=500)
        criar_evento(local=local, capacidade=300)
        r = self.client.patch(f'{URL_LOCAIS}{local.id}/', {'capacidade_maxima': 100}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_apagar_local_em_uso_409_e_nao_500(self):
        local = criar_local()
        criar_evento(local=local)
        r = self.client.delete(f'{URL_LOCAIS}{local.id}/')
        self.assertEqual(r.status_code, status.HTTP_409_CONFLICT)
        self.assertIn('eventos', r.data['detail'])
        self.assertTrue(Local.objects.filter(id=local.id).exists())

    def test_apagar_local_sem_eventos_204(self):
        local = criar_local()
        self.assertEqual(self.client.delete(f'{URL_LOCAIS}{local.id}/').status_code, 204)

    def test_filtro_cidade(self):
        criar_local(nome='A', cidade='Fortaleza')
        criar_local(nome='B', cidade='Recife')
        r = self.client.get(URL_LOCAIS, {'cidade': 'recife'})
        self.assertEqual([x['nome'] for x in r.data['results']], ['B'])

    def test_405(self):
        self.assertEqual(self.client.put(URL_LOCAIS, {}, format='json').status_code, 405)


class ParticipanteTests(APITestCase):
    def dados(self, **extra):
        d = {'nome': 'João', 'email': 'joao@exemplo.com', 'cpf': '12345678901', 'telefone': '85988887777'}
        d.update(extra)
        return d

    def test_crud_completo(self):
        r = self.client.post(URL_PARTICIPANTES, self.dados(), format='json')
        self.assertEqual(r.status_code, 201)
        pk = r.data['id']
        self.assertEqual(self.client.get(f'{URL_PARTICIPANTES}{pk}/').status_code, 200)
        self.assertEqual(self.client.put(f'{URL_PARTICIPANTES}{pk}/', self.dados(nome='João 2'), format='json').status_code, 200)
        self.assertEqual(self.client.patch(f'{URL_PARTICIPANTES}{pk}/', {'telefone': '85911112222'}, format='json').status_code, 200)
        self.assertEqual(self.client.delete(f'{URL_PARTICIPANTES}{pk}/').status_code, 204)

    def test_email_duplicado_400(self):
        self.client.post(URL_PARTICIPANTES, self.dados(), format='json')
        r = self.client.post(URL_PARTICIPANTES, self.dados(cpf='99999999999'), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('email', r.data)

    def test_cpf_duplicado_400(self):
        self.client.post(URL_PARTICIPANTES, self.dados(), format='json')
        r = self.client.post(URL_PARTICIPANTES, self.dados(email='outro@exemplo.com'), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('cpf', r.data)

    def test_cpf_invalido_400(self):
        for cpf in ('123', 'abcdefghijk', '123456789012'):
            r = self.client.post(URL_PARTICIPANTES, self.dados(cpf=cpf), format='json')
            self.assertEqual(r.status_code, 400, cpf)
        # curto demais / com letras: mensagem da nossa validação
        for cpf in ('123', 'abcdefghijk'):
            r = self.client.post(URL_PARTICIPANTES, self.dados(cpf=cpf), format='json')
            self.assertIn('11 dígitos', str(r.data['cpf'][0]))

    def test_cpf_e_opcional_e_varios_sem_cpf_sao_permitidos(self):
        d1 = self.dados(email='a@exemplo.com'); del d1['cpf']
        d2 = self.dados(email='b@exemplo.com', cpf='')
        d3 = self.dados(email='c@exemplo.com', cpf=None)
        for d in (d1, d2, d3):
            self.assertEqual(self.client.post(URL_PARTICIPANTES, d, format='json').status_code, 201)
        self.assertEqual(Participante.objects.filter(cpf__isnull=True).count(), 3)

    def test_email_invalido_400(self):
        r = self.client.post(URL_PARTICIPANTES, self.dados(email='sem-arroba'), format='json')
        self.assertEqual(r.status_code, 400)

    def test_apagar_participante_com_ingresso_409(self):
        p = criar_participante()
        e = criar_evento()
        self.client.post(f'{URL}{e.id}/vender_ingresso/', {'participante': p.id}, format='json')
        r = self.client.delete(f'{URL_PARTICIPANTES}{p.id}/')
        self.assertEqual(r.status_code, status.HTTP_409_CONFLICT)
        self.assertIn('ingressos', r.data['detail'])

    def test_busca(self):
        criar_participante(nome='Ana', email='ana@exemplo.com')
        criar_participante(nome='Bruno', email='bruno@exemplo.com')
        r = self.client.get(URL_PARTICIPANTES, {'search': 'bruno'})
        self.assertEqual(r.data['count'], 1)


class VenderIngressoTests(APITestCase):
    """Ação extra: agora cada venda registra Ingresso(s) ligado(s) a um Participante."""

    def setUp(self):
        self.participante = criar_participante()

    def url(self, e):
        return f'{URL}{e.id}/vender_ingresso/'

    def vender(self, e, **extra):
        corpo = {'participante': self.participante.id}
        corpo.update(extra)
        return self.client.post(self.url(e), corpo, format='json')

    def test_venda_ok_registra_ingresso_e_atualiza_contador(self):
        e = criar_evento(capacidade=2, preco_ingresso='100.00')
        r = self.vender(e)
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r.data['evento']['ingressos_vendidos'], 1)
        self.assertEqual(r.data['evento']['ingressos_disponiveis'], 1)
        self.assertEqual(len(r.data['ingressos']), 1)
        ing = Ingresso.objects.get()
        self.assertEqual(ing.evento_id, e.id)
        self.assertEqual(ing.participante_id, self.participante.id)
        self.assertEqual(ing.valor_pago, Decimal('100.00'))
        self.assertEqual(ing.tipo, 'pista')
        self.assertFalse(ing.usado)
        self.assertTrue(ing.codigo.startswith('ING-'))

    def test_venda_com_quantidade_gera_codigos_diferentes(self):
        e = criar_evento(capacidade=5)
        r = self.vender(e, quantidade=3)
        self.assertEqual(r.data['evento']['ingressos_vendidos'], 3)
        codigos = {i['codigo'] for i in r.data['ingressos']}
        self.assertEqual(len(codigos), 3)
        self.assertEqual(Ingresso.objects.count(), 3)

    def test_meia_paga_metade_e_vip_paga_cheio(self):
        e = criar_evento(capacidade=5, preco_ingresso='80.00')
        self.assertEqual(self.vender(e, tipo='meia').data['ingressos'][0]['valor_pago'], '40.00')
        self.assertEqual(self.vender(e, tipo='vip').data['ingressos'][0]['valor_pago'], '80.00')

    def test_lotado_409(self):
        e = criar_evento(capacidade=1, ingressos_vendidos=1)
        r = self.vender(e)
        self.assertEqual(r.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Ingresso.objects.count(), 0)

    def test_venda_ate_lotar_e_depois_409(self):
        e = criar_evento(capacidade=2)
        self.assertEqual(self.vender(e).status_code, 201)
        self.assertEqual(self.vender(e).status_code, 201)
        r = self.vender(e)
        self.assertEqual(r.status_code, 409)
        self.assertIn('lotado', r.data['detail'])
        e.refresh_from_db()
        self.assertEqual(e.ingressos_vendidos, 2)
        self.assertEqual(Ingresso.objects.count(), 2)

    def test_nao_aberto_409(self):
        for st in ('planejado', 'encerrado'):
            e = criar_evento(status=st)
            self.assertEqual(self.vender(e).status_code, 409)
        self.assertEqual(Ingresso.objects.count(), 0)

    def test_quantidade_maior_que_disponivel_409_sem_vender_nada(self):
        e = criar_evento(capacidade=2)
        r = self.vender(e, quantidade=3)
        self.assertEqual(r.status_code, 409)
        self.assertEqual(Ingresso.objects.count(), 0)

    def test_quantidade_invalida_400(self):
        e = criar_evento()
        for q in ('abc', 0, -1):
            self.assertEqual(self.vender(e, quantidade=q).status_code, 400)

    def test_sem_participante_400(self):
        e = criar_evento()
        r = self.client.post(self.url(e), {}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('participante', r.data)

    def test_participante_inexistente_400(self):
        e = criar_evento()
        r = self.client.post(self.url(e), {'participante': 9999}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data['participante'][0], 'O participante informado não existe.')

    def test_tipo_invalido_400(self):
        e = criar_evento()
        self.assertEqual(self.vender(e, tipo='camarote').status_code, 400)

    def test_evento_inexistente_404(self):
        r = self.client.post(f'{URL}999/vender_ingresso/', {'participante': self.participante.id}, format='json')
        self.assertEqual(r.status_code, 404)

    def test_get_nao_permitido_405(self):
        e = criar_evento()
        self.assertEqual(self.client.get(self.url(e)).status_code, 405)


class IngressoTests(APITestCase):
    def setUp(self):
        self.evento = criar_evento(capacidade=3, preco_ingresso='60.00')
        self.participante = criar_participante()

    def comprar(self, **extra):
        corpo = {'evento': self.evento.id, 'participante': self.participante.id, 'tipo': 'vip'}
        corpo.update(extra)
        return self.client.post(URL_INGRESSOS, corpo, format='json')

    def test_post_registra_venda_pela_mesma_regra(self):
        r = self.comprar()
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['evento_nome'], 'Festival')
        self.assertEqual(r.data['participante_nome'], 'Maria Silva')
        self.assertEqual(r.data['valor_pago'], '60.00')
        self.evento.refresh_from_db()
        self.assertEqual(self.evento.ingressos_vendidos, 1)

    def test_post_nao_deixa_definir_campos_automaticos(self):
        r = self.comprar(codigo='HACK', valor_pago='0.01', usado=True)
        self.assertEqual(r.status_code, 201)
        self.assertNotEqual(r.data['codigo'], 'HACK')
        self.assertEqual(r.data['valor_pago'], '60.00')

    def test_post_evento_lotado_409(self):
        self.evento.ingressos_vendidos = 3
        self.evento.save()
        self.assertEqual(self.comprar().status_code, 409)

    def test_post_evento_fechado_409(self):
        self.evento.status = 'encerrado'
        self.evento.save()
        self.assertEqual(self.comprar().status_code, 409)

    def test_post_evento_ou_participante_inexistente_400(self):
        r = self.comprar(evento=9999)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data['evento'][0], 'O evento informado não existe.')
        r = self.comprar(participante=9999)
        self.assertEqual(r.status_code, 400)

    def test_post_tipo_invalido_400(self):
        self.assertEqual(self.comprar(tipo='camarote').status_code, 400)

    def test_detalhar_e_404(self):
        pk = self.comprar().data['id']
        self.assertEqual(self.client.get(f'{URL_INGRESSOS}{pk}/').status_code, 200)
        self.assertEqual(self.client.get(f'{URL_INGRESSOS}9999/').status_code, 404)

    def test_patch_marca_como_usado(self):
        pk = self.comprar().data['id']
        r = self.client.patch(f'{URL_INGRESSOS}{pk}/', {'usado': True}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data['usado'])

    def test_put_completo_200(self):
        pk = self.comprar().data['id']
        corpo = {'evento': self.evento.id, 'participante': self.participante.id, 'tipo': 'pista', 'usado': False}
        self.assertEqual(self.client.put(f'{URL_INGRESSOS}{pk}/', corpo, format='json').status_code, 200)

    def test_nao_pode_trocar_evento_de_ingresso_vendido_400(self):
        pk = self.comprar().data['id']
        outro = criar_evento()
        r = self.client.patch(f'{URL_INGRESSOS}{pk}/', {'evento': outro.id}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_cancelar_devolve_a_vaga(self):
        pk = self.comprar().data['id']
        self.assertEqual(self.client.delete(f'{URL_INGRESSOS}{pk}/').status_code, 204)
        self.evento.refresh_from_db()
        self.assertEqual(self.evento.ingressos_vendidos, 0)
        self.assertFalse(Ingresso.objects.filter(id=pk).exists())

    def test_ingresso_usado_nao_pode_ser_cancelado_409(self):
        pk = self.comprar().data['id']
        self.client.patch(f'{URL_INGRESSOS}{pk}/', {'usado': True}, format='json')
        r = self.client.delete(f'{URL_INGRESSOS}{pk}/')
        self.assertEqual(r.status_code, 409)
        self.evento.refresh_from_db()
        self.assertEqual(self.evento.ingressos_vendidos, 1)

    def test_filtros(self):
        outra = criar_participante(nome='Outra', email='outra@exemplo.com')
        self.comprar(tipo='vip')
        self.comprar(tipo='meia')
        self.client.post(URL_INGRESSOS, {'evento': self.evento.id, 'participante': outra.id}, format='json')
        self.assertEqual(self.client.get(URL_INGRESSOS, {'participante': outra.id}).data['count'], 1)
        self.assertEqual(self.client.get(URL_INGRESSOS, {'tipo': 'meia'}).data['count'], 1)
        self.assertEqual(self.client.get(URL_INGRESSOS, {'evento': self.evento.id}).data['count'], 3)
        self.assertEqual(self.client.get(URL_INGRESSOS, {'usado': 'false'}).data['count'], 3)
        self.assertEqual(self.client.get(URL_INGRESSOS, {'usado': 'true'}).data['count'], 0)

    def test_busca_por_participante(self):
        self.comprar()
        self.assertEqual(self.client.get(URL_INGRESSOS, {'search': 'maria'}).data['count'], 1)
        self.assertEqual(self.client.get(URL_INGRESSOS, {'search': 'zzz'}).data['count'], 0)

    def test_405(self):
        self.assertEqual(self.client.put(URL_INGRESSOS, {}, format='json').status_code, 405)