from django.urls import path

from apps.finance.views.consulta_views import (
    consulta_despesas_essenciais,
    consulta_fluxo_caixa,
    consulta_metodo_503020,
    consulta_ultimos_meses,
)


urlpatterns = [
    path(
        "consultas/fluxo-caixa/",
        consulta_fluxo_caixa,
        name="consulta-fluxo-caixa",
    ),
    path(
        "consultas/ultimos-meses/",
        consulta_ultimos_meses,
        name="consulta-ultimos-meses",
    ),
    path(
        "consultas/503020/",
        consulta_metodo_503020,
        name="consulta-metodo-503020",
    ),
    path(
        "consultas/essenciais/",
        consulta_despesas_essenciais,
        name="consulta-despesas-essenciais",
    ),
]
