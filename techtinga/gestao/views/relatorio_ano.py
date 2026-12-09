from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from gestao.enumerations import Status
from gestao.models import Projeto

# Nome de cada grupo do resumo, igual ao techtinga.json do enunciado
GRUPOS_STATUS = {
    Status.PENDING: 'tarefas_pendentes',
    Status.DOING: 'tarefas_em_andamento',
    Status.DONE: 'tarefas_concluidas',
    Status.BLOCKED: 'tarefas_bloqueadas',
    Status.DELAYED: 'tarefas_atrasadas',
}


def formatar_data_hora(valor):
    """Mostra a data e hora no fuso local, sem o fuso no texto (ex.: 2025-09-20T00:00:00)."""
    if valor is None:
        return None
    return timezone.localtime(valor).strftime('%Y-%m-%dT%H:%M:%S')


def dados_tarefa(tarefa):
    return {
        'titulo': tarefa.titulo,
        'linguagem': tarefa.linguagem,
        'estimativa_horas': tarefa.estimativa_horas,
        'horas_registradas': tarefa.horas_registradas,
        'status': tarefa.status,
        'responsavel': tarefa.responsavel,
        'criacao': formatar_data_hora(tarefa.criacao),
        'conclusao': formatar_data_hora(tarefa.conclusao),
    }


def montar_resumo(tarefas):
    """Agrupa as tarefas por status com quantidade, horas e a lista de tarefas."""
    resumo = {
        nome: {'quantidade': 0, 'horas_estimadas': 0, 'horas_registradas': 0, 'tarefas': []}
        for nome in GRUPOS_STATUS.values()
    }
    for tarefa in tarefas:
        grupo = resumo.get(GRUPOS_STATUS.get(tarefa.status))
        if grupo is None:
            continue
        grupo['quantidade'] += 1
        grupo['horas_estimadas'] += tarefa.estimativa_horas
        grupo['horas_registradas'] += tarefa.horas_registradas
        grupo['tarefas'].append(dados_tarefa(tarefa))
    return resumo


class RelatorioAnoView(APIView):
    def get(self, request):
        ano = request.query_params.get('ano')

        if not ano:
            return Response(
                {"erro": "O parâmetro 'ano' é obrigatório. Exemplo: ?ano=2026"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            ano = int(ano)
        except ValueError:
            return Response(
                {"erro": "O parâmetro 'ano' deve ser um número inteiro."},
                status=status.HTTP_400_BAD_REQUEST
            )

        projetos = []
        for projeto in Projeto.objects.relatorio_por_ano(ano).order_by('inicio', 'nome'):
            tarefas_do_ano = projeto.tarefas.filter(
                Q(criacao__year=ano) | Q(conclusao__year=ano)
            ).order_by('criacao')

            projetos.append({
                'nome': projeto.nome,
                'inicio': projeto.inicio.isoformat(),
                'previsao_termino': projeto.previsao_termino.isoformat(),
                'orcamento': f'{projeto.orcamento:.2f}',
                'resumo': montar_resumo(tarefas_do_ano),
            })

        return Response({"ano": ano, "projetos": projetos}, status=status.HTTP_200_OK)
