# TechTinga API · documentação dos endpoints

Todos os endpoints ficam em `http://127.0.0.1:8000/api/` e respondem em JSON. Os exemplos abaixo foram gerados com o banco criado pelo `python manage.py importar_csv` (o `techtinga.csv` do enunciado), então os `id` e valores podem mudar no seu computador.

Os mesmos exemplos estão prontos para usar em:

- [`TechTinga.postman_collection.json`](TechTinga.postman_collection.json): coleção para o Postman ou o Insomnia (Importar > arquivo).
- [`api.http`](api.http): arquivo para a extensão REST Client do VS Code.

## Resumo

| Método | Rota | Precisa de token | O que faz |
|--------|------|------------------|-----------|
| `POST` | `/api/token/` | não | Faz o login e devolve o token |
| `GET` | `/api/projetos/` | sim | Lista todos os projetos |
| `POST` | `/api/projetos/` | sim (`add_projeto`) | Cria um projeto |
| `GET` | `/api/projetos/<id>/` | sim | Mostra um projeto |
| `PUT` | `/api/projetos/<id>/` | sim (`change_projeto`) | Altera o projeto inteiro |
| `PATCH` | `/api/projetos/<id>/` | sim (`change_projeto`) | Altera só os campos enviados |
| `DELETE` | `/api/projetos/<id>/` | sim (`delete_projeto`) | Exclui o projeto |
| `GET` | `/api/projetos/por-linguagem/` | não | Projetos com tarefas numa linguagem e num período |
| `GET` | `/api/projetos/<id>/tarefas/` | não | Tarefas de um projeto |
| `GET` | `/api/tarefas/colaborador/` | não | Tarefas de um colaborador |
| `GET` | `/api/relatorio/ano/` | não | Relatório anual no formato do `techtinga.json` |

Os endpoints de consulta e o relatório aceitam só `GET`. Qualquer outro método responde `405`:

```json
{"detail": "Método \"POST\" não é permitido."}
```

## Códigos de resposta

| Código | Quando acontece |
|--------|-----------------|
| `200` | Deu certo |
| `201` | Projeto criado |
| `204` | Projeto excluído (sem corpo na resposta) |
| `400` | Parâmetro ou campo inválido. A resposta diz qual |
| `401` | Sem token ou com token inválido |
| `403` | Token válido, mas o usuário não tem a permissão |
| `404` | Projeto não encontrado |
| `405` | Método não permitido |

## Valores aceitos

| Campo | Valores |
|-------|---------|
| `tipo_projeto` | `WEB`, `MOBILE`, `DESKTOP`, `API`, `LIBRARY`, `DATA_SCIENCE`, `AI` |
| `linguagem` | `PYTHON`, `JS`, `JAVA`, `CSHARP`, `CPLUSPLUS`, `C`, `PHP`, `DART` |
| `status` | `PENDING`, `DOING`, `DONE`, `BLOCKED`, `DELAYED` |
| `prioridade` | de 1 a 5 |

As datas vão no formato `AAAA-MM-DD` (exemplo: `2026-12-31`).

---

## 1. Login (token)

### `POST /api/token/`

Recebe o usuário e a senha e devolve o token. O usuário precisa existir (por exemplo, criado com `python manage.py createsuperuser`).

Requisição:

```bash
curl -X POST http://127.0.0.1:8000/api/token/ -d "username=admin&password=SUA_SENHA"
```

Resposta `200`:

```json
{"token": "ee3bd03fb37d18da546af72c6d52e6f9c9ee4d05"}
```

Senha errada, resposta `400`:

```json
{"non_field_errors": ["Impossível fazer login com as credenciais fornecidas."]}
```

O token vai no cabeçalho de todas as chamadas do CRUD:

```
Authorization: Token ee3bd03fb37d18da546af72c6d52e6f9c9ee4d05
```

O token é sempre o mesmo para o usuário. Chamar o login de novo devolve o mesmo valor.

---

## 2. CRUD de projetos

Todas as rotas do CRUD exigem o token. As permissões seguem o padrão do Django (`DjangoModelPermissions`):

- Para listar e ver um projeto basta estar logado.
- Para criar é preciso `add_projeto`, para alterar `change_projeto` e para excluir `delete_projeto`.
- O superusuário já tem todas. Para outro usuário, dê as permissões no admin (`/admin/`, em Usuários, campo Permissões do usuário).

Sem token, resposta `401`:

```json
{"detail": "As credenciais de autenticação não foram fornecidas."}
```

Token errado, resposta `401`:

```json
{"detail": "Token inválido."}
```

Logado sem a permissão, resposta `403`:

```json
{"detail": "Você não tem permissão para executar essa ação."}
```

### Campos do projeto

| Campo | Tipo | Obrigatório | Regra |
|-------|------|-------------|-------|
| `codigo` | texto | sim | de 5 a 20 caracteres, não pode repetir |
| `nome` | texto | sim | de 5 a 100 caracteres |
| `tipo_projeto` | texto | sim | um dos tipos da tabela de valores aceitos |
| `cliente` | texto | sim | de 3 a 50 caracteres |
| `gerente` | texto | sim | de 3 a 50 caracteres |
| `inicio` | data | sim | |
| `previsao_termino` | data | sim | não pode ser antes do `inicio` |
| `fim` | data | não | não pode ser antes do `inicio` |
| `orcamento` | decimal | sim | até 10 dígitos, 2 casas decimais |
| `ativo` | verdadeiro/falso | não | `true` se não for enviado |

`id`, `criado_em` e `atualizado_em` são preenchidos pelo sistema.

### `GET /api/projetos/`

Lista todos os projetos.

```bash
curl http://127.0.0.1:8000/api/projetos/ -H "Authorization: Token SEU_TOKEN"
```

Resposta `200` (cortada):

```json
[
  {
    "id": 3,
    "criado_em": "2026-12-24T14:38:40.019316-03:00",
    "atualizado_em": "2026-12-24T14:38:40.019349-03:00",
    "codigo": "PRJ-2026-019",
    "nome": "Web services de atendimento",
    "tipo_projeto": "API",
    "cliente": "Prefeitura de Porto Alegre",
    "gerente": "Techtinga",
    "inicio": "2026-05-16",
    "previsao_termino": "2026-06-14",
    "fim": null,
    "orcamento": "8300.00",
    "ativo": true
  }
]
```

### `POST /api/projetos/`

Cria um projeto.

```bash
curl -X POST http://127.0.0.1:8000/api/projetos/ \
  -H "Authorization: Token SEU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "codigo": "PRJ-2026-100",
    "nome": "Aplicativo desktop de estoque",
    "tipo_projeto": "DESKTOP",
    "cliente": "Loja Exemplo",
    "gerente": "Felipe",
    "inicio": "2026-11-10",
    "previsao_termino": "2027-03-30",
    "orcamento": "15000.00"
  }'
```

Resposta `201`:

```json
{
  "id": 28,
  "criado_em": "2026-12-24T14:39:24.983070-03:00",
  "atualizado_em": "2026-12-24T14:39:24.983098-03:00",
  "codigo": "PRJ-2026-100",
  "nome": "Aplicativo desktop de estoque",
  "tipo_projeto": "DESKTOP",
  "cliente": "Loja Exemplo",
  "gerente": "Felipe",
  "inicio": "2026-11-10",
  "previsao_termino": "2027-03-30",
  "fim": null,
  "orcamento": "15000.00",
  "ativo": true
}
```

Previsão de término antes do início, resposta `400`:

```json
{"previsao_termino": ["A previsão de término não pode ser anterior à data de início."]}
```

Tipo que não existe e campos curtos demais, resposta `400`:

```json
{
  "tipo_projeto": ["\"GAME\" não é uma escolha válida."],
  "cliente": ["Certifique-se de que este campo tenha mais de 3 caracteres."],
  "gerente": ["Certifique-se de que este campo tenha mais de 3 caracteres."]
}
```

### `GET /api/projetos/<id>/`

Mostra um projeto.

```bash
curl http://127.0.0.1:8000/api/projetos/28/ -H "Authorization: Token SEU_TOKEN"
```

Resposta `200`: o mesmo formato do projeto criado acima.

Projeto que não existe, resposta `404`:

```json
{"error": "Projeto não encontrado."}
```

### `PUT /api/projetos/<id>/`

Altera o projeto inteiro. Todos os campos obrigatórios precisam ir no corpo.

```bash
curl -X PUT http://127.0.0.1:8000/api/projetos/28/ \
  -H "Authorization: Token SEU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "codigo": "PRJ-2026-100",
    "nome": "Aplicativo desktop de estoque v2",
    "tipo_projeto": "DESKTOP",
    "cliente": "Loja Exemplo",
    "gerente": "Felipe",
    "inicio": "2026-11-10",
    "previsao_termino": "2027-04-30",
    "orcamento": "18000.00"
  }'
```

Resposta `200`:

```json
{
  "id": 28,
  "criado_em": "2026-12-24T14:39:24.983070-03:00",
  "atualizado_em": "2026-12-24T14:39:25.080549-03:00",
  "codigo": "PRJ-2026-100",
  "nome": "Aplicativo desktop de estoque v2",
  "tipo_projeto": "DESKTOP",
  "cliente": "Loja Exemplo",
  "gerente": "Felipe",
  "inicio": "2026-11-10",
  "previsao_termino": "2027-04-30",
  "fim": null,
  "orcamento": "18000.00",
  "ativo": true
}
```

### `PATCH /api/projetos/<id>/`

Altera só os campos enviados.

```bash
curl -X PATCH http://127.0.0.1:8000/api/projetos/28/ \
  -H "Authorization: Token SEU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"orcamento": "20000.00"}'
```

Resposta `200`: o projeto inteiro, já com `"orcamento": "20000.00"`.

### `DELETE /api/projetos/<id>/`

Exclui o projeto e as tarefas dele.

```bash
curl -X DELETE http://127.0.0.1:8000/api/projetos/28/ -H "Authorization: Token SEU_TOKEN"
```

Resposta `204`, sem corpo. Se o projeto não existir, `404` com `{"error": "Projeto não encontrado."}`.

---

## 3. Consultas

As consultas não pedem token e aceitam só `GET`.

### `GET /api/projetos/por-linguagem/`

Projetos que têm tarefas criadas no período e feitas na linguagem informada.

| Parâmetro | Obrigatório | Exemplo |
|-----------|-------------|---------|
| `inicio` | sim | `2026-01-01` |
| `fim` | sim | `2026-12-31` |
| `linguagem` | sim | `PYTHON` |

```bash
curl "http://127.0.0.1:8000/api/projetos/por-linguagem/?inicio=2026-01-01&fim=2026-12-31&linguagem=PYTHON"
```

Resposta `200`: uma lista de projetos, no mesmo formato do CRUD.

```json
[
  {
    "id": 22,
    "criado_em": "2026-12-24T14:38:40.189495-03:00",
    "atualizado_em": "2026-12-24T14:38:40.189516-03:00",
    "codigo": "PRJ-2026-017",
    "nome": "Plataforma de cursos online",
    "tipo_projeto": "MOBILE",
    "cliente": "TechAcademy",
    "gerente": "Mariana Souza",
    "inicio": "2026-02-26",
    "previsao_termino": "2026-06-16",
    "fim": null,
    "orcamento": "29200.00",
    "ativo": true
  }
]
```

Erros, resposta `400`:

```json
{"error": "Informe os parâmetros 'inicio', 'fim' e 'linguagem'."}
```

```json
{"error": "Formato de data inválido. Use YYYY-MM-DD."}
```

```json
{"error": "A data 'fim' não pode ser anterior à data 'inicio'."}
```

```json
{"error": "Linguagem inválida. Use uma destas: PYTHON, JS, JAVA, CSHARP, CPLUSPLUS, C, PHP, DART."}
```

### `GET /api/projetos/<id>/tarefas/`

Tarefas de um projeto, ordenadas por responsável, status e data de criação.

```bash
curl http://127.0.0.1:8000/api/projetos/1/tarefas/
```

Resposta `200` (cortada):

```json
[
  {
    "id": 437,
    "criado_em": "2026-12-24T14:38:41.680577-03:00",
    "atualizado_em": "2026-12-24T14:38:41.680595-03:00",
    "titulo": "Refatorar serializers (821)",
    "descricao": null,
    "linguagem": "JAVA",
    "estimativa_horas": 19,
    "horas_registradas": 22,
    "prioridade": 1,
    "status": "DOING",
    "responsavel": "Ana Paula",
    "criacao": "2026-06-07T06:00:00-03:00",
    "conclusao": null,
    "projeto": 1
  }
]
```

Projeto que não existe, resposta `404`:

```json
{"error": "Projeto não encontrado."}
```

### `GET /api/tarefas/colaborador/`

Tarefas de um colaborador, agrupadas por status e ordenadas por data de criação. O nome precisa ser igual ao cadastrado (com espaço, use `%20` ou deixe o Postman codificar).

| Parâmetro | Obrigatório | Exemplo |
|-----------|-------------|---------|
| `responsavel` | sim, com pelo menos 3 letras | `Ana Paula` |

```bash
curl "http://127.0.0.1:8000/api/tarefas/colaborador/?responsavel=Ana%20Paula"
```

Resposta `200`: uma lista de tarefas, no mesmo formato da consulta anterior. Se ninguém tiver esse nome, a lista vem vazia (`[]`).

Erros, resposta `400`:

```json
{"error": "Informe o parâmetro 'responsavel'."}
```

```json
{"error": "Informe o nome do responsável com pelo menos 3 letras."}
```

---

## 4. Relatório anual

### `GET /api/relatorio/ano/`

Mostra os projetos que tiveram tarefas criadas ou concluídas no ano, no formato do `techtinga.json` do enunciado. Cada projeto tem um `resumo` com os grupos `tarefas_pendentes`, `tarefas_em_andamento`, `tarefas_concluidas`, `tarefas_bloqueadas` e `tarefas_atrasadas`. Cada grupo traz a quantidade, as horas estimadas, as horas registradas e a lista de tarefas.

| Parâmetro | Obrigatório | Exemplo |
|-----------|-------------|---------|
| `ano` | sim | `2026` |

```bash
curl "http://127.0.0.1:8000/api/relatorio/ano/?ano=2026"
```

Resposta `200` (cortada: só o primeiro dos 16 projetos de 2026 e uma tarefa por grupo):

```json
{
  "ano": 2026,
  "projetos": [
    {
      "nome": "Web services de atendimento",
      "inicio": "2026-02-09",
      "previsao_termino": "2026-04-02",
      "orcamento": "22700.00",
      "resumo": {
        "tarefas_pendentes": {
          "quantidade": 12,
          "horas_estimadas": 268,
          "horas_registradas": 318,
          "tarefas": [
            {
              "titulo": "Front-end dashboard (9618)",
              "linguagem": "PHP",
              "estimativa_horas": 21,
              "horas_registradas": 16,
              "status": "PENDING",
              "responsavel": "Ana Paula",
              "criacao": "2026-02-12T13:00:00",
              "conclusao": null
            }
          ]
        },
        "tarefas_em_andamento": {
          "quantidade": 15,
          "horas_estimadas": 311,
          "horas_registradas": 422,
          "tarefas": [
            {
              "titulo": "Implementar filtros e ordenação (8915)",
              "linguagem": "PHP",
              "estimativa_horas": 24,
              "horas_registradas": 21,
              "status": "DOING",
              "responsavel": "Ricardo Luis dos Santos",
              "criacao": "2026-02-17T16:00:00",
              "conclusao": null
            }
          ]
        },
        "tarefas_concluidas": {
          "quantidade": 7,
          "horas_estimadas": 170,
          "horas_registradas": 229,
          "tarefas": [
            {
              "titulo": "Testes automatizados (7293)",
              "linguagem": "PYTHON",
              "estimativa_horas": 18,
              "horas_registradas": 33,
              "status": "DONE",
              "responsavel": "Rafael Esteves",
              "criacao": "2026-02-18T01:00:00",
              "conclusao": "2026-02-20T02:00:00"
            }
          ]
        },
        "tarefas_bloqueadas": {"quantidade": 2, "horas_estimadas": 58, "horas_registradas": 70, "tarefas": ["..."]},
        "tarefas_atrasadas": {"quantidade": 8, "horas_estimadas": 199, "horas_registradas": 207, "tarefas": ["..."]}
      }
    }
  ]
}
```

Erros, resposta `400`:

```json
{"erro": "O parâmetro 'ano' é obrigatório. Exemplo: ?ano=2026"}
```

```json
{"erro": "O parâmetro 'ano' deve ser um número inteiro."}
```
