# ViceFlix — API REST (Django + Django REST Framework)

Backend da plataforma de filmes online **ViceFlix**: API REST consumida pelo frontend Vue.js e pelo app mobile Flutter, com cadastro, login JWT, catálogo de filmes e favoritos por usuário.

## Estrutura do Projeto

```
viceflix/             # configuração do projeto Django (settings, urls, wsgi)
filmes/               # app com as regras do ViceFlix
  models.py           # Filme e Favorito (usuários = User nativo do Django)
  serializers.py      # cadastro, login JWT, filme e favorito
  views.py            # endpoints de autenticação, catálogo e favoritos
  admin.py            # cadastro de filmes pelo Django Admin
  tests.py            # testes unitários da API
  management/commands/popular_filmes.py  # carrega o filmes.json no banco
filmes.json           # catálogo de filmes (fonte única dos dados)
```

---

## Tecnologias Utilizadas

- Python 3.13 / Django 5.2.7
- Django REST Framework
- `djangorestframework-simplejwt` (autenticação JWT)
- `django-cors-headers` (integração com frontend Vue.js / Vite)
- `python-dotenv` (variáveis de ambiente)
- `dj-database-url`, `psycopg[binary]`, `gunicorn`, `whitenoise` (deploy PostgreSQL / Railway)

---

## Instalação e Configuração Local

1. **Criar e ativar ambiente virtual** (opcional, recomendado):
   ```bash
   python -m venv venv
   # Windows PowerShell:
   .\venv\Scripts\Activate.ps1
   # Linux/macOS:
   source venv/bin/activate
   ```

2. **Instalar dependências**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configurar variáveis de ambiente**:
   Copie `.env.example` para `.env` e ajuste os valores:
   ```bash
   cp .env.example .env
   ```
   Principais variáveis:
   - `SECRET_KEY`: chave secreta do Django.
   - `DEBUG`: `True` para desenvolvimento local (SQLite) ou `False` em produção.
   - `ALLOWED_HOSTS`: hosts permitidos separados por vírgula.
   - `CORS_ALLOWED_ORIGINS`: origens permitidas do frontend Vue.js/Vite separadas por vírgula.
   - `DATABASE_URL`: string de conexão PostgreSQL em produção (opcional em desenvolvimento quando `DEBUG=True`).

4. **Executar as migrações do banco de dados**:
   ```bash
   python manage.py migrate
   ```

5. **Popular o catálogo inicial de filmes (Seed)**:
   ```bash
   python manage.py popular_filmes
   ```
   O catálogo vem do arquivo **`filmes.json`** (raiz do backend), que é a fonte única dos filmes. O comando lê o JSON e grava cada filme no banco (`nome` → `titulo`, `ano de lançamento` → `ano_lancamento`, `duração` → `duracao`, além de `genero`, `sinopse`, `imagem` e `nota`). Depois disso, o frontend Vue.js e o app mobile Flutter recebem os mesmos filmes por `GET /api/filmes/`.

   O comando é idempotente: rodar de novo não duplica filmes, só atualiza os existentes (mesmo título e ano). Para incluir ou alterar um filme, edite o `filmes.json` e rode o comando (em produção ele roda sozinho a cada deploy). Também aceita outro arquivo: `python manage.py popular_filmes --arquivo caminho/filmes.json`.

6. **Iniciar o servidor**:
   ```bash
   python manage.py runserver
   ```

---

## Execução dos Testes

```bash
python manage.py test -v 2
```

O pipeline de CI em `.github/workflows/backend-ci.yml` (na raiz do repositório) executa automaticamente `manage.py check`, verificação de migrações pendentes e `manage.py test -v 2` a cada `push` ou `pull_request` nas branches `main`, `master` e `dev`.

---

## Documentação Resumida dos Endpoints

| Método | Rota | Autenticação | Descrição |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/cadastro/` | Pública | Cadastra novo usuário (`nome`, `email`, `password` e `confirmacao_senha` opcional) |
| `POST` | `/api/login/` | Pública | Autentica via `email` ou `username` + `password` e retorna JWT (`access` e `refresh`) |
| `POST` | `/api/usuarios/cadastro/` | Pública | Rota do app mobile: cadastra usuário (`username`, `nome`, `email`, `password`, `confirmacao_senha`) |
| `POST` | `/api/token/` | Pública | Rota do app mobile: autentica com `username` (ou e-mail) + `password` e retorna `access`, `refresh` e `user` |
| `POST` | `/api/token/refresh/` | Pública | Gera novo `access` token a partir do `refresh` token |
| `GET` | `/api/filmes/` | Pública | Lista o catálogo de filmes; aceita filtros `?titulo=...`, `?genero=...` e `?search=...` |
| `GET` | `/api/filmes/{id}/` | Pública | Detalha um filme específico |
| `GET` | `/api/favoritos/` | Bearer JWT | Lista os favoritos do usuário autenticado com os dados completos do filme aninhados |
| `POST` | `/api/favoritos/` | Bearer JWT | Adiciona um filme aos favoritos (`{"filme": 1}` ou `{"filme_id": 1}`), bloqueando duplicidades (`400`) |
| `DELETE` | `/api/favoritos/{id}/` | Bearer JWT | Remove um favorito pertencente ao usuário autenticado |

### Exemplos de Payloads

**Cadastro (`POST /api/cadastro/`):**
```json
{
  "nome": "Ana Clara",
  "email": "ana@viceflix.com",
  "password": "SenhaForte123!",
  "confirmacao_senha": "SenhaForte123!"
}
```

**Login (`POST /api/login/`):**
```json
{
  "email": "ana@viceflix.com",
  "password": "SenhaForte123!"
}
```

**Favoritar filme (`POST /api/favoritos/` com header `Authorization: Bearer <access_token>`):**
```json
{
  "filme": 1
}
```

---

## Deploy na Railway

1. Crie um projeto na Railway com este repositório, defina **Root Directory = `/Backend`** nas configurações do serviço (o repositório também contém o frontend) e adicione um banco **PostgreSQL** (a Railway cria a variável `DATABASE_URL`; referencie-a no serviço do backend).
2. Configure as variáveis do serviço:
   - `SECRET_KEY` = uma chave longa e aleatória
   - `DEBUG` = `False`
   - `ALLOWED_HOSTS` = `.up.railway.app` (ou o domínio gerado)
   - `CORS_ALLOWED_ORIGINS` = URL pública do frontend (ex.: `https://meu-front.up.railway.app`). Domínios `https://*.up.railway.app` já são liberados por padrão via `CORS_ALLOWED_ORIGIN_REGEXES`.
3. Em **Settings → Networking**, gere um domínio público (`*.up.railway.app`). Use esse domínio + `/api/` no `VITE_API_URL` do frontend e no `ApiConfig.producao` do app Flutter. O domínio `*.railway.internal` não funciona no navegador nem no celular.
4. O `Procfile` executa a cada deploy: `migrate` → `collectstatic` → `popular_filmes` (carrega o `filmes.json` no PostgreSQL) → `gunicorn`.
