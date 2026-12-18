# Todo List API

API backend desenvolvida em Python com FastAPI para cadastro de usuários, autenticação por cookie/JWT, controle de acesso por função e recebimento de mensagens de contato.

Esta documentação descreve o estado atual do projeto: **versão 0.14.0**.

## Tecnologias

- Python 3.12
- FastAPI
- Uvicorn
- SQLAlchemy 2
- SQLite para desenvolvimento local
- PostgreSQL com `psycopg` para produção
- Pydantic
- bcrypt para hash de senhas
- PyJWT para tokens de sessão
- pytest e httpx para testes
- python-dotenv para carregar o arquivo `.env`

## Funcionalidades

- Cadastro público de usuários com papel `client`.
- Validação de nome, e-mail e senha em português.
- E-mail único, armazenado de forma normalizada.
- Senhas protegidas com bcrypt.
- Login por e-mail e senha.
- Cadastro com login automático e criação imediata de sessão.
- Sessão registrada em cookie HTTP-only com validade de 120 minutos.
- Perfil do usuário logado em `/auth/me`.
- Logout em `/auth/logout`.
- Usuários com os papéis `client` e `admin`.
- Acesso administrativo protegido em `/admin/status`.
- Criação de administradores somente por script no servidor.
- Proteção contra tentativas excessivas de login.
- Mensagens públicas de contato enviadas por formulário.
- Painel administrativo para listar, contar, marcar como lida e apagar mensagens.
- Proteção contra CAPTCHA/honey pot de formulários.
- Lembretes automáticos por e-mail para mensagens com serviço agendado.
- Cancelamento público de lembretes por token assinado e vencível.
- Envio por SMTP ou impressão segura no terminal para desenvolvimento.
- Catálogo público com detalhes de produtos ativos e fotos.
- Catálogo de serviços da oficina, administrado pelo painel.
- Novidades e lançamentos com publicação agendada e área privada do cliente.
- Controle administrativo de caixa, com lançamentos, cancelamento e visão mensal.
- Exportação mensal do caixa para uma planilha Excel com resumo e semanas.
- Página Sobre com carrossel público dos posts recentes do Instagram.
- Catálogo de produtos organizado em prateleiras por seção.
- Campo `section` no cadastro e na edição administrativa de produtos.
- Organização automática dos produtos existentes em seções conhecidas.
- Edição segura do próprio nome, e-mail e senha para clientes e administradores.
- Respostas de erro em português.
- Documentação interativa em `/docs`.

## Estrutura do projeto

```text
.
|-- app/
|   |-- api/
|   |   |-- dependencies.py       Dependencias usadas pelas rotas
|   |   `-- routers/              Endpoints HTTP organizados por assunto
|   |       |-- admin.py
|   |       |-- autenticacao.py
|   |       |-- caixa.py
|   |       |-- instagram.py
|   |       |-- mensagens.py
|   |       |-- novidades.py
|   |       |-- produtos.py
|   |       |-- servicos.py
|   |       `-- usuarios.py
|   |-- core/
|   |   |-- caixa.py              Regras e totais do caixa
|   |   |-- config.py             Leitura e validacao do .env
|   |   |-- exceptions.py         Erros do dominio
|   |   |-- instagram.py          Consulta e normalizacao dos posts do Instagram
|   |   |-- limitador.py          Limite de tentativas de login
|   |   |-- papeis.py             Papeis client e admin
|   |   |-- planilha_caixa.py     Geracao da planilha Excel
|   |   |-- security.py           Hash e verificacao de senhas
|   |   `-- tokens.py             Criacao e leitura de JWT
|   |-- db/
|   |   `-- database.py           Conexao e sessao do banco
|   |-- models/                   Entidades SQLAlchemy
|   |-- repositories/             Consultas e persistencia
|   |-- schemas/                  Contratos Pydantic de entrada e saida
|   |-- services/                 Regras de negocio
|   `-- main.py                   Criacao da API e registro das rotas
|-- frontend-ajustes/             Ajustes de exemplo para o front-end
|-- scripts/
|   |-- carregar_servicos.py      Carga inicial dos serviços da oficina
|   |-- criar_admin.py            Script seguro para criar administradores
|   `-- renovar_token_instagram.py Renovacao do token do Instagram
|-- tests/                        Testes automaticos
|-- .env                         Configuracao local; nao deve ir ao Git
|-- .env.example                 Modelo de configuracao
|-- requirements.txt              Dependencias fixadas
`-- pytest.ini                    Configuracao do pytest
```

## Arquitetura

O projeto segue uma separacao em camadas:

```text
Cliente HTTP
    -> router
    -> schema Pydantic
    -> service
    -> repository
    -> model SQLAlchemy
    -> banco de dados
```

- **Router:** recebe a requisicao HTTP e chama o serviço. Não implementa regras de negocio.
- **Schema:** valida e transforma dados enviados ou enviados pela API.
- **Service:** decide o que fazer e aplica as regras de negocio.
- **Repository:** lê e grava entidades no banco.
- **Model:** representa a tabela no ORM SQLAlchemy.
- **Core:** contém configuração, exceções, segurança, papéis e limitação.

Os erros de dominio não usam `HTTPException`. Eles são levantados pelas classes de `app/core/exceptions.py` e convertidos em status HTTP pelo `app/main.py`.

## Pré-requisitos

- Windows
- Python 3.12
- Ambiente virtual `venv` dentro do projeto
- Um servidor front-end opcional em `http://localhost:5173`

## Instalação no Windows

Na raiz do projeto, onde está o arquivo `requirements.txt`, execute:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Para ativar o ambiente virtual no PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Quando ativado, o terminal deve mostrar algo como:

```text
(venv) PS C:\...
```

## Configuração

Copie o modelo para o arquivo local:

```powershell
Copy-Item .env.example .env
```

O arquivo `.env` não deve ser enviado ao Git.

### Banco SQLite

Para desenvolvimento local:

```env
DATABASE_URL=sqlite:///./todo_list.db
```

O SQLAlchemy cria o arquivo do banco na primeira inicialização ou durante `criar_tabelas()`.

### Banco PostgreSQL

Para PostgreSQL no Render ou em outro serviço:

```env
DATABASE_URL=postgresql+psycopg://USUARIO:SENHA@HOST/BANCO?sslmode=require
```

Troque `USUARIO`, `SENHA`, `HOST` e `BANCO` pelos dados reais da conexão.

### Chave secreta

A chave é usada para assinar os tokens JWT:

```env
SECRET_KEY=sua-chave-com-mais-de-32-caracteres
```

Gere uma chave segura com:

```powershell
.\venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Cole o resultado em `SECRET_KEY=`. Mudar a chave invalida todas as sessões existentes.

### Tempo do login

A sessão expira automaticamente após **120 minutos**.

O prazo é fixo no código em `MINUTOS_SESSAO = 120`, tanto no JWT emitido quanto no cookie `sessao`. A variável `TOKEN_HORAS` permanece apenas por compatibilidade com configurações antigas.

```env
TOKEN_HORAS=2
```

Aceita valores entre 1 e 168 horas.

### CORS

Liste os endereços dos front-ends separados por vírgula, sem barra no final:

```env
ORIGENS_PERMITIDAS=http://localhost:5173
```

Com mais de um endereço:

```env
ORIGENS_PERMITIDAS=http://localhost:5173,https://meu-site.example.com
```

O valor `*` não é permitido no login por cookie.

### Cookie

Ambiente local em HTTP:

```env
COOKIE_SEGURO=false
COOKIE_SAMESITE=lax
```

Ambiente HTTPS em produção:

```env
COOKIE_SEGURO=true
COOKIE_SAMESITE=lax
```

Se front-end e API estiverem em domínios completamente diferentes:

```env
COOKIE_SEGURO=true
COOKIE_SAMESITE=none
```

`SameSite=None` exige HTTPS. Quando o cookie cruza domínios, operações que alterem dados devem avaliar proteção contra CSRF.

## Executando a API

Na raiz do projeto:

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Endpoints principais:

- API: http://localhost:8000
- Documentação Swagger: http://localhost:8000/docs
- Esquema OpenAPI: http://localhost:8000/openapi.json

## Banco de dados

Na subida da aplicação, `criar_tabelas()` cria as tabelas ainda inexistentes.

Atenção: essa função não altera tabelas já existentes. Em mudança de estrutura, como a coluna `papel`, o banco antigo precisa ser migrado ou recriado.

### Recriar banco SQLite

Para desenvolvimento e dados locais descartáveis:

```powershell
Remove-Item .\todo_list.db -ErrorAction SilentlyContinue
```

Depois reinicie a API. Isso apaga todos os usuários e mensagens locais.

### PostgreSQL

Se uma tabela `usuarios` já existir sem a coluna `papel`, execute uma vez no banco:

```sql
ALTER TABLE usuarios
ADD COLUMN papel VARCHAR(20) NOT NULL DEFAULT 'client';
```

## Cadastro de usuários

Endpoint:

```text
POST /usuarios
```

Exemplo de JSON:

```json
{
  "nome": "Ana Silva",
  "email": "ana@exemplo.com",
  "senha": "senha123"
}
```

Regras:

- Nome não pode ficar vazio.
- E-mail precisa ser válido e é único.
- Senha precisa respeitar o tamanho definido pelo schema.
- Não é possível informar `papel` no cadastro público.
- Usuários criados por `/usuarios` recebem `client`.

A senha não fica armazenada em texto puro. O bcrypt gera um hash que é gravado no banco.

## Autenticação

### Login

Endpoint:

```text
POST /auth/login
```

Exemplo:

```json
{
  "email": "ana@exemplo.com",
  "senha": "senha123"
}
```

Em caso correto:

- A API retorna o usuário.
- A API cria um JWT com HS256.
- O JWT é enviado no cookie `sessao`.
- O cookie usa `HttpOnly`, impedindo leitura por JavaScript.
- `Secure` e `SameSite` seguem o `.env`.

E-mail inexistente e senha incorreta recebem a mesma mensagem. Isso evita revelar quais e-mails têm conta.

### Usuário atual

Endpoint:

```text
GET /auth/me
```

Lê o usuário novamente no banco. Então, alterações de papel ou exclusão da conta passam a valer imediatamente.

Sem cookie válido: **401**.

### Logout

Endpoint:

```text
POST /auth/logout
```

Apaga o cookie `sessao`.

## Papéis e autorização

### Cliente

Pode:

- Cadastrar uma conta.
- Fazer login e logout.
- Consultar o próprio usuário em `/auth/me`.
- Enviar mensagens públicas.

### Administrador

Pode executar todas as permissões de cliente e acessar:

- `/admin/status`
- Listagem de mensagens.
- Contagem de mensagens não lidas.
- Marcação de mensagem como lida.
- Exclusão de mensagens.

Numa conta sem login: **401**.

Numa conta logada com papel `client`: **403**.

## Criar administrador

Administradores não são criados por uma rota pública. Use o script no terminal:

```powershell
.\venv\Scripts\python.exe -m scripts.criar_admin
```

O script pede:

1. Nome do administrador.
2. E-mail.
3. Senha.
4. Confirmação da senha.

A senha não aparece na tela e não fica gravada em arquivo.

Para promover uma conta já cadastrada diretamente no banco SQLite ou PostgreSQL:

```sql
UPDATE usuarios
SET papel = 'admin'
WHERE email = 'admin@exemplo.com';
```

Depois faça login novamente para criar uma nova sessão.

## Dia 5 — Mensagens de contato

### Envio público

Endpoint:

```text
POST /mensagens
```

Exemplo:

```json
{
  "nome": "Maria Souza",
  "telefone": "31999999999",
  "texto": "Gostaria de receber mais informações.",
  "website": ""
}
```

O campo `website` funciona como honey pot. Quando preenchido por um robô, a API responde como sucesso, mas não grava a mensagem.

O envio também aplica um limite de tentativas por endereço de origem.

### Listar mensagens

Somente administrador:

```text
GET /mensagens?lida=false&pagina=1&por_pagina=20
```

Retorna:

- Lista de mensagens.
- Total de mensagens.
- Página atual.
- Quantidade por página.

### Contar mensagens não lidas

Somente administrador:

```text
GET /mensagens/nao-lidas
```

### Marcar como lida

Somente administrador:

```text
PATCH /mensagens/{mensagem_id}/lida
```

### Apagar mensagem

Somente administrador:

```text
DELETE /mensagens/{mensagem_id}
```

A resposta é **204 No Content**.

## Limite de tentativas

O limitador protege o login contra força bruta:

- Até 5 falhas por e-mail em 15 minutos.
- Até 20 falhas por endereço de origem em 15 minutos.
- Um login correto limpa o contador da conta.

Ao exceder o limite:

- Status HTTP 429.
- Mensagem para aguardar alguns minutos.

O limitador atual usa memória do processo. Funciona com um único processo ou servidor. Para várias instâncias, a recomendação é usar Redis ou outro armazenamento compartilhado.

## Lembretes por e-mail

### O que é lembrete

Uma mensagem de contato pode informar qual serviço o cliente solicitou e em qual prazo precisa receber o próximo lembrete. O Dia 6 acrescenta uma regra pura que calcula quais pedidos venceram sem misturar essa regra com banco de dados ou envio de e-mail.

### Campos da mensagem

Os dados de lembrete incluem:

- Serviço solicitado.
- E-mail de contato.
- Data do último pedido ou lembrete enviado.
- Mês previsto para o próximo lembrete.
- Uma flag indicando se os lembretes estão ativos para aquele cliente.

O script `scripts/enviar_lembretes.py` percorre as mensagens elegíveis uma vez por dia.

### Executar o envio diário

```powershell
.\venv\Scripts\python.exe -m scripts.enviar_lembretes
```

A execução:

1. Obtém todas as mensagens elegíveis.
2. Aplica a regra de vencimento.
3. Monta o assunto e o texto do e-mail.
4. Envia pelo SMTP configurado ou imprime no terminal.
5. Registra que o lembrete foi enviado.
6. Conta falhas separadamente, permitindo tentativa futura.

Uma falha em um e-mail não impede o envio dos demais.

### Envio real por SMTP

Configure no `.env`:

```env
SMTP_HOST=smtp.seu-provedor.com
SMTP_PORTA=587
SMTP_USUARIO=seu_usuario
SMTP_SENHA=sua_senha
EMAIL_REMETENTE="Mecânico Jorge <contato@seudominio.com>"
URL_DO_SITE=http://localhost:5173
```

Sem `SMTP_HOST`, o sistema usa o enviador de console e não tenta acessar um servidor SMTP.

### Cancelar lembretes

Cada e-mail contém um link no formato:

```text
http://localhost:5173/cancelar-lembretes?token=TOKEN_ASSINADO
```

O front-end abre uma página de confirmação e envia o token pelo endpoint público:

```text
POST /lembretes/cancelar
```

Corpo:

```json
{
  "token": "TOKEN_ASSINADO"
}
```

O token:

- É assinado pela chave `SECRET_KEY`.
- Contém o e-mail de destino.
- Possui data de vencimento.
- Não pode ser alterado sem invalidar a assinatura.

Token falso, adulterado ou vencido gera `400 Bad Request`.

É seguro repetir o cancelamento: o e-mail já desativado continua recebendo uma resposta de sucesso sem outro efeito no banco.

A cancelação usa `POST`, não `GET`, porque mecanismos de segurança podem abrir links por conta própria. O clique no link abre o front-end, e somente o botão da página confirma o cancelamento.

## Dia 7 — Catálogo de produtos e fotos

O Dia 7 acrescenta o cadastro de produtos do mecânico e o envio de fotos por administradores.

### Dados de um produto

Os campos em inglês usados pela API são:

- `name`: nome do produto.
- `brand`: marca.
- `category`: categoria.
- `description`: descrição.
- `active`: indica se o produto aparece no catálogo público.
- `image`: caminho relativo da foto ou URL completa quando a foto já estiver hospedada externamente.

### Endpoints públicos

Pesquisa por produtos e serviços ativos (não exige login):

```text
GET /search?q=oleo
```

O termo precisa ter de 2 a 100 caracteres. A resposta contém `products` e
`services`; itens ocultos pelo administrador não são incluídos.

```text
GET /products
```

Retorna um array puro contendo somente os produtos com `active=true`. Essa resposta é usada diretamente pelo front-end.

### Endpoints administrativos

Somente administradores podem executar:

```text
GET /products/all
POST /products
PUT /products/{produto_id}
DELETE /products/{produto_id}
POST /products/{produto_id}/image
```

Sem login, a API responde `401`. Com login de cliente, responde `403`.

O cadastro cria o produto sem foto. A foto é enviada em outra requisição como `multipart/form-data`, no campo `file`.

Exemplo de cadastro:

```json
{
  "name": "Óleo 5W-30",
  "brand": "Exemplo",
  "category": "Lubrificantes",
  "description": "Óleo sintético para motores a gasolina.",
  "active": true
}
```

### Validação das fotos

As fotos são limitadas a `2 MB` e aceitam somente JPG, PNG ou WebP.

A API não confia apenas no `Content-Type` enviado pelo navegador:

1. Confere o tipo informado.
2. Confere o tamanho.
3. Examina os primeiros bytes do arquivo para confirmar que realmente é uma imagem.

Quando uma foto antiga é substituída, o arquivo antigo é apagado. Ao esconder um produto com `DELETE`, o registro permanece no banco para poder ser reativado depois.

### Pasta e URL das fotos

Por padrão, as fotos são guardadas em:

```text
uploads/products/
```

No banco são armazenados apenas caminhos relativos, como:

```text
/uploads/products/abc123.jpg
```

A variável `API_BASE_URL` transforma esse caminho em uma URL completa nas respostas da API.

```env
API_BASE_URL=http://localhost:8000
UPLOADS_DIR=uploads
```

Em produção, aponte `UPLOADS_DIR` para um disco persistente no serviço de hospedagem. A pasta padrão pode ser apagada junto com um novo deploy.

### Carregar produtos de exemplo

```powershell
.\venv\Scripts\python.exe -m scripts.carregar_produtos
```

O script cria produtos de exemplo somente quando ainda não existem. Não sobrescreve produtos já cadastrados.

Os seis produtos carregados e suas imagens incluídas em `uploads/products/` são:

| Produto | Arquivo da imagem |
|---|---|
| Filtro de óleo | `filtro-oleo.jpg` |
| Filtro de ar | `filtro-ar.jpg` |
| Pastilha de freio | `pastilha-freio.jpg` |
| Óleo | `oleo.jpg` |
| Amortecedor | `amortecedor.jpg` |
| Bateria | `bateria.jpg` |

### Ajustes do front-end

A pasta `frontend-ajustes/src/areas/private/admin/products/` contém componentes de exemplo para:

- listar produtos ativos e escondidos;
- cadastrar e editar produtos;
- enviar fotos;
- esconder produtos;
- reativar produtos.

## Dia 8 — Detalhe público de produto

O Dia 8 adiciona uma página pública para consultar um produto específico e o endpoint
que fornece os dados necessários para essa tela.

### Endpoint público

```text
GET /products/{produto_id}
```

Retorna os campos públicos do produto (`id`, `name`, `brand`, `category`, `description`
e `image`). A foto é entregue como URL completa. Produtos inexistentes ou ocultos
retornam a mesma resposta **404**, sem revelar ao visitante se o registro existe.
Quando um administrador reativa o produto, o detalhe volta a ficar disponível.

### Front-end

Os exemplos do Dia 8 ficam em `frontend-ajustes/src/areas/public/products/`:

- `ProductCard/`: cartão com links para a página de detalhe.
- `ProductDetailPage/`: tela com estados de carregamento, erro, foto e descrição.
- `useProduct.js`: consulta `GET /products/{id}` e trata IDs inválidos, cancelamento
  da requisição e nova tentativa.
- `frontend-ajustes/src/App.jsx`: rota pública `/produtos/:id`.

Esses arquivos são trechos de integração para o aplicativo React completo. Eles
dependem de componentes compartilhados e módulos de dados do front-end principal que
não fazem parte deste repositório; copie-os para os caminhos correspondentes nesse
aplicativo e mantenha seus componentes compartilhados existentes.

## Dia 9 — Serviços da oficina

O catálogo de serviços guarda no banco o conteúdo exibido na página pública e permite
que administradores atualizem descrições e detalhes sem alterar o código.

### Endpoints

```text
GET    /services             Lista os serviços ativos (público).
GET    /services/{id}        Detalha um serviço ativo (público).
GET    /services/all         Lista todos, inclusive ocultos (admin).
POST   /services             Cadastra (admin).
PUT    /services/{id}        Edita os campos enviados ou reativa (admin).
DELETE /services/{id}        Oculta sem apagar do banco (admin).
```

O cadastro exige título; descrição, detalhes e ícone têm valores padrão. O ícone é
escolhido de uma lista permitida compartilhada com o front-end. Serviços ocultos e
inexistentes têm a mesma resposta pública `404`.

Para inserir os seis serviços iniciais sem duplicá-los, execute:

```powershell
.\venv\Scripts\python.exe -m scripts.carregar_servicos
```

A rota pública `/services` também pode ser usada sem login. As operações de
administração exigem o papel `admin`.

## Dia 10 — Novidades e lançamentos

Administradores podem publicar notícias, promoções, avisos e lançamentos. A leitura é
restrita a usuários autenticados; a escrita e o gerenciamento ficam disponíveis
somente para administradores.

### Endpoints para usuários autenticados

```text
GET /news?kind=lancamento&pagina=1
GET /news/{id}
```

A listagem retorna até 20 itens por página, dos mais recentes para os mais antigos.
O filtro `kind` é opcional; os tipos aceitos são `lancamento`, `novidade`, `promocao`
e `aviso`. Novidades ocultas ou agendadas não aparecem para o cliente e retornam
`404` no detalhe. Sem login, a API responde `401`.

### Endpoints administrativos

```text
GET    /news/all
POST   /news
PUT    /news/{id}
DELETE /news/{id}
POST   /news/{id}/image
```

O painel pode ver também itens ocultos e agendados. `publishedAt` define a data e hora
de publicação; uma data futura mantém a novidade fora da área do cliente até chegar
o horário. A exclusão lógica oculta o item, que pode ser reativado com
`PUT /news/{id}` e `{"active": true}`.

As fotos usam `multipart/form-data` no campo `file`, com as mesmas validações de
JPG, PNG ou WebP de até 2 MB. São armazenadas em `uploads/news/`; o caminho guardado
no banco é relativo e a API devolve a URL completa.

### Telas do front-end

Os exemplos em `frontend-ajustes/` incluem catálogo e detalhes dos serviços, painéis
administrativos para serviços e novidades, e a área privada `/conta/novidades`.
`/admin/servicos` e `/admin/novidades` são protegidas para administradores. Consulte
`frontend-ajustes/LEIAME-FRONT.md` para integrar os arquivos ao aplicativo React
completo; esta pasta contém os ajustes, não todos os componentes compartilhados do site.

## Dia 11 — Minha conta

Clientes e administradores podem atualizar os próprios dados de acesso. A API identifica
a conta pela sessão autenticada; não existe parâmetro de ID para escolher outra pessoa.
O papel (`client` ou `admin`) não pode ser alterado por estes endpoints.

### Atualizar nome e e-mail

```text
PUT /usuarios/me
```

Envie somente os campos que deseja alterar:

```json
{
  "nome": "Ana Silva"
}
```

Alterar somente o nome não exige a senha. Para trocar o e-mail, envie também a senha
atual para confirmar a operação:

```json
{
  "email": "ana.nova@exemplo.com",
  "senhaAtual": "senha-atual"
}
```

O e-mail é normalizado para minúsculas. Se já pertence a outra conta, a API responde
`409`. Senha atual ausente ou incorreta ao trocar o e-mail responde `422`.

### Trocar senha

```text
PUT /usuarios/me/senha
```

Corpo da requisição:

```json
{
  "senhaAtual": "senha-atual",
  "senhaNova": "senha-nova"
}
```

A nova senha precisa ter pelo menos 6 caracteres e respeitar o limite de 72 bytes do
bcrypt; também precisa ser diferente da senha atual. Em caso de sucesso, a resposta é
`204 No Content`. Erros repetidos ao confirmar a senha atual são limitados: após cinco
falhas na janela de 15 minutos, a API responde `429`.

As senhas continuam armazenadas somente como hash. A API não devolve senha nem hash
nas respostas.

### Telas do front-end

A tela compartilhada “Meus dados” permite editar perfil e senha:

- `/conta/dados`: cliente ou administrador autenticado.
- `/admin/conta`: somente administrador.

A tela atualiza o nome exibido no contexto de autenticação após salvar. Os arquivos de
integração estão em `frontend-ajustes/src/areas/private/account/`; consulte
`frontend-ajustes/LEIAME-FRONT.md` para aplicá-los ao front-end completo.

## Dia 12 — Caixa da loja

O módulo de caixa é exclusivo para administradores. Todas as operações exigem o cookie
de sessão válido e o papel `admin`.

### Endpoints

```text
GET  /caixa/situacao
POST /caixa/movimentos
POST /caixa/movimentos/{id}/cancelar
GET  /caixa/mes?mes=AAAA-MM
GET  /caixa/excel?mes=AAAA-MM
```

Os tipos disponíveis dependem da situação atual:

- antes da primeira abertura: somente `abertura`;
- caixa aberto: `entrada`, `saida` e `fechamento`;
- caixa fechado: somente uma nova `abertura`.

Os valores são enviados e devolvidos em reais, mas gravados no banco em centavos para
evitar problemas de arredondamento. Ao cancelar um movimento, o registro continua no
banco com motivo, data e responsável; cancelamentos não entram nos totais nem alteram
o histórico original.

O mês é dividido em semanas de segunda a domingo. O fechamento informa o esperado,
o valor contado e a diferença. O arquivo Excel contém um resumo mensal e uma aba para
cada semana.

## Dia 13 — Página Sobre e Instagram

A página pública `/sobre` ganhou blocos para a oficina, o perfil do Instagram e a loja.
O carrossel consulta a API `GET /instagram/posts`; o token do Instagram fica somente
no backend e nunca é enviado ao navegador.

Sem `INSTAGRAM_TOKEN`, a API retorna `configurado: false` e uma lista vazia: a página
continua funcionando e mostra o botão para abrir o perfil. Quando há token, a API
busca até 12 posts por padrão e mantém a resposta em cache por 10 minutos. Se o
Instagram estiver indisponível, usa os posts guardados ou devolve uma lista vazia.

### Configuração do token

Configure no `.env` local ou nas variáveis do serviço no Render:

```env
INSTAGRAM_TOKEN=
INSTAGRAM_USUARIO=mecanico_jorge_pa
INSTAGRAM_QUANTIDADE=12
INSTAGRAM_CACHE_MINUTOS=10
```

O token é opcional para a página. Use um token da API do Instagram para uma conta
profissional; nunca o coloque no código, no front-end ou no Git. O token costuma
expirar em cerca de 60 dias. Para renovar um token ainda válido, execute na raiz do
backend:

```powershell
.\venv\Scripts\python.exe -m scripts.renovar_token_instagram
```

O comando imprime o novo token para você atualizar `.env` e `INSTAGRAM_TOKEN` no
Render. Não compartilhe nem registre a saída do comando.

No front-end, as fotos da oficina e da loja são configuradas em
`src/areas/public/about/about.data.js`; coloque `oficina.jpg` e `loja.jpg` em
`public/images/`. Se as fotos não existirem, os blocos de texto continuam funcionando.
Consulte `frontend-ajustes/LEIAME-FRONT.md` para integrar os arquivos do Dia 13.

## Dia 14 — Produtos em prateleiras

O catálogo público passou a agrupar os produtos em prateleiras chamadas seções.
Categoria continua sendo o filtro amplo usado pela barra de produtos; seção define
a prateleira específica em que o item aparece.

O campo `section` foi acrescentado à entidade, aos schemas, ao painel administrativo
e às respostas públicas da API. Produtos antigos recebem automaticamente a seção
`Outros` pelo mecanismo de migração de coluna no banco.

Seções iniciais sugeridas:

- `Óleos de motor`
- `Fluidos`
- `Filtros`
- `Freios`
- `Suspensão`
- `Elétrica`
- `Outros`

O script abaixo organiza somente produtos que ainda estão em `Outros` e não altera
seções escolhidas manualmente no painel:

```powershell
.\venv\Scripts\python.exe -m scripts.organizar_secoes
.\venv\Scripts\python.exe -m scripts.organizar_secoes --gravar
```

A primeira execução mostra as alterações previstas. O argumento `--gravar` aplica as
seções sugeridas com base no nome e na categoria de cada produto.

## Status HTTP utilizados

| Status | Significado |
|---|---|
| 200 | Operação concluída |
| 201 | Cadastro ou mensagem criado |
| 202 | Solicitação aceita |
| 204 | Operação concluída sem corpo de resposta |
| 400 | Erro geral de dominio |
| 401 | Login necessário ou sessão invalida |
| 403 | Usuário logado sem permissão |
| 404 | Recurso não encontrado |
| 409 | E-mail já cadastrado |
| 422 | Dados inválidos |
| 429 | Muitas tentativas em pouco tempo |

## Testes

Executar toda a suíte:

```powershell
.\venv\Scripts\python.exe -m pytest -q
```

Os testes cobrem:

- Cadastro e autenticação.
- Tokens JWT.
- Configuração do `.env`.
- Limite de tentativas.
- Mensagens públicas e administrativas.
- Status 401, 403 e 429.
- Cookies de sessão.
- CORS.
- Regras de vencimento dos lembretes.
- Token de cancelamento assinado.
- Envio de e-mail por SMTP e console.
- Rota pública de cancelamento.
- Cadastro, edição, listagem e ocultação de produtos.
- Upload, validação e substituição de fotos.
- Proteção administrativa dos endpoints de produtos.
- Integração dos produtos com o front-end administrativo.
- Cadastro, edição, listagem e ocultação de serviços da oficina.
- Publicação agendada, filtros e permissões das novidades.
- Upload de fotos de novidades e leitura autenticada pelo cliente.
- Edição de perfil e troca de senha próprias, incluindo permissões, senha atual,
  e-mail duplicado e limitação de tentativas.
- Controle de caixa: abertura, entradas, saídas, fechamento e cancelamento.
- Cálculo semanal, diferenças de caixa e exportação mensal em Excel.
- Normalização, cache, renovação de token e rota pública do Instagram.
- Organização automática de seções e migração da coluna `section` no banco.
- Validação de seções no cadastro e na edição administrativa de produtos.

O projeto atual possui testes automatizados para as funcionalidades implementadas até o Dia 14.

## Scripts úteis

Gerar chave secreta:

```powershell
.\venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Criar administrador:

```powershell
.\venv\Scripts\python.exe -m scripts.criar_admin
```

Iniciar servidor:

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Executar testes:

```powershell
.\venv\Scripts\python.exe -m pytest -q
```

Renovar token do Instagram:

```powershell
.\venv\Scripts\python.exe -m scripts.renovar_token_instagram
```

Organizar seções dos produtos existentes:

```powershell
.\venv\Scripts\python.exe -m scripts.organizar_secoes --gravar
```

## Front-end

A pasta `frontend-ajustes/` contém exemplos de integração:

- `AuthContext.jsx`
- `authService.js`
- `api.js`

Consulte `frontend-ajustes/LEIAME-FRONT.md` para instruções detalhadas.

A integração do Dia 13 também está documentada em `frontend-ajustes/LEIAME-FRONT.md`;
ela atualiza `/sobre` e usa o endpoint público `/instagram/posts`.

O front-end usa os papéis:

- `client`
- `admin`

A API devolve o papel no campo `papel`.

## Segurança

- Senhas nunca são devolvidas pela API.
- Senhas são armazenadas somente como hash bcrypt.
- Sessão usa cookie HTTP-only.
- Token JWT é assinado com uma chave secreta.
- Apenas o algoritmo HS256 é aceito.
- Usuários são consultados no banco em cada requisição autenticada.
- A API valida a configuração obrigatória antes de iniciar.
- CORS aceita apenas origens configuradas.
- Administradores não podem ser criados pela rota pública.
- `.env` e banco local não devem ser enviados ao repositório.

## Implantação no Render

Comando de início recomendado:

```text
uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"
```

Variáveis necessárias:

```env
DATABASE_URL=postgresql+psycopg://USUARIO:SENHA@HOST/BANCO?sslmode=require
SECRET_KEY=chave-gerada-no-servico
# Compatibilidade: o prazo efetivo continua fixo em 120 minutos
TOKEN_HORAS=2
ORIGENS_PERMITIDAS=https://seu-front-end.onrender.com
COOKIE_SEGURO=true
COOKIE_SAMESITE=lax
```

Em execução local, não use `COOKIE_SEGURO=true` com HTTP.

## Limitações atuais

- Não existe recuperação de senha.
- Não existe troca de senha.
- Não existe confirmação por e-mail.
- Não existe logout de todos os dispositivos.
- Não existe armazenamento distribuído para o limitador.
- O SQLite é adequado para desenvolvimento e não para grandes cargas concorrentes.
