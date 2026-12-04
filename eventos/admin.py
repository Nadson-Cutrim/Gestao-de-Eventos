from django.contrib import admin
from django.contrib import admin

from .models import Evento


@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = ('nome', 'local', 'data_evento', 'capacidade',
                    'ingressos_vendidos', 'preco_ingresso', 'status')
    list_filter = ('status', 'local', 'data_evento')
    search_fields = ('nome', 'local')

# Register your models here.
