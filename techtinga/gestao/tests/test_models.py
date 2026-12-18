from datetime import date, datetime

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from gestao.enumerations import LinguagemProgramacao, Status, TipoProjeto
from gestao.models import Projeto, Tarefa

from .utils import criar_projeto, criar_tarefa


class ProjetoValidadoresTests(TestCase):

    def test_projeto_valido_e_salvo(self):
        projeto = criar_projeto()
        self.assertTrue(Projeto.objects.filter(pk=projeto.pk).exists())

    def test_previsao_antes_do_inicio_e_recusada(self):
        with self.assertRaises(ValidationError) as erro:
            criar_projeto(previsao_termino=date(2026, 1, 1))
        self.assertIn('previsao_termino', erro.exception.message_dict)

    def test_previsao_no_mesmo_dia_do_inicio_e_aceita(self):
        projeto = criar_projeto(previsao_termino=date(2026, 1, 10))
        self.assertEqual(projeto.previsao_termino, projeto.inicio)

    def test_fim_antes_do_inicio_e_recusado(self):
        with self.assertRaises(ValidationError) as erro:
            criar_projeto(fim=date(2025, 12, 31))
        self.assertIn('fim', erro.exception.message_dict)

    def test_codigo_curto_e_recusado(self):
        with self.assertRaises(ValidationError) as erro:
            criar_projeto(codigo='P1')
        self.assertIn('codigo', erro.exception.message_dict)

    def test_codigo_repetido_e_recusado(self):
        criar_projeto(codigo='PRJ-REPETIDO')
        with self.assertRaises(ValidationError) as erro:
            criar_projeto(codigo='PRJ-REPETIDO')
        self.assertIn('codigo', erro.exception.message_dict)

    def test_nome_cliente_e_gerente_curtos_sao_recusados(self):
        with self.assertRaises(ValidationError) as erro:
            criar_projeto(nome='App', cliente='AB', gerente='Jo')
        self.assertEqual(set(erro.exception.message_dict), {'nome', 'cliente', 'gerente'})

    def test_tipo_projeto_invalido_e_recusado(self):
        with self.assertRaises(ValidationError) as erro:
            criar_projeto(tipo_projeto='GAME')
        self.assertIn('tipo_projeto', erro.exception.message_dict)

    def test_projeto_novo_comeca_ativo(self):
        self.assertTrue(criar_projeto().ativo)


class TarefaValidadoresTests(TestCase):

    def setUp(self):
        self.projeto = criar_projeto()

    def test_tarefa_valida_e_salva(self):
        tarefa = criar_tarefa(self.projeto)
        self.assertEqual(self.projeto.tarefas.get(), tarefa)

    def test_horas_estimadas_negativas_sao_recusadas(self):
        with self.assertRaises(ValidationError) as erro:
            criar_tarefa(self.projeto, estimativa_horas=-1)
        self.assertIn('estimativa_horas', erro.exception.message_dict)

    def test_horas_registradas_negativas_sao_recusadas(self):
        with self.assertRaises(ValidationError) as erro:
            criar_tarefa(self.projeto, horas_registradas=-5)
        self.assertIn('horas_registradas', erro.exception.message_dict)

    def test_zero_horas_e_aceito(self):
        tarefa = criar_tarefa(self.projeto, estimativa_horas=0, horas_registradas=0)
        self.assertEqual(tarefa.estimativa_horas, 0)

    def test_prioridade_de_1_a_5_e_aceita(self):
        for prioridade in range(1, 6):
            tarefa = criar_tarefa(self.projeto, titulo=f'Tarefa prioridade {prioridade}', prioridade=prioridade)
            self.assertEqual(tarefa.prioridade, prioridade)

    def test_prioridade_fora_do_limite_e_recusada(self):
        for prioridade in (0, 6, 9):
            with self.subTest(prioridade=prioridade):
                with self.assertRaises(ValidationError) as erro:
                    criar_tarefa(self.projeto, prioridade=prioridade)
                self.assertIn('prioridade', erro.exception.message_dict)

    def test_linguagem_invalida_e_recusada(self):
        with self.assertRaises(ValidationError) as erro:
            criar_tarefa(self.projeto, linguagem='RUBY')
        self.assertIn('linguagem', erro.exception.message_dict)

    def test_status_invalido_e_recusado(self):
        with self.assertRaises(ValidationError) as erro:
            criar_tarefa(self.projeto, status='FINISHED')
        self.assertIn('status', erro.exception.message_dict)

    def test_titulo_e_responsavel_curtos_sao_recusados(self):
        with self.assertRaises(ValidationError) as erro:
            criar_tarefa(self.projeto, titulo='Bug', responsavel='Al')
        self.assertEqual(set(erro.exception.message_dict), {'titulo', 'responsavel'})

    def test_conclusao_antes_da_criacao_e_recusada(self):
        with self.assertRaises(ValidationError) as erro:
            criar_tarefa(self.projeto, conclusao=timezone.make_aware(datetime(2026, 2, 28, 9, 0)))
        self.assertIn('conclusao', erro.exception.message_dict)

    def test_conclusao_depois_da_criacao_e_aceita(self):
        conclusao = timezone.make_aware(datetime(2026, 3, 5, 18, 0))
        tarefa = criar_tarefa(self.projeto, status=Status.DONE, conclusao=conclusao)
        self.assertEqual(tarefa.conclusao, conclusao)


class RegrasDeNegocioTests(TestCase):

    def test_criacao_antes_do_inicio_do_projeto_e_recusada(self):
        projeto = criar_projeto()
        with self.assertRaises(ValidationError) as erro:
            criar_tarefa(projeto, criacao=timezone.make_aware(datetime(2026, 1, 9, 23, 0)))
        self.assertIn('criacao', erro.exception.message_dict)

    def test_criacao_no_dia_do_inicio_do_projeto_e_aceita(self):
        projeto = criar_projeto()
        tarefa = criar_tarefa(projeto, criacao=timezone.make_aware(datetime(2026, 1, 10, 8, 0)))
        self.assertEqual(tarefa.projeto, projeto)

    def test_projeto_inativo_nao_aceita_tarefas(self):
        projeto = criar_projeto(ativo=False)
        with self.assertRaises(ValidationError):
            criar_tarefa(projeto)
        self.assertEqual(Tarefa.objects.count(), 0)

    def test_projeto_finalizado_nao_aceita_tarefas(self):
        projeto = criar_projeto(fim=date(2026, 6, 30))
        with self.assertRaises(ValidationError):
            criar_tarefa(projeto)
        self.assertEqual(Tarefa.objects.count(), 0)

    def test_tarefa_de_projeto_finalizado_nao_pode_ser_alterada(self):
        projeto = criar_projeto()
        tarefa = criar_tarefa(projeto)
        projeto.fim = date(2026, 6, 30)
        projeto.save()
        tarefa.titulo = 'Título alterado depois do fim'
        with self.assertRaises(ValidationError):
            tarefa.save()

    def test_excluir_projeto_exclui_as_tarefas(self):
        projeto = criar_projeto()
        criar_tarefa(projeto)
        projeto.delete()
        self.assertEqual(Tarefa.objects.count(), 0)


class EnumeracoesTests(TestCase):

    def test_tipo_projeto_aceita_desktop(self):
        projeto = criar_projeto(tipo_projeto=TipoProjeto.DESKTOP)
        self.assertEqual(projeto.tipo_projeto, 'DESKTOP')

    def test_linguagem_aceita_cplusplus(self):
        tarefa = criar_tarefa(criar_projeto(), linguagem=LinguagemProgramacao.CPLUSPLUS)
        self.assertEqual(tarefa.linguagem, 'CPLUSPLUS')


class ManagersTests(TestCase):

    def setUp(self):
        self.projeto = criar_projeto()
        criar_tarefa(self.projeto, titulo='Tarefa em Python')
        criar_tarefa(self.projeto, titulo='Tarefa em Java', linguagem=LinguagemProgramacao.JAVA,
                     responsavel='Bruno Lima')

    def test_listar_projetos_linguagem(self):
        projetos = Projeto.objects.listar_projetos_linguagem(
            date(2026, 1, 1), date(2026, 12, 31), LinguagemProgramacao.PYTHON)
        self.assertEqual(list(projetos), [self.projeto])

    def test_listar_projetos_linguagem_recusa_linguagem_invalida(self):
        with self.assertRaises(ValueError):
            Projeto.objects.listar_projetos_linguagem(date(2026, 1, 1), date(2026, 12, 31), 'COBOL')

    def test_listar_projetos_linguagem_recusa_periodo_invertido(self):
        with self.assertRaises(ValueError):
            Projeto.objects.listar_projetos_linguagem(
                date(2026, 12, 31), date(2026, 1, 1), LinguagemProgramacao.PYTHON)

    def test_listar_projetos_linguagem_recusa_texto_no_lugar_de_data(self):
        with self.assertRaises(ValueError):
            Projeto.objects.listar_projetos_linguagem('2026-01-01', date(2026, 12, 31), 'PYTHON')

    def test_listar_tarefas_projeto_ordena_por_responsavel(self):
        tarefas = Tarefa.objects.listar_tarefas_projeto(self.projeto)
        self.assertEqual([t.responsavel for t in tarefas], ['Ana Souza', 'Bruno Lima'])

    def test_listar_tarefas_projeto_recusa_projeto_invalido(self):
        with self.assertRaises(ValueError):
            Tarefa.objects.listar_tarefas_projeto(None)

    def test_listar_tarefas_colaborador(self):
        tarefas = Tarefa.objects.listar_tarefas_colaborador('Bruno Lima')
        self.assertEqual([t.titulo for t in tarefas], ['Tarefa em Java'])

    def test_listar_tarefas_colaborador_recusa_nome_vazio(self):
        with self.assertRaises(ValueError):
            Tarefa.objects.listar_tarefas_colaborador('  ')


