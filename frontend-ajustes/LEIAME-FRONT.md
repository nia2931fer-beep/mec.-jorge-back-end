# Ajustes no front-end — Dia 11 ("Meus dados": editar a própria conta)

Copie a pasta `src/` DESTA pasta por cima da `src/` do seu projeto React (mesmo caminho,
substituindo o que já existir). Ela é CUMULATIVA: já inclui os Dias 7 a 10 e os arquivos de login do Dia 4.

## O que mudou
| Arquivo | O que faz |
|---|---|
| `areas/private/account/AccountSettingsPage.jsx` (+ `.css`) | NOVA tela "Meus dados": nome, e-mail (pede a senha atual se o e-mail mudar) e troca de senha. A MESMA tela serve administrador e cliente |
| `shared/auth/authService.js` | acrescenta `updateProfile` e `changePassword` |
| `shared/auth/AuthContext.jsx` | acrescenta `updateUser`: o nome do topo muda na hora depois de salvar |
| `App.jsx` | rotas `/conta/dados` (qualquer logado) e `/admin/conta` (só admin) |
| `AdminLayout.jsx` | nova aba **Minha conta** no painel |
| `ClientAreaLayout.jsx` | nova aba **Meus dados** na área do cliente |

## Como testar
1. Suba a API (v0.11.0) e o front. Entre como administrador: Painel > **Minha conta**.
2. Troque só o nome: salva sem pedir senha, e o nome muda no topo.
3. Troque o e-mail: aparece o campo "Senha atual". Com a senha errada dá erro; com a certa salva. Saia e entre com o e-mail novo.
4. Troque a senha: erro se a atual estiver errada; depois entre com a nova.
5. Entre como cliente: em `/conta`, aba **Meus dados**, a mesma tela.
6. Sem login, `/conta/dados` dá 401; como cliente, `/admin/conta` dá 403.
