from django.db import models


class Local(models.Model):
    """Espaço onde os eventos acontecem."""

    nome = models.CharField(max_length=120)
    endereco = models.CharField(max_length=200)
    cidade = models.CharField(max_length=80)
    capacidade_maxima = models.PositiveIntegerField()

    class Meta:
        ordering = ['nome']
        verbose_name_plural = 'locais'
        constraints = [
            # O mesmo espaço não pode ser cadastrado duas vezes na mesma cidade.
            models.UniqueConstraint(fields=['nome', 'cidade'], name='local_nome_cidade_unico'),
        ]

    def __str__(self):
        return f'{self.nome} ({self.cidade})'


class Participante(models.Model):
    """Quem compra ingresso."""

    nome = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    cpf = models.CharField(max_length=11, unique=True, null=True, blank=True)
    telefone = models.CharField(max_length=15)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return f'{self.nome} <{self.email}>'


class Evento(models.Model):
    class Status(models.TextChoices):
        PLANEJADO = 'planejado', 'Planejado'
        ABERTO = 'aberto', 'Aberto'
        ENCERRADO = 'encerrado', 'Encerrado'

    nome = models.CharField(max_length=150)
    # PROTECT: não deixa apagar um Local que ainda tem eventos cadastrados.
    local = models.ForeignKey(Local, on_delete=models.PROTECT, related_name='eventos')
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
        return f'{self.nome} - {self.local.nome} ({self.get_status_display()})'

    @property
    def lotado(self):
        return self.ingressos_vendidos >= self.capacidade


class Ingresso(models.Model):
    """Cada ingresso vendido fica registrado aqui."""

    class Tipo(models.TextChoices):
        PISTA = 'pista', 'Pista'
        VIP = 'vip', 'VIP'
        MEIA = 'meia', 'Meia-entrada'

    codigo = models.CharField(max_length=20, unique=True)
    tipo = models.CharField(max_length=10, choices=Tipo.choices, default=Tipo.PISTA)
    valor_pago = models.DecimalField(max_digits=8, decimal_places=2)
    usado = models.BooleanField(default=False)
    data_compra = models.DateTimeField(auto_now_add=True)
    # PROTECT nos dois lados: um evento ou participante com ingressos vendidos
    # não pode ser apagado, para não perder o histórico de vendas.
    evento = models.ForeignKey(Evento, on_delete=models.PROTECT, related_name='ingressos')
    participante = models.ForeignKey(
        Participante, on_delete=models.PROTECT, related_name='ingressos'
    )

    class Meta:
        ordering = ['-data_compra', '-id']

    def __str__(self):
        return f'{self.codigo} - {self.get_tipo_display()} - {self.evento.nome}'