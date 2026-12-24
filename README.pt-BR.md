# TechTinga — API REST de Projetos e Tarefas (desafio final)

🇧🇷 Português · 🇺🇸 [English](README.md)

📦 **Versão 1.0** (dezembro de 2026), a entrega final do desafio.

🔗 **Portfólio:** este e os meus outros projetos em [felipebherve.github.io](https://felipebherve.github.io/#projects).

## Em que momento eu fiz isto

Este foi o **desafio final** do curso de backend do IFRS + Instituto Hardware (agosto de 2026). As anotações de aula me ensinaram as peças uma a uma (models, managers, serializers, URLs, views); o desafio pedia que eu juntasse todas em um projeto que eu ainda não tinha visto, a partir de um enunciado escrito sobre uma empresa de software fictícia, a **TechTinga**.

O enunciado descreve uma empresa que gerencia **projetos** de software e suas **tarefas**. Eu tinha que modelar os dados com as regras do texto, expor tudo como uma API REST, importar um arquivo CSV em lote e gerar um relatório anual.

## O que ele faz

- **Projetos** com código, nome, tipo (web, mobile, desktop, API, ciência de dados, IA…), cliente, gerente, datas de início / previsão de término / fim, orçamento e indicador de ativo.
- **Tarefas** ligadas a um projeto: título, descrição, linguagem de programação, horas estimadas, horas registradas, status, responsável, datas de criação e conclusão.
- **Validação** seguindo o enunciado (por exemplo: horas não podem ser negativas e a data de conclusão não pode ser anterior à de criação).
- **CRUD** de projetos e as consultas abaixo, tudo retornando JSON. O CRUD de projetos é protegido com autenticação por token e com as permissões padrão do Django.
- **Importação em lote** de CSV com um comando de gerenciamento do Django.

### Endpoints

Caminho base: `/api/`

| Método e rota | O que faz |
|---------------|-----------|
| `POST /token/` | Recebe `username` e `password` e devolve o token de acesso |
| `/projetos/`, `/projetos/<id>/` | Criar, listar, ler, atualizar e excluir projetos (exige token) |
| `/projetos/por-linguagem/?inicio=&fim=&linguagem=` | Projetos filtrados por período e linguagem de programação |
| `/projetos/<id>/tarefas/` | Tarefas de um projeto |
| `/tarefas/colaborador/?responsavel=` | Tarefas de um colaborador |
| `/relatorio/ano/?ano=2026` | Relatório de projetos e tarefas de um ano (o parâmetro `ano` é obrigatório) |

As consultas aceitam só `GET` e respondem `400` quando um parâmetro é inválido (por exemplo, uma linguagem que não existe ou um período com o fim antes do início).

**Documentação completa:** o arquivo [`docs/endpoints.md`](docs/endpoints.md) tem todos os endpoints com exemplos de requisição e resposta, os códigos de erro e os valores aceitos.

**Coleção de requisições:** o arquivo [`docs/TechTinga.postman_collection.json`](docs/TechTinga.postman_collection.json) tem todos os endpoints para o Postman ou o Insomnia. Importe o arquivo, ajuste as variáveis `usuario` e `senha`, rode primeiro o **Login** e o token fica salvo para as outras chamadas. Também tem o [`docs/api.http`](docs/api.http) para a extensão REST Client do VS Code.

### Login por token

O CRUD de projetos exige um token e as permissões padrão do Django (`add_projeto`, `change_projeto` e `delete_projeto`). Um superusuário já tem todas.

```bash
python manage.py createsuperuser

# 1. Pegar o token
curl -X POST http://127.0.0.1:8000/api/token/ -d "username=admin&password=SUA_SENHA"
# resposta: {"token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"}

# 2. Usar o token
curl http://127.0.0.1:8000/api/projetos/ -H "Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"
```

Sem token a API responde `401`. Com token, mas sem a permissão necessária, responde `403`. O `PATCH` altera só os campos enviados.

Para usar um usuário comum em vez do superusuário, crie o usuário no admin (`/admin/`, em Usuários) e dê as permissões de adicionar, alterar e excluir projeto (`add_projeto`, `change_projeto` e `delete_projeto`). Qualquer usuário logado pode listar e ver os projetos; criar, alterar e excluir exigem as permissões. O token é sempre o mesmo para o usuário, então chamar `/api/token/` de novo devolve o mesmo valor.

### Importar o CSV

```bash
python manage.py importar_csv                 # lê o techtinga.csv incluído
python manage.py importar_csv --csv outro.csv # ou outro arquivo
```

O comando lê o CSV, valida linha por linha, informa as linhas que não conseguiu importar e salva o resto, ligando cada tarefa ao seu projeto. Com o arquivo incluído ele termina com `Tarefas salvas: 658 | Erros: 435`. As linhas descartadas e o motivo de cada uma ficam no arquivo `linhas_descartadas.csv` (use `--descartadas outro_caminho.csv` para trocar).

Rode a importação uma vez só no mesmo banco. Para importar de novo do zero, apague o `banco_techtinga.sqlite3` e rode `python manage.py migrate` antes.

## Estrutura

```
techtinga-api/techtinga/
├── manage.py
├── techtinga/            # configurações do projeto e URLs principais
└── gestao/               # o app
    ├── models/           # Projeto, Tarefa (com um BaseModel compartilhado)
    ├── enumerations/     # opções de linguagem, status e tipo de projeto
    ├── managers/         # consultas reutilizáveis (ativos, atrasadas, por ano, por linguagem…)
    ├── serializers/
    ├── views/            # views da API e o relatório
    ├── tests/            # testes dos models, da importação e da API
    └── management/commands/importar_csv.py

docs/
├── endpoints.md                      # todos os endpoints com exemplos
├── TechTinga.postman_collection.json # coleção para o Postman ou o Insomnia
└── api.http                          # as mesmas chamadas para o REST Client do VS Code
```

A estrutura segue a ordem da última aula: **model → manager → serializer → URL → classes auxiliares → view**.

## Como rodar

Precisa do Python 3.10 ou mais novo e do Git.

```bash
git clone https://github.com/felipebherve/techtinga-api.git
cd techtinga-api/techtinga

python -m venv .venv
.venv\Scripts\activate            # Windows
source .venv/bin/activate         # Linux ou macOS

pip install -r requirements.txt

copy .env.example .env            # Windows
cp .env.example .env              # Linux ou macOS
```

Abra o `.env` e troque o valor de `DJANGO_SECRET_KEY` por uma chave nova. Para gerar uma:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Depois crie o banco, importe o CSV e suba o servidor:

```bash
python manage.py migrate
python manage.py importar_csv
python manage.py runserver
```

### Variáveis de ambiente

As configurações sensíveis ficam no arquivo `.env`, que não vai para o Git. O `.env.example` mostra o que precisa ter:

| Variável | Para que serve | Exemplo |
|----------|----------------|---------|
| `DJANGO_SECRET_KEY` | Chave secreta do Django (obrigatória, o projeto não sobe sem ela) | uma chave gerada com o comando acima |
| `DJANGO_DEBUG` | Liga o modo de depuração. Se não for informada, fica desligada | `True` |
| `DJANGO_ALLOWED_HOSTS` | Endereços que podem acessar o sistema, separados por vírgula | `127.0.0.1,localhost` |

### Testes automatizados

```bash
python manage.py test gestao
```

São 79 testes, separados em três arquivos dentro de `gestao/tests/`:

- `test_models.py`: validadores do Projeto e da Tarefa (datas, horas, prioridade de 1 a 5, linguagem, status, tamanhos mínimos), regras de negócio (projeto inativo ou finalizado não aceita tarefas, tarefa não pode ser criada antes do início do projeto) e os managers.
- `test_importacao.py`: o comando `importar_csv` com cada tipo de linha com erro (RUBY, FINISHED, prioridade 0/6/9, horas negativas, campos vazios, datas inválidas), o arquivo de linhas descartadas e o `techtinga.csv` do enunciado (658 salvas e 435 descartadas).
- `test_api.py`: endpoints de consulta, relatório anual no formato do `techtinga.json` e CRUD de projetos com e sem token.

Depois abra `http://127.0.0.1:8000/api/relatorio/ano/?ano=2026` para ver o relatório anual. Ele segue o formato do `techtinga.json` do enunciado: para cada projeto vêm `nome`, `inicio`, `previsao_termino`, `orcamento` e um `resumo` com os grupos `tarefas_pendentes`, `tarefas_em_andamento`, `tarefas_concluidas`, `tarefas_bloqueadas` e `tarefas_atrasadas`, cada um com `quantidade`, `horas_estimadas`, `horas_registradas` e a lista de `tarefas`.

No admin (`/admin/`) dá para filtrar e buscar projetos e tarefas (por status, linguagem, prioridade, tipo, ativo, cliente, responsável e datas).

O projeto usa SQLite e foi feito para estudo local. Mesmo com a chave e o `DEBUG` no `.env`, ele ainda não está pronto para produção.

## O que aprendi

Modelar duas entidades relacionadas com restrições, mover consultas para managers personalizados, serializers e validação no Django REST Framework, views baseadas em classe, leitura e validação de CSV, e transformar um enunciado de negócio escrito em código funcionando.

## Limitações conhecidas

Listo de propósito: é um projeto de aprendizado e sei o que ainda está em aberto.

- **Rodar a importação duas vezes duplica as tarefas.** No enunciado a tarefa não tem um campo único, então o comando não tem como saber se a linha já foi importada. Os projetos não duplicam (são encontrados pelo código).
- **Só os projetos têm CRUD na API.** As tarefas entram pela importação do CSV e podem ser editadas no admin, mas não existe endpoint de tarefa para criar, alterar ou excluir.
- **As listagens não têm paginação.** Com o arquivo de exemplo isso não pesa, mas um banco grande devolveria tudo numa resposta só.
- **A busca por colaborador precisa do nome exato** (`Ana Paula` funciona, `ana` não).
- **Só SQLite e `runserver`.** O projeto roda no computador; não foi publicado em servidor.
- **A importação descarta cerca de 40% do arquivo de exemplo, de propósito.** No `techtinga.csv` incluído (1.100 linhas), 658 tarefas são salvas e 435 são descartadas. A maioria pertence a projetos inativos ou finalizados (o enunciado proíbe tarefas nesses projetos); o resto traz valores fora das regras, como linguagem `RUBY`, status `FINISHED`, prioridade 0 ou 9, horas negativas e campos obrigatórios vazios. O motivo de cada linha descartada aparece no terminal e fica gravado no arquivo `linhas_descartadas.csv` (o caminho pode ser trocado com `--descartadas`).

## Próximos passos

- CRUD de tarefas, com o mesmo token e as mesmas permissões dos projetos.
- Paginação e filtros nos endpoints de listagem.
- Documentação interativa da API (OpenAPI / Swagger).
- Evitar tarefas duplicadas quando o CSV for importado de novo.
- Publicar em servidor com PostgreSQL.

> A `SECRET_KEY` e o `DEBUG` do Django são lidos do arquivo `.env` (veja [Variáveis de ambiente](#variáveis-de-ambiente)). Nunca envie o seu `.env` para o GitHub.
