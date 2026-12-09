from django.contrib import admin

from .models import Evento, Ingresso, Local, Participante


class IngressoInline(admin.TabularInline):
    """Mostra os ingressos dentro do evento / participante (somente leitura).

    Ingressos são criados pela API (venda), que também atualiza o contador do
    evento; por isso o admin só consulta.
    """

    model = Ingresso
    extra = 0
    can_delete = False
    fields = ('codigo', 'tipo', 'valor_pago', 'usado', 'data_compra')
    readonly_fields = fields
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Local)
class LocalAdmin(admin.ModelAdmin):
    list_display = ('nome', 'cidade', 'endereco', 'capacidade_maxima')
    list_filter = ('cidade',)
    search_fields = ('nome', 'cidade', 'endereco')


@admin.register(Participante)
class ParticipanteAdmin(admin.ModelAdmin):
    list_display = ('nome', 'email', 'cpf', 'telefone')
    list_filter = ('ingressos__tipo',)
    search_fields = ('nome', 'email', 'cpf')
    inlines = [IngressoInline]


@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = ('nome', 'local', 'data_evento', 'capacidade',
                    'ingressos_vendidos', 'preco_ingresso', 'status')
    list_filter = ('status', 'local', 'data_evento')
    search_fields = ('nome', 'local__nome', 'local__cidade')
    readonly_fields = ('ingressos_vendidos',)
    inlines = [IngressoInline]


@admin.register(Ingresso)
class IngressoAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'tipo', 'evento', 'participante', 'valor_pago', 'usado', 'data_compra')
    list_filter = ('tipo', 'usado', 'evento')
    search_fields = ('codigo', 'participante__nome', 'participante__email', 'evento__nome')
    # Só o check-in ("usado") pode ser alterado aqui; vender/cancelar é pela API.
    readonly_fields = ('codigo', 'tipo', 'valor_pago', 'evento', 'participante', 'data_compra')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False