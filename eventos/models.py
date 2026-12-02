from django.db import models

# Create your models here.
class Evento(models.Model):
    class Status(models.TextChoices):
        PLANEJADO = 'planejado', 'Planejado'
        ABERTO = 'aberto', 'Aberto'
        ENCERRADO = 'encerrado', 'Encerrado'

    nome = models.CharField(max_length=150)
    local = models.CharField(max_length=150)
    data_evento = models.DateTimeField()
    capacidade = models.PositiveIntegerField()
    ingressos_vendidos = models.PositiveIntegerField(default=0)
    preco_ingresso = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PLANEJADO
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['data_evento']

    def __str__(self):
        return f'{self.nome} - {self.local} ({self.get_status_display()})'

    @property
    def lotado(self):
        return self.ingressos_vendidos >= self.capacidade