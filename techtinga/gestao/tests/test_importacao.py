import csv
import tempfile
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase

from gestao.models import Projeto, Tarefa

CABECALHO = ('projeto_codigo,projeto_nome,projeto_tipo_projeto,projeto_cliente,projeto_gerente,'
             'projeto_inicio,projeto_previsao_termino,projeto_fim,projeto_orcamento,projeto_ativo,'
             'tarefa_titulo,tarefa_descricao,tarefa_linguagem,tarefa_estimativa_horas,'
             'tarefa_horas_registradas,tarefa_prioridade,tarefa_status,tarefa_responsavel,'
             'tarefa_criacao,tarefa_conclusao\n')

# Projeto ativo e sem data de fim, que aceita tarefas
PROJETO = 'PRJ-CSV-02,Sistema web,WEB,Cliente CSV,Gerente CSV,2026-01-05,2026-09-30,,5000.00,True,'


def tarefa(titulo='Tarefa correta', linguagem='PYTHON', estimativa='8', registradas='4', prioridade='2',
           status='DOING', responsavel='Carla Dias', criacao='2026-02-01T10:00:00', conclusao=''):
    return (f'{titulo},,{linguagem},{estimativa},{registradas},{prioridade},{status},'
            f'{responsavel},{criacao},{conclusao}\n')


class ImportarCsvTests(TestCase):

    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)
        self.descartadas = self.pasta / 'descartadas.csv'

    def importar(self, *linhas, caminho=None):
        if caminho is None:
            caminho = self.pasta / 'entrada.csv'
            caminho.write_text(CABECALHO + ''.join(linhas), encoding='utf-8')
        saida = StringIO()
        call_command('importar_csv', csv=str(caminho), descartadas=str(self.descartadas), stdout=saida)
        return saida.getvalue()

    def linhas_descartadas(self):
        with open(self.descartadas, encoding='utf-8') as arquivo:
            return list(csv.DictReader(arquivo))

    def test_opcao_csv_e_desktop_e_cplusplus(self):
        saida = self.importar(
            'PRJ-CSV-01,Sistema desktop,DESKTOP,Cliente CSV,Gerente CSV,2026-01-05,2026-09-30,,'
            '5000.00,True,' + tarefa(titulo='Tela de cadastro', linguagem='CPLUSPLUS')
        )
        self.assertIn('Tarefas salvas: 1', saida)
        self.assertEqual(Projeto.objects.get().tipo_projeto, 'DESKTOP')
        self.assertEqual(Tarefa.objects.get().linguagem, 'CPLUSPLUS')

    def test_mesmo_projeto_em_varias_linhas_e_criado_uma_vez(self):
        self.importar(PROJETO + tarefa(titulo='Primeira tarefa'), PROJETO + tarefa(titulo='Segunda tarefa'))
        self.assertEqual(Projeto.objects.count(), 1)
        self.assertEqual(Projeto.objects.get().tarefas.count(), 2)

    def test_campos_da_tarefa_sao_gravados(self):
        self.importar(PROJETO + tarefa(estimativa='12', registradas='7', prioridade='5', status='DONE',
                                       conclusao='2026-02-10T17:30:00'))
        salva = Tarefa.objects.get()
        self.assertEqual((salva.estimativa_horas, salva.horas_registradas, salva.prioridade), (12, 7, 5))
        self.assertEqual(salva.status, 'DONE')
        self.assertEqual(salva.responsavel, 'Carla Dias')
        self.assertIsNotNone(salva.conclusao)

    def test_descarta_linhas_invalidas(self):
        saida = self.importar(
            PROJETO + tarefa(titulo='Tarefa em Ruby', linguagem='RUBY'),
            PROJETO + tarefa(titulo='Tarefa finalizada', status='FINISHED'),
            PROJETO + tarefa(titulo='Prioridade alta', prioridade='9'),
            PROJETO + tarefa(titulo='Horas negativas', estimativa='-3'),
            PROJETO + tarefa(),
        )
        self.assertIn('Tarefas salvas: 1 | Erros: 4', saida)
        self.assertEqual(Tarefa.objects.get().titulo, 'Tarefa correta')

    def test_cada_linha_armadilha_e_descartada(self):
        casos = {
            'linguagem RUBY': tarefa(linguagem='RUBY'),
            'status FINISHED': tarefa(status='FINISHED'),
            'prioridade 0': tarefa(prioridade='0'),
            'prioridade 6': tarefa(prioridade='6'),
            'prioridade 9': tarefa(prioridade='9'),
            'horas estimadas negativas': tarefa(estimativa='-3'),
            'horas registradas negativas': tarefa(registradas='-1'),
            'responsável vazio': tarefa(responsavel=''),
            'linguagem vazia': tarefa(linguagem=''),
            'status vazio': tarefa(status=''),
            'criação vazia': tarefa(criacao=''),
            'data inválida': tarefa(criacao='31/02/2026'),
            'criação antes do início do projeto': tarefa(criacao='2026-01-01T10:00:00'),
            'conclusão antes da criação': tarefa(conclusao='2026-01-20T10:00:00'),
        }
        for caso, linha in casos.items():
            with self.subTest(caso=caso):
                saida = self.importar(PROJETO + linha)
                self.assertIn('Tarefas salvas: 0 | Erros: 1', saida)
                self.assertEqual(Tarefa.objects.count(), 0)

    def test_projeto_inativo_ou_finalizado_nao_recebe_tarefas(self):
        saida = self.importar(
            'PRJ-INATIVO,Projeto parado,WEB,Cliente CSV,Gerente CSV,2026-01-05,2026-09-30,,'
            '5000.00,False,' + tarefa(),
            'PRJ-FIM-01,Projeto encerrado,API,Cliente CSV,Gerente CSV,2026-01-05,2026-09-30,2026-06-30,'
            '5000.00,True,' + tarefa(),
        )
        self.assertIn('Tarefas salvas: 0 | Erros: 2', saida)
        self.assertIn('inativo ou já finalizado', saida)
        self.assertEqual(Tarefa.objects.count(), 0)

    def test_linha_sem_codigo_do_projeto_e_descartada(self):
        saida = self.importar(',Sem código,WEB,Cliente CSV,Gerente CSV,2026-01-05,2026-09-30,,5000.00,True,'
                              + tarefa())
        self.assertIn('Código do projeto ausente', saida)
        self.assertEqual(Projeto.objects.count(), 0)

    def test_arquivo_de_descartadas_tem_linha_e_motivo(self):
        self.importar(
            PROJETO + tarefa(),
            PROJETO + tarefa(titulo='Tarefa em Ruby', linguagem='RUBY'),
            PROJETO + tarefa(titulo='Prioridade zerada', prioridade='0'),
        )
        descartadas = self.linhas_descartadas()
        self.assertEqual([d['linha'] for d in descartadas], ['3', '4'])
        self.assertEqual([d['tarefa_titulo'] for d in descartadas], ['Tarefa em Ruby', 'Prioridade zerada'])
        self.assertIn('linguagem', descartadas[0]['motivo'])
        self.assertIn('prioridade', descartadas[1]['motivo'])

    def test_arquivo_de_descartadas_fica_so_com_cabecalho_quando_nao_ha_erros(self):
        self.importar(PROJETO + tarefa())
        self.assertEqual(self.linhas_descartadas(), [])

    def test_csv_do_enunciado(self):
        caminho = Path(settings.BASE_DIR) / 'techtinga.csv'
        saida = self.importar(caminho=caminho)
        self.assertIn('Tarefas salvas: 658 | Erros: 435', saida)
        self.assertEqual(Tarefa.objects.count(), 658)
        self.assertEqual(len(self.linhas_descartadas()), 435)
        self.assertFalse(Tarefa.objects.filter(linguagem='RUBY').exists())
        self.assertFalse(Tarefa.objects.filter(prioridade__gt=5).exists())
