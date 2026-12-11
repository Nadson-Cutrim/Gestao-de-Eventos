from django.db import migrations, models
import django.db.models.deletion




class Migration(migrations.Migration):
    """Passo 1 de 3: cria Local e Participante e um campo temporário no Evento."""


    dependencies = [
        ('eventos', '0001_initial'),
    ]


    operations = [
        migrations.CreateModel(
            name='Local',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nome', models.CharField(max_length=120)),
                ('endereco', models.CharField(max_length=200)),
                ('cidade', models.CharField(max_length=80)),
                ('capacidade_maxima', models.PositiveIntegerField()),
            ],
            options={
                'verbose_name_plural': 'locais',
                'ordering': ['nome'],
            },
        ),
        migrations.AddConstraint(
            model_name='local',
            constraint=models.UniqueConstraint(fields=('nome', 'cidade'), name='local_nome_cidade_unico'),
        ),
        migrations.CreateModel(
            name='Participante',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nome', models.CharField(max_length=120)),
                ('email', models.EmailField(max_length=254, unique=True)),
                ('cpf', models.CharField(blank=True, max_length=11, null=True, unique=True)),
                ('telefone', models.CharField(max_length=15)),
            ],
            options={
                'ordering': ['nome'],
            },
        ),
        migrations.AddField(
            model_name='evento',
            name='local_novo',
            field=models.ForeignKey(
                null=True, on_delete=django.db.models.deletion.PROTECT,
                related_name='+', to='eventos.local',
            ),
        ),
    ]
