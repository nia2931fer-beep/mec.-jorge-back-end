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

Observação: produtos (`GET /products`) e contato (`POST /messages`) ainda falam com o
json-server. Se você apontar `VITE_API_URL` para a API nova, essas duas telas passam a
receber 404 até a API ganhar essas rotas.
