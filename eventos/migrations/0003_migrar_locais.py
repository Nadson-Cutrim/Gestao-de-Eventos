from django.db import migrations
from django.db.models import Max




def texto_para_local(apps, schema_editor):
    """Cada texto de local usado na Entrega 1 vira um registro de Local."""
    Evento = apps.get_model('eventos', 'Evento')
    Local = apps.get_model('eventos', 'Local')
    nomes = Evento.objects.values_list('local', flat=True).distinct()
    for nome in nomes:
        maior_capacidade = Evento.objects.filter(local=nome).aggregate(m=Max('capacidade'))['m']
        local, _ = Local.objects.get_or_create(
            nome=nome[:120],
            cidade='Não informada',
            defaults={'endereco': 'Não informado', 'capacidade_maxima': maior_capacidade or 1},
        )
        if local.capacidade_maxima < (maior_capacidade or 0):
            local.capacidade_maxima = maior_capacidade
            local.save(update_fields=['capacidade_maxima'])
        Evento.objects.filter(local=nome).update(local_novo=local)




def local_para_texto(apps, schema_editor):
    Evento = apps.get_model('eventos', 'Evento')
    for evento in Evento.objects.select_related('local_novo'):
        if evento.local_novo_id:
            Evento.objects.filter(pk=evento.pk).update(local=evento.local_novo.nome)




class Migration(migrations.Migration):
    """Passo 2 de 3: converte os textos antigos de local em registros de Local."""


    dependencies = [
        ('eventos', '0002_local_participante'),
    ]


    operations = [
        migrations.RunPython(texto_para_local, local_para_texto),
    ]
