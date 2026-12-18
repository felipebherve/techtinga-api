"""Funções de apoio usadas pelos testes para criar projetos e tarefas."""
from datetime import date, datetime

from django.utils import timezone

from gestao.enumerations import LinguagemProgramacao, Status, TipoProjeto
from gestao.models import Projeto, Tarefa


def criar_projeto(codigo='PRJ-TESTE-01', **campos):
    dados = {
        'codigo': codigo,
        'nome': 'Projeto de teste',
        'tipo_projeto': TipoProjeto.API,
        'cliente': 'Cliente Teste',
        'gerente': 'Gerente Teste',
        'inicio': date(2026, 1, 10),
        'previsao_termino': date(2026, 12, 20),
        'orcamento': '1000.00',
    }
    dados.update(campos)
    return Projeto.objects.create(**dados)


def criar_tarefa(projeto, **campos):
    dados = {
        'projeto': projeto,
        'titulo': 'Tarefa de teste',
        'linguagem': LinguagemProgramacao.PYTHON,
        'estimativa_horas': 10,
        'horas_registradas': 5,
        'prioridade': 3,
        'status': Status.DOING,
        'responsavel': 'Ana Souza',
        'criacao': timezone.make_aware(datetime(2026, 3, 1, 9, 0)),
    }
    dados.update(campos)
    return Tarefa.objects.create(**dados)
