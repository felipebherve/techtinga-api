# TechTinga — Projects & Tasks REST API (final challenge)

🇺🇸 English · 🇧🇷 [Português](README.pt-BR.md)

📦 **Version 1.0** (December 2026), the final delivery of the challenge.

🔗 **Portfolio:** this project and my others at [felipebherve.github.io](https://felipebherve.github.io/#projects).

## Where I was when I made this

This was the **final challenge** of the IFRS + Instituto Hardware backend course (August 2026). The class notes taught me the pieces one at a time (models, managers, serializers, URLs, views); the challenge asked me to put all of them together in a project I had not seen before, from a written brief about a fictional software company, **TechTinga**.

The brief describes a company that manages software **projects** and their **tasks**. I had to model the data with the rules from the text, expose it as a REST API, import a CSV file in bulk and produce a yearly report.

## What it does

- **Projects** with code, name, type (web, mobile, desktop, API, data science, AI…), client, manager, start / expected end / end dates, budget and active flag.
- **Tasks** linked to a project: title, description, programming language, estimated hours, logged hours, status, owner, creation and completion dates.
- **Validation** following the brief (for example: hours can't be negative and the completion date can't be earlier than the creation date).
- **CRUD** for projects and the queries below, all returning JSON. The project CRUD is protected with token authentication and Django's default model permissions.
- **Bulk import** from CSV with a Django management command.

### Endpoints

Base path: `/api/`

| Method and route | What it does |
|------------------|--------------|
| `POST /token/` | Takes `username` and `password` and returns the access token |
| `/projetos/`, `/projetos/<id>/` | Create, list, read, update and delete projects (requires a token) |
| `/projetos/por-linguagem/?inicio=&fim=&linguagem=` | Projects filtered by period and programming language |
| `/projetos/<id>/tarefas/` | Tasks of one project |
| `/tarefas/colaborador/?responsavel=` | Tasks of one team member |
| `/relatorio/ano/?ano=2026` | Report of projects and tasks for a year (the `ano` parameter is required) |

The queries only accept `GET` and answer `400` when a parameter is invalid (for example, a language that doesn't exist or a period whose end is before its start).

**Full documentation:** [`docs/endpoints.md`](docs/endpoints.md) (in Portuguese) has every endpoint with request and response examples, the error codes and the accepted values.

**Request collection:** [`docs/TechTinga.postman_collection.json`](docs/TechTinga.postman_collection.json) has all the endpoints for Postman or Insomnia. Import the file, set the `usuario` and `senha` variables, run **Login** first and the token is saved for the other calls. There is also [`docs/api.http`](docs/api.http) for the VS Code REST Client extension.

### Token login

The project CRUD requires a token and Django's default permissions (`add_projeto`, `change_projeto` and `delete_projeto`). A superuser already has all of them.

```bash
python manage.py createsuperuser

# 1. Get the token
curl -X POST http://127.0.0.1:8000/api/token/ -d "username=admin&password=YOUR_PASSWORD"
# answer: {"token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"}

# 2. Use the token
curl http://127.0.0.1:8000/api/projetos/ -H "Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"
```

Without a token the API answers `401`. With a token but without the needed permission, it answers `403`. `PATCH` changes only the fields you send.

To use a regular user instead of the superuser, create it in the admin (`/admin/`, Users) and give it the project permissions to add, change and delete (`add_projeto`, `change_projeto` and `delete_projeto`). Any logged-in user can list and read projects; creating, changing and deleting need the permissions. The token is always the same for a user, so calling `/api/token/` again returns the same value.

### Import the CSV

```bash
python manage.py importar_csv                 # reads the included techtinga.csv
python manage.py importar_csv --csv other.csv # or another file
```

The command reads the CSV, validates it line by line, reports the lines it couldn't import and saves the rest, linking each task to its project. With the included file it ends with `Tarefas salvas: 658 | Erros: 435`. The discarded lines and the reason for each one are saved to `linhas_descartadas.csv` (use `--descartadas other_path.csv` to change it).

Run the import only once on the same database. To import again from scratch, delete `banco_techtinga.sqlite3` and run `python manage.py migrate` before it.

## Structure

```
techtinga-api/techtinga/
├── manage.py
├── techtinga/            # project settings and root URLs
└── gestao/               # the app
    ├── models/           # Projeto, Tarefa (with a shared BaseModel)
    ├── enumerations/     # language, status and project type choices
    ├── managers/         # reusable queries (active, late, by year, by language…)
    ├── serializers/
    ├── views/            # API views and the report
    ├── tests/            # tests for the models, the import and the API
    └── management/commands/importar_csv.py

docs/
├── endpoints.md                      # every endpoint with examples
├── TechTinga.postman_collection.json # collection for Postman or Insomnia
└── api.http                          # the same calls for VS Code REST Client
```

The structure follows the order from the last class: **model → manager → serializer → URL → helper classes → view**.

## Run it

You need Python 3.10 or newer and Git.

```bash
git clone https://github.com/felipebherve/techtinga-api.git
cd techtinga-api/techtinga

python -m venv .venv
.venv\Scripts\activate            # Windows
source .venv/bin/activate         # Linux or macOS

pip install -r requirements.txt

copy .env.example .env            # Windows
cp .env.example .env              # Linux or macOS
```

Open `.env` and replace the value of `DJANGO_SECRET_KEY` with a new key. To generate one:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Then create the database, import the CSV and start the server:

```bash
python manage.py migrate
python manage.py importar_csv
python manage.py runserver
```

### Environment variables

Sensitive settings live in the `.env` file, which is not committed. `.env.example` shows what it needs:

| Variable | What it is for | Example |
|----------|----------------|---------|
| `DJANGO_SECRET_KEY` | Django's secret key (required, the project won't start without it) | a key generated with the command above |
| `DJANGO_DEBUG` | Turns debug mode on. Off when not set | `True` |
| `DJANGO_ALLOWED_HOSTS` | Hosts allowed to access the app, comma-separated | `127.0.0.1,localhost` |

### Automated tests

```bash
python manage.py test gestao
```

There are 79 tests, split into three files inside `gestao/tests/`:

- `test_models.py`: Projeto and Tarefa validators (dates, hours, priority 1 to 5, language, status, minimum lengths), business rules (inactive or finished projects don't accept tasks, a task can't be created before its project starts) and the managers.
- `test_importacao.py`: the `importar_csv` command with each kind of bad line (RUBY, FINISHED, priority 0/6/9, negative hours, empty fields, invalid dates), the discarded lines file and the brief's `techtinga.csv` (658 saved and 435 discarded).
- `test_api.py`: query endpoints, the yearly report in the `techtinga.json` format and the project CRUD with and without a token.

Then open `http://127.0.0.1:8000/api/relatorio/ano/?ano=2026` to see the yearly report. It follows the brief's `techtinga.json` format: each project has `nome`, `inicio`, `previsao_termino`, `orcamento` and a `resumo` with the groups `tarefas_pendentes`, `tarefas_em_andamento`, `tarefas_concluidas`, `tarefas_bloqueadas` and `tarefas_atrasadas`, each with `quantidade`, `horas_estimadas`, `horas_registradas` and the list of `tarefas`.

The admin (`/admin/`) has filters and search for projects and tasks (status, language, priority, type, active, client, assignee and dates).

The project uses SQLite and is meant for local study. Even with the key and `DEBUG` in `.env`, it is not production-ready yet.

## What I learned

Modeling two related entities with constraints, moving queries into custom managers, serializers and validation in Django REST Framework, class-based API views, reading and validating a CSV, and turning a written business brief into working code.

## Known limitations

I'm listing them on purpose: this is a learning project and I know what is still open.

- **Running the import twice duplicates the tasks.** Tasks have no unique field in the brief, so the command can't tell whether a line was already imported. Projects are not duplicated (they are matched by code).
- **Only projects have a CRUD in the API.** Tasks come from the CSV import and can be edited in the admin, but there is no task endpoint for create, update or delete.
- **The list endpoints have no pagination.** With the sample file this is fine, but a large database would return everything in one answer.
- **The team member search needs the exact name** (`Ana Paula` works, `ana` does not).
- **SQLite and `runserver` only.** The project runs locally; it was not deployed.
- **The import discards about 40% of the sample file, on purpose.** In the included `techtinga.csv` (1,100 rows), 658 tasks are saved and 435 are discarded. Most belong to inactive or finished projects (the brief forbids tasks on those); the rest carry values outside the rules, such as language `RUBY`, status `FINISHED`, priority 0 or 9, negative hours and empty required fields. The reason for each discarded line is printed in the terminal and saved to `linhas_descartadas.csv` (change the path with `--descartadas`).

## Next steps

- A CRUD for tasks, with the same token and permissions as projects.
- Pagination and filters on the list endpoints.
- Interactive API documentation (OpenAPI / Swagger).
- Avoid duplicate tasks when the CSV is imported again.
- Deploy with PostgreSQL.

> Django's `SECRET_KEY` and `DEBUG` are read from the `.env` file (see [Environment variables](#environment-variables)). Never push your `.env` to GitHub.
