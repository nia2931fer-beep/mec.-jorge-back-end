# Todo List API — Dia 4: login completo

Esta pasta é o projeto do Dia 3 (cadastro) **mais** o login. Tudo segue a estrutura do curso
(rota fina → serviço → repositório; erros de domínio traduzidos só no `main.py`).

## O que o login faz

| Rota | Quem acessa | Resultado |
|---|---|---|
| `POST /usuarios` | público | cria conta de **cliente** (papel nunca vem do corpo da requisição) |
| `POST /auth/login` | público | confere e-mail/senha, grava o cookie `sessao` (httpOnly) e devolve o usuário |
| `GET /auth/me` | logado | devolve o usuário da sessão (401 se não houver login válido) |
| `POST /auth/logout` | qualquer | apaga o cookie |
| `GET /admin/status` | só admin | 401 sem login · 403 se for cliente · 200 se for admin |

Proteções incluídas:

- **Senha** só existe em hash (bcrypt); nunca volta em nenhuma resposta.
- **Mesma mensagem** para e-mail inexistente e senha errada, e **mesmo tempo de resposta** (uma conferência de hash sempre acontece).
- **Limite de tentativas** (429): 5 falhas por e-mail e 20 por origem a cada 15 minutos. Login certo zera a conta.
- **Token JWT** assinado (HS256) com validade (`TOKEN_HORAS`); o algoritmo é fixo na validação (token `alg: none` é recusado).
- O usuário é lido do banco **a cada requisição**: mudar o papel ou apagar a conta vale na hora.
- **Cookie** `httpOnly` + `Secure` (produção) + `SameSite`; **CORS** só para os sites listados, com credenciais.
- A API **não sobe** se faltar `SECRET_KEY`, banco ou origens (a mensagem diz o que fazer).
- Admin só nasce por script no servidor, nunca por rota pública.

## Passo a passo (na raiz do projeto, com o venv ativo)

```bash
pip install -r requirements.txt          # agora inclui PyJWT
copy .env.example .env                   # Linux/macOS: cp .env.example .env
```

1. Gere a chave e cole em `SECRET_KEY=` no `.env`:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
2. **Banco antigo:** o Dia 4 acrescenta a coluna `papel` em `usuarios`, e o `criar_tabelas()` não altera tabelas que já existem.
   - SQLite (desenvolvimento): **apague o arquivo `todo_list.db`** e suba de novo (os usuários de teste somem).
   - PostgreSQL (Render): rode uma vez  
     `ALTER TABLE usuarios ADD COLUMN papel VARCHAR(20) NOT NULL DEFAULT 'client';`
3. Crie o administrador:
   ```bash
   python -m scripts.criar_admin
   ```
   (para promover uma conta que já existe: `UPDATE usuarios SET papel = 'admin' WHERE email = 'fulano@exemplo.com';`)
4. Suba a API e teste em `http://localhost:8000/docs`:
   ```bash
   uvicorn app.main:app --reload
   ```
   - `POST /auth/login` com o admin → 200 (o `/docs` guarda o cookie)
   - `GET /auth/me` → 200 com `"papel": "admin"`
   - `GET /admin/status` → 200
   - `POST /auth/logout`, depois `GET /auth/me` → 401
5. Rode os testes: `python -m pytest`

## Front-end

Veja `frontend-ajustes/LEIAME-FRONT.md` (3 arquivos para substituir).
O site usa `role: 'client'`/`'admin'`; a API devolve `papel` com esses mesmos valores.

## Produção (Render)

- Comando de início, para a API enxergar o IP real de quem tenta o login (senão o limite por origem vale para o proxy inteiro):
  `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"`
- Variáveis: `DATABASE_URL`, `SECRET_KEY`, `ORIGENS_PERMITIDAS=https://seu-site`, `COOKIE_SEGURO=true`.
- Site e API em **domínios diferentes** (ex.: dois endereços `.onrender.com`): `COOKIE_SAMESITE=none`.
  Com `none`, qualquer rota nova que **altere dados** usando o cookie precisa de proteção contra CSRF
  (hoje só existem login e logout, que não alteram dados do usuário).

## Limitações conhecidas (para decidir depois)

- O limite de tentativas fica **na memória** do processo: vale para uma API com um processo só. Com vários processos/servidores, trocar por Redis.
- Bloqueio por e-mail: quem erra 5 vezes o e-mail de alguém trava o login dessa conta por 15 minutos (conta e admin incluídos). É o preço de proteger contra adivinhação de senha.
- Ainda não existem: recuperar senha, trocar senha, "sair de todos os aparelhos" e confirmação de e-mail.

## Como foi verificado

- `python -m pytest`: testes de token, limitador e configuração **rodaram e passaram** (21).
- A lógica do `AutenticacaoServico` foi executada com peças falsas (7 cenários: login, mesma mensagem, anti-timing, bloqueio, zerar contador, limite por origem, sessão inválida).
- `tests/test_api_autenticacao.py` (21 testes de ponta a ponta, incluindo CORS, 401/403/429 e cookie) **não pôde ser executado** onde o código foi escrito (faltavam FastAPI, SQLAlchemy e bcrypt). Rode `python -m pytest` na sua máquina; se algum falhar, me mande a saída.
