# Ajustes no front-end (projeto React do Mecânico Jorge)

Copie estes 3 arquivos por cima dos originais, mantendo o mesmo caminho:

| Arquivo | O que muda |
|---|---|
| `src/shared/services/api.js` | `credentials: 'include'` (envia o cookie de login) e passa a mostrar a mensagem em português que a API manda nos erros 4xx |
| `src/shared/auth/authService.js` | `login` chama `POST /auth/login` (envia `senha`, converte `nome`/`papel` para `name`/`role`); novas `fetchSession` e `logout` |
| `src/shared/auth/AuthContext.jsx` | ao abrir o site confere `GET /auth/me`; `signOut` chama `POST /auth/logout` |

Nenhuma tela mudou: `LoginForm`, `ProtectedRoute` e `ClientAreaHeader` continuam iguais.

No `.env` do front: `VITE_API_URL=http://localhost:8000` (a API do curso roda na porta 8000;
o json-server usava a 3000).

## Dia 7 e Dia 8 — Catálogo

A API atende o catálogo de produtos:

- `GET /products` lista produtos ativos.
- `GET /products/{id}` retorna os detalhes de um produto ativo; produto oculto ou
  inexistente retorna 404.
- As rotas administrativas de produtos exigem uma sessão de administrador.

Os arquivos de exemplo do Dia 8 em `src/areas/public/products/` incluem o cartão do
catálogo, a página de detalhe e o hook `useProduct`. `src/App.jsx` registra a rota
`/produtos/:id`.

Esses componentes são trechos para o front-end React completo e dependem de módulos
compartilhados (layouts, componentes de interface, tratamento de erros e dados locais)
que não estão incluídos nesta pasta de ajustes. Integre os arquivos aos caminhos
equivalentes do front-end principal sem substituir os componentes compartilhados.

O formulário de contato usa o endpoint da API `POST /mensagens` (o nome da rota está
no plural em português); revise o serviço do front-end para usar esse caminho.
