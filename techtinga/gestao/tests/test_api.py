from datetime import datetime

from django.contrib.auth.models import Permission, User
from django.test import TestCase
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from gestao.enumerations import LinguagemProgramacao, Status
from gestao.models import Projeto

from .utils import criar_projeto, criar_tarefa


def data_hora(ano, mes, dia, hora=9):
    return timezone.make_aware(datetime(ano, mes, dia, hora, 0))


class ConsultasApiTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.projeto = criar_projeto()
        criar_tarefa(self.projeto)

    def test_projetos_por_linguagem(self):
        resposta = self.client.get('/api/projetos/por-linguagem/',
                                   {'inicio': '2026-01-01', 'fim': '2026-12-31', 'linguagem': 'PYTHON'})
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(len(resposta.json()), 1)
        self.assertEqual(resposta.json()[0]['codigo'], 'PRJ-TESTE-01')

    def test_projetos_por_linguagem_fora_do_periodo_volta_vazio(self):
        resposta = self.client.get('/api/projetos/por-linguagem/',
                                   {'inicio': '2026-06-01', 'fim': '2026-12-31', 'linguagem': 'PYTHON'})
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), [])

    def test_projetos_por_linguagem_sem_tarefas_na_linguagem_volta_vazio(self):
        resposta = self.client.get('/api/projetos/por-linguagem/',
                                   {'inicio': '2026-01-01', 'fim': '2026-12-31', 'linguagem': 'JAVA'})
        self.assertEqual(resposta.json(), [])

    def test_projetos_por_linguagem_nao_repete_projeto(self):
        criar_tarefa(self.projeto, titulo='Outra tarefa em Python')
        resposta = self.client.get('/api/projetos/por-linguagem/',
                                   {'inicio': '2026-01-01', 'fim': '2026-12-31', 'linguagem': 'PYTHON'})
        self.assertEqual(len(resposta.json()), 1)

    def test_projetos_por_linguagem_invalida_devolve_400(self):
        resposta = self.client.get('/api/projetos/por-linguagem/',
                                   {'inicio': '2026-01-01', 'fim': '2026-12-31', 'linguagem': 'COBOL'})
        self.assertEqual(resposta.status_code, 400)

    def test_projetos_por_linguagem_sem_parametros_devolve_400(self):
        self.assertEqual(self.client.get('/api/projetos/por-linguagem/').status_code, 400)

    def test_projetos_por_linguagem_com_data_errada_devolve_400(self):
        resposta = self.client.get('/api/projetos/por-linguagem/',
                                   {'inicio': '01/01/2026', 'fim': '2026-12-31', 'linguagem': 'PYTHON'})
        self.assertEqual(resposta.status_code, 400)

    def test_projetos_por_linguagem_com_periodo_invertido_devolve_400(self):
        resposta = self.client.get('/api/projetos/por-linguagem/',
                                   {'inicio': '2026-12-31', 'fim': '2026-01-01', 'linguagem': 'PYTHON'})
        self.assertEqual(resposta.status_code, 400)

    def test_tarefas_do_projeto(self):
        criar_tarefa(self.projeto, titulo='Tarefa da Bruna', responsavel='Bruna Melo')
        resposta = self.client.get(f'/api/projetos/{self.projeto.pk}/tarefas/')
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual([t['responsavel'] for t in resposta.json()], ['Ana Souza', 'Bruna Melo'])

    def test_tarefas_do_projeto_inexistente_devolve_404(self):
        resposta = self.client.get('/api/projetos/99999/tarefas/')
        self.assertEqual(resposta.status_code, 404)

    def test_tarefas_colaborador(self):
        outro = criar_projeto(codigo='PRJ-TESTE-02')
        criar_tarefa(outro, titulo='Tarefa do Carlos', responsavel='Carlos Reis')
        resposta = self.client.get('/api/tarefas/colaborador/', {'responsavel': 'Ana Souza'})
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(len(resposta.json()), 1)
        self.assertEqual(resposta.json()[0]['responsavel'], 'Ana Souza')

    def test_tarefas_colaborador_sem_parametro_devolve_400(self):
        self.assertEqual(self.client.get('/api/tarefas/colaborador/').status_code, 400)

    def test_tarefas_colaborador_com_nome_curto_devolve_400(self):
        resposta = self.client.get('/api/tarefas/colaborador/', {'responsavel': 'A'})
        self.assertEqual(resposta.status_code, 400)

    def test_consultas_aceitam_somente_get(self):
        rotas = [
            '/api/projetos/por-linguagem/',
            f'/api/projetos/{self.projeto.pk}/tarefas/',
            '/api/tarefas/colaborador/',
            '/api/relatorio/ano/',
        ]
        for rota in rotas:
            for metodo in (self.client.post, self.client.put, self.client.patch, self.client.delete):
                with self.subTest(rota=rota, metodo=metodo.__name__):
                    self.assertEqual(metodo(rota).status_code, 405)

    def test_consultas_nao_precisam_de_token(self):
        resposta = self.client.get('/api/tarefas/colaborador/', {'responsavel': 'Ana Souza'})
        self.assertEqual(resposta.status_code, 200)


class RelatorioAnoTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.projeto = criar_projeto(nome='Portal do Cliente', orcamento='1500.50')
        criar_tarefa(self.projeto, titulo='Tela de login', status=Status.DONE,
                     estimativa_horas=8, horas_registradas=10,
                     criacao=data_hora(2026, 2, 1), conclusao=data_hora(2026, 2, 3, 18))
        criar_tarefa(self.projeto, titulo='Cadastro de clientes', status=Status.DONE,
                     estimativa_horas=12, horas_registradas=11,
                     criacao=data_hora(2026, 3, 1), conclusao=data_hora(2026, 3, 9, 18))
        criar_tarefa(self.projeto, titulo='Relatório de vendas', status=Status.DELAYED,
                     estimativa_horas=20, horas_registradas=25, criacao=data_hora(2026, 4, 1))
        criar_tarefa(self.projeto, titulo='Integração com o banco', status=Status.PENDING,
                     estimativa_horas=6, horas_registradas=0, criacao=data_hora(2026, 5, 1))

    def relatorio(self, ano):
        resposta = self.client.get('/api/relatorio/ano/', {'ano': ano})
        self.assertEqual(resposta.status_code, 200)
        return resposta.json()

    def test_formato_igual_ao_techtinga_json(self):
        dados = self.relatorio(2026)
        self.assertEqual(dados['ano'], 2026)
        projeto = dados['projetos'][0]
        self.assertEqual(set(projeto), {'nome', 'inicio', 'previsao_termino', 'orcamento', 'resumo'})
        self.assertEqual(projeto['nome'], 'Portal do Cliente')
        self.assertEqual(projeto['inicio'], '2026-01-10')
        self.assertEqual(projeto['previsao_termino'], '2026-12-20')
        self.assertEqual(projeto['orcamento'], '1500.50')
        self.assertEqual(set(projeto['resumo']), {
            'tarefas_pendentes', 'tarefas_em_andamento', 'tarefas_concluidas',
            'tarefas_bloqueadas', 'tarefas_atrasadas',
        })

    def test_totais_por_status(self):
        resumo = self.relatorio(2026)['projetos'][0]['resumo']
        concluidas = resumo['tarefas_concluidas']
        self.assertEqual(concluidas['quantidade'], 2)
        self.assertEqual(concluidas['horas_estimadas'], 20)
        self.assertEqual(concluidas['horas_registradas'], 21)
        self.assertEqual([t['titulo'] for t in concluidas['tarefas']], ['Tela de login', 'Cadastro de clientes'])

        self.assertEqual(resumo['tarefas_atrasadas']['quantidade'], 1)
        self.assertEqual(resumo['tarefas_atrasadas']['horas_registradas'], 25)
        self.assertEqual(resumo['tarefas_pendentes']['quantidade'], 1)
        self.assertEqual(resumo['tarefas_bloqueadas']['quantidade'], 0)
        self.assertEqual(resumo['tarefas_bloqueadas']['tarefas'], [])

    def test_dados_de_cada_tarefa(self):
        tarefa = self.relatorio(2026)['projetos'][0]['resumo']['tarefas_concluidas']['tarefas'][0]
        self.assertEqual(tarefa, {
            'titulo': 'Tela de login',
            'linguagem': LinguagemProgramacao.PYTHON,
            'estimativa_horas': 8,
            'horas_registradas': 10,
            'status': 'DONE',
            'responsavel': 'Ana Souza',
            'criacao': '2026-02-01T09:00:00',
            'conclusao': '2026-02-03T18:00:00',
        })

    def test_tarefas_de_outro_ano_ficam_de_fora(self):
        antigo = criar_projeto(codigo='PRJ-2025-01', nome='Projeto antigo',
                               inicio=datetime(2025, 3, 1).date(), previsao_termino=datetime(2025, 12, 1).date())
        criar_tarefa(antigo, titulo='Tarefa de 2025', criacao=data_hora(2025, 4, 1))
        nomes_2026 = [p['nome'] for p in self.relatorio(2026)['projetos']]
        nomes_2025 = [p['nome'] for p in self.relatorio(2025)['projetos']]
        self.assertEqual(nomes_2026, ['Portal do Cliente'])
        self.assertEqual(nomes_2025, ['Projeto antigo'])

    def test_ano_sem_tarefas_volta_lista_vazia(self):
        self.assertEqual(self.relatorio(2030), {'ano': 2030, 'projetos': []})

    def test_sem_ano_devolve_400(self):
        self.assertEqual(self.client.get('/api/relatorio/ano/').status_code, 400)

    def test_ano_que_nao_e_numero_devolve_400(self):
        self.assertEqual(self.client.get('/api/relatorio/ano/', {'ano': 'dois mil'}).status_code, 400)


class CrudProjetoComTokenTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.usuario = User.objects.create_user('gerente', password='senha-forte-123')
        self.dados = {
            'codigo': 'PRJ-API-01',
            'nome': 'Projeto pela API',
            'tipo_projeto': 'DESKTOP',
            'cliente': 'Cliente API',
            'gerente': 'Gerente API',
            'inicio': '2026-02-01',
            'previsao_termino': '2026-10-01',
            'orcamento': '2500.00',
        }

    def autenticar(self, *permissoes):
        for codigo in permissoes:
            self.usuario.user_permissions.add(Permission.objects.get(codename=codigo))
        resposta = self.client.post('/api/token/',
                                    {'username': 'gerente', 'password': 'senha-forte-123'})
        self.assertEqual(resposta.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {resposta.json()['token']}")

    def test_sem_token_todas_as_operacoes_devolvem_401(self):
        projeto = criar_projeto()
        chamadas = [
            self.client.get('/api/projetos/'),
            self.client.get(f'/api/projetos/{projeto.pk}/'),
            self.client.post('/api/projetos/', self.dados),
            self.client.put(f'/api/projetos/{projeto.pk}/', self.dados),
            self.client.patch(f'/api/projetos/{projeto.pk}/', {'nome': 'Sem token nenhum'}),
            self.client.delete(f'/api/projetos/{projeto.pk}/'),
        ]
        self.assertEqual([c.status_code for c in chamadas], [401] * 6)
        self.assertTrue(Projeto.objects.filter(pk=projeto.pk).exists())

    def test_token_invalido_devolve_401(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token 0000000000000000000000000000000000000000')
        self.assertEqual(self.client.get('/api/projetos/').status_code, 401)

    def test_token_com_senha_errada_devolve_400(self):
        resposta = self.client.post('/api/token/', {'username': 'gerente', 'password': 'errada'})
        self.assertEqual(resposta.status_code, 400)
        self.assertNotIn('token', resposta.json())

    def test_token_e_unico_por_usuario(self):
        self.autenticar()
        self.autenticar()
        self.assertEqual(Token.objects.filter(user=self.usuario).count(), 1)

    def test_com_token_sem_permissao_pode_listar_mas_nao_alterar(self):
        projeto = criar_projeto()
        self.autenticar()
        self.assertEqual(self.client.get('/api/projetos/').status_code, 200)
        self.assertEqual(self.client.post('/api/projetos/', self.dados).status_code, 403)
        self.assertEqual(self.client.patch(f'/api/projetos/{projeto.pk}/', {'nome': 'Nome sem permissão'}).status_code, 403)
        self.assertEqual(self.client.delete(f'/api/projetos/{projeto.pk}/').status_code, 403)
        self.assertTrue(Projeto.objects.filter(pk=projeto.pk).exists())

    def test_crud_completo(self):
        self.autenticar('add_projeto', 'change_projeto', 'delete_projeto')

        criado = self.client.post('/api/projetos/', self.dados)
        self.assertEqual(criado.status_code, 201)
        pk = criado.json()['id']

        lista = self.client.get('/api/projetos/')
        self.assertEqual(lista.status_code, 200)
        self.assertEqual(len(lista.json()), 1)
        self.assertEqual(self.client.get(f'/api/projetos/{pk}/').json()['codigo'], 'PRJ-API-01')

        alterado = dict(self.dados, nome='Projeto alterado')
        self.assertEqual(self.client.put(f'/api/projetos/{pk}/', alterado).json()['nome'], 'Projeto alterado')

        self.assertEqual(self.client.delete(f'/api/projetos/{pk}/').status_code, 204)
        self.assertFalse(Projeto.objects.filter(pk=pk).exists())
        self.assertEqual(self.client.get(f'/api/projetos/{pk}/').status_code, 404)

    def test_previsao_antes_do_inicio_devolve_400(self):
        self.autenticar('add_projeto')
        dados = dict(self.dados, previsao_termino='2026-01-01')
        resposta = self.client.post('/api/projetos/', dados)
        self.assertEqual(resposta.status_code, 400)
        self.assertIn('previsao_termino', resposta.json())

    def test_codigo_repetido_devolve_400(self):
        self.autenticar('add_projeto')
        self.assertEqual(self.client.post('/api/projetos/', self.dados).status_code, 201)
        resposta = self.client.post('/api/projetos/', self.dados)
        self.assertEqual(resposta.status_code, 400)
        self.assertIn('codigo', resposta.json())

    def test_campos_obrigatorios_faltando_devolve_400(self):
        self.autenticar('add_projeto')
        resposta = self.client.post('/api/projetos/', {'nome': 'Só o nome do projeto'})
        self.assertEqual(resposta.status_code, 400)
        for campo in ('codigo', 'tipo_projeto', 'cliente', 'gerente', 'inicio', 'previsao_termino', 'orcamento'):
            self.assertIn(campo, resposta.json())

    def test_patch_altera_so_o_campo_enviado(self):
        self.autenticar('change_projeto')
        projeto = criar_projeto()
        resposta = self.client.patch(f'/api/projetos/{projeto.pk}/', {'nome': 'Nome novo do projeto'})
        self.assertEqual(resposta.status_code, 200)
        projeto.refresh_from_db()
        self.assertEqual(projeto.nome, 'Nome novo do projeto')
        self.assertEqual(projeto.cliente, 'Cliente Teste')

    def test_projeto_inexistente_devolve_404(self):
        self.autenticar('change_projeto', 'delete_projeto')
        self.assertEqual(self.client.get('/api/projetos/99999/').status_code, 404)
        self.assertEqual(self.client.delete('/api/projetos/99999/').status_code, 404)
