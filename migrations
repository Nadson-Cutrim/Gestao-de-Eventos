from django.db import migrations, models

class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Evento",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("nome", models.CharField(max_length=150)),
                ("local", models.CharField(max_length=150)),
                ("data_evento", models.DateTimeField()),
                ("capacidade", models.PositiveIntegerField()),
                ("ingressos_vendidos", models.PositiveIntegerField(default=0)),
                ("preco_ingresso", models.DecimalField(decimal_places=2, max_digits=8)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("planejado", "Planejado"),
                            ("aberto", "Aberto"),
                            ("encerrado", "Encerrado"),
                        ],
                        default="planejado",
                        max_length=10,
                    ),
                ),
                ("criado_em", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "ordering": ["data_evento"],
            },
        ),
    ]
