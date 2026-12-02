# Ajustes no front-end — Dia 10 (Novidades e lançamentos)

Copie a pasta `src/` DESTA pasta por cima da `src/` do seu projeto React (mesmo caminho,
substituindo o que já existir). Ela é CUMULATIVA: já inclui os Dias 7, 8 e 9.

## Pré-requisitos
Os mesmos do Dia 9: arquivos de login do Dia 4 aplicados, `VITE_API_URL=http://localhost:8000`
no `.env` do front, API do Dia 10 rodando e um administrador criado (`python -m scripts.criar_admin`).

## O que mudou
| Arquivo | O que faz |
|---|---|
| `App.jsx` | `/conta` vira um layout com abas (`/conta` e `/conta/novidades`, qualquer logado); `/admin/novidades` (só admin) |
| `areas/private/admin/AdminLayout/` | nova aba **Novidades** no painel |
| `areas/private/admin/news/` | NOVO painel: listar (inclusive escondidas e agendadas), nova, editar, foto, data de publicação, esconder e reativar |
| `areas/private/client-area/ClientAreaLayout/` | NOVO sub-menu da área do cliente (Minha conta · Novidades) |
| `areas/private/client-area/news/` | NOVA aba do cliente: lista com filtro por tipo, "Ler mais" e "Carregar mais" |
| `shared/news/newsKinds.js` | tipos (lançamento, novidade, promoção, aviso) e formatação de data no horário de São Paulo |

`ClientAreaPage.jsx` NÃO foi alterado: a tela "Minha conta" é a mesma de antes.

## Como testar
1. Suba a API e o front. Entre como administrador e abra **Painel do administrador > Novidades**.
2. Crie uma novidade do tipo Lançamento, com foto. Crie outra com "Publicar em" no futuro: ela fica "Agendada".
3. Entre como cliente comum (ou saia e crie uma conta): em `/conta` clique na aba **Novidades**. Aparece só a publicada.
4. Esconda a novidade no painel: ela some da aba do cliente. Reative: volta.
5. Sem login, abra `/conta/novidades`: erro 401. Como cliente, abra `/admin/novidades`: erro 403.
