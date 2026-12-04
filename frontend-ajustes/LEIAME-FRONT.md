# Ajustes no front-end — Dias 11 e 12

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
| `areas/public/login/ForgotPasswordPage.jsx` e `ResetPasswordPage.jsx` | solicitar e confirmar redefinição de senha |
| `areas/public/login/PasswordRecoveryPage.css` | estilos das telas de redefinição |
| `shared/auth/authService.js` | inclui `requestPasswordReset` e `resetPassword` |
| `App.jsx` | rotas públicas `/recuperar-senha` e `/redefinir-senha` |

## Dia 12 — Recuperação de senha

`App.jsx` substitui a página indisponível de `/recuperar-senha` pelo formulário de
pedido e adiciona `/redefinir-senha`, aberto pelo link enviado por e-mail. As telas
estão em `areas/public/login/`; `shared/auth/authService.js` exporta
`requestPasswordReset` e `resetPassword`. O link "Esqueci minha senha" na tela de
login deve apontar para `/recuperar-senha`.

O envio real depende de configurar a API Resend ou SMTP no `.env` do backend. Para o
passo a passo e as variáveis necessárias, consulte a seção "Dia 12 — Recuperação de
senha" no `README.md`.

## Como testar
1. Suba a API (v0.12.0) e o front. Entre como administrador: Painel > **Minha conta**.
2. Troque só o nome: salva sem pedir senha, e o nome muda no topo.
3. Troque o e-mail: aparece o campo "Senha atual". Com a senha errada dá erro; com a certa salva. Saia e entre com o e-mail novo.
4. Troque a senha: erro se a atual estiver errada; depois entre com a nova.
5. Entre como cliente: em `/conta`, aba **Meus dados**, a mesma tela.
6. Sem login, `/conta/dados` dá 401; como cliente, `/admin/conta` dá 403.
