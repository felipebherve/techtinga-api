import csv
from datetime import datetime, date
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand
from django.utils import timezone
from gestao.models.projeto import Projeto
from gestao.models.tarefa import Tarefa


class Command(BaseCommand):
    help = 'Importa projetos e tarefas a partir do arquivo CSV'

    def add_arguments(self, parser):
        parser.add_argument(
            '--csv',
            type=str,
            default='techtinga.csv',
            help='Caminho para o arquivo CSV'
        )
        parser.add_argument(
            '--descartadas',
            type=str,
            default='linhas_descartadas.csv',
            help='Arquivo onde ficam as linhas descartadas e o motivo de cada uma'
        )

    def motivo_do_erro(self, erro):
        """Transforma o erro em um texto curto para o arquivo de descartadas."""
        if isinstance(erro, ValidationError):
            if hasattr(erro, 'message_dict'):
                partes = [
                    ' '.join(msgs) if campo == '__all__' else f"{campo}: {' '.join(msgs)}"
                    for campo, msgs in erro.message_dict.items()
                ]
                return ' | '.join(partes)
            return ' '.join(erro.messages)
        return f"{type(erro).__name__}: {erro}"

    def ler_data_hora(self, valor):
        """Converte o texto ISO do CSV em data e hora no fuso do projeto."""
        if not valor or not valor.strip():
            return None
        data_hora = datetime.fromisoformat(valor.strip())
        if timezone.is_naive(data_hora):
            data_hora = timezone.make_aware(data_hora)
        return data_hora

    def handle(self, *args, **options):
        caminho_csv = options['csv']
        sucesso = 0
        erros = 0
        descartadas = []

        with open(caminho_csv, mode='r', encoding='utf-8-sig') as arquivo:
            reader = csv.DictReader(arquivo)
            colunas = reader.fieldnames or []

            for idx, linha in enumerate(reader, start=2):
                try:
                    # Validar e obter os dados básicos do projeto
                    codigo_proj = linha.get('projeto_codigo', '').strip()
                    if not codigo_proj:
                        self.stdout.write(self.style.WARNING(f"Linha {idx}: Código do projeto ausente."))
                        descartadas.append({'linha': idx, 'motivo': 'Código do projeto ausente.', **linha})
                        erros += 1
                        continue

                    tipo_proj = linha.get('projeto_tipo_projeto', '').strip()

                    # Tratar datas do Projeto
                    inicio_proj = date.fromisoformat(linha['projeto_inicio'].strip()) if linha.get('projeto_inicio') else None
                    previsao_proj = date.fromisoformat(linha['projeto_previsao_termino'].strip()) if linha.get('projeto_previsao_termino') else None
                    fim_proj = date.fromisoformat(linha['projeto_fim'].strip()) if linha.get('projeto_fim') else None

                    # Tratar orçamento e ativo
                    orcamento = float(linha['projeto_orcamento']) if linha.get('projeto_orcamento') else 0.0
                    ativo = str(linha.get('projeto_ativo', 'True')).strip().lower() in ['true', '1', 't', 'sim']

                    # Inserção/Busca do Projeto (bypassa validações do ModelForm)
                    projeto, _ = Projeto.objects.get_or_create(
                        codigo=codigo_proj,
                        defaults={
                            'nome': linha.get('projeto_nome', '').strip(),
                            'tipo_projeto': tipo_proj,
                            'cliente': linha.get('projeto_cliente', '').strip(),
                            'gerente': linha.get('projeto_gerente', '').strip(),
                            'inicio': inicio_proj,
                            'previsao_termino': previsao_proj,
                            'fim': fim_proj,
                            'orcamento': orcamento,
                            'ativo': ativo,
                        }
                    )

                    # Tratar dados da Tarefa
                    titulo_tar = linha.get('tarefa_titulo', '').strip()
                    if not titulo_tar:
                        continue  # Se for apenas registro de projeto sem tarefa

                    criacao_tar = self.ler_data_hora(linha.get('tarefa_criacao'))
                    conclusao_tar = self.ler_data_hora(linha.get('tarefa_conclusao'))

                    # Tratar inteiros com segurança contra valores vazios ou decimais
                    est_horas = int(float(linha['tarefa_estimativa_horas'])) if linha.get('tarefa_estimativa_horas') else 0
                    reg_horas = int(float(linha['tarefa_horas_registradas'])) if linha.get('tarefa_horas_registradas') else 0
                    prioridade = int(float(linha['tarefa_prioridade'])) if linha.get('tarefa_prioridade') else None

                    # Criação da Tarefa
                    Tarefa.objects.create(
                        projeto=projeto,
                        titulo=titulo_tar,
                        descricao=linha.get('tarefa_descricao', '').strip() or None,
                        linguagem=linha.get('tarefa_linguagem', '').strip(),
                        estimativa_horas=est_horas,
                        horas_registradas=reg_horas,
                        prioridade=prioridade,
                        status=linha.get('tarefa_status', '').strip(),
                        responsavel=linha.get('tarefa_responsavel', '').strip(),
                        criacao=criacao_tar,
                        conclusao=conclusao_tar,
                    )
                    sucesso += 1

                except Exception as e:
                    erros += 1
                    motivo = self.motivo_do_erro(e)
                    descartadas.append({'linha': idx, 'motivo': motivo, **linha})
                    # Imprime o erro exato que impediu o cadastro na linha
                    self.stdout.write(self.style.ERROR(f"Linha {idx}: Falha na importação -> {motivo}"))

        caminho_descartadas = options['descartadas']
        with open(caminho_descartadas, mode='w', encoding='utf-8', newline='') as saida:
            writer = csv.DictWriter(saida, fieldnames=['linha', 'motivo', *colunas], extrasaction='ignore')
            writer.writeheader()
            writer.writerows(descartadas)

        self.stdout.write(self.style.SUCCESS(f"\nFinalizado! Tarefas salvas: {sucesso} | Erros: {erros}"))
        self.stdout.write(f"Linhas descartadas gravadas em: {caminho_descartadas}")