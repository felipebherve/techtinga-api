from django.contrib import admin
from gestao.models.projeto import Projeto
from gestao.models.tarefa import Tarefa


class TarefaInline(admin.TabularInline):
    model = Tarefa
    extra = 0
    fields = ('titulo', 'responsavel', 'linguagem', 'status', 'prioridade', 'estimativa_horas', 'horas_registradas')
    show_change_link = True


@admin.register(Projeto)
class ProjetoAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nome', 'tipo_projeto', 'cliente', 'gerente', 'inicio', 'previsao_termino', 'orcamento', 'ativo')
    list_filter = ('ativo', 'tipo_projeto', 'inicio')
    search_fields = ('codigo', 'nome', 'cliente', 'gerente')
    date_hierarchy = 'inicio'
    ordering = ('-inicio',)
    inlines = [TarefaInline]


@admin.register(Tarefa)
class TarefaAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'projeto', 'responsavel', 'linguagem', 'status', 'prioridade', 'criacao', 'conclusao')
    list_filter = ('status', 'linguagem', 'prioridade', 'projeto')
    search_fields = ('titulo', 'descricao', 'responsavel', 'projeto__nome', 'projeto__codigo')
    date_hierarchy = 'criacao'
    ordering = ('-criacao',)
    list_select_related = ('projeto',)
    autocomplete_fields = ('projeto',)
