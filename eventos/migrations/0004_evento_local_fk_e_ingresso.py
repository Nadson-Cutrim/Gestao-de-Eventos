from django.db import migrations, models
import django.db.models.deletion




class Migration(migrations.Migration):
    """Passo 3 de 3: troca o campo texto pela chave estrangeira e cria Ingresso."""


    dependencies = [
        ('eventos', '0003_migrar_locais'),
    ]


    operations = [
        migrations.RemoveField(model_name='evento', name='local'),
        migrations.RenameField(model_name='evento', old_name='local_novo', new_name='local'),
        migrations.AlterField(
            model_name='evento',
            name='local',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='eventos', to='eventos.local',
            ),
        ),
        migrations.CreateModel(
            name='Ingresso',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('codigo', models.CharField(max_length=20, unique=True)),
                ('tipo', models.CharField(choices=[('pista', 'Pista'), ('vip', 'VIP'), ('meia', 'Meia-entrada')], default='pista', max_length=10)),
                ('valor_pago', models.DecimalField(decimal_places=2, max_digits=8)),
                ('usado', models.BooleanField(default=False)),
                ('data_compra', models.DateTimeField(auto_now_add=True)),
                ('evento', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='ingressos', to='eventos.evento')),
                ('participante', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='ingressos', to='eventos.participante')),
            ],
            options={
                'ordering': ['-data_compra', '-id'],
            },
        ),
    ]
