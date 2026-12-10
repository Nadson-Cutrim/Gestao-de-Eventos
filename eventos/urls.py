from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    EventoViewSet, IngressoViewSet, LocalViewSet,
    ParticipanteViewSet, ResumoEventosView,
)

router = DefaultRouter()
router.register('eventos', EventoViewSet, basename='evento')
router.register('locais', LocalViewSet, basename='local')
router.register('participantes', ParticipanteViewSet, basename='participante')
router.register('ingressos', IngressoViewSet, basename='ingresso')

urlpatterns = [
    # Declarada ANTES do router para "resumo" não ser interpretado como <id>.
    path('eventos/resumo/', ResumoEventosView.as_view(), name='eventos-resumo'),
    path('', include(router.urls)),
]
