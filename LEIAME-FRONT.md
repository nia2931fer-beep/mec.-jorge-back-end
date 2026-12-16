# Ajustes no front-end — Dia 12 (Caixa da loja)

Copie a pasta `src/` DESTA pasta por cima da `src/` do seu projeto React (mesmo caminho,
substituindo o que já existir). Ela é CUMULATIVA: já inclui os Dias 4 a 11.

## O que mudou no Dia 12
| Arquivo | O que faz |
|---|---|
| `areas/private/admin/cash/AdminCashPage.jsx` (+ `.css`) | NOVA tela `/admin/caixa`: situação do caixa, novo lançamento, mês em semanas, cancelar lançamento e botão **Baixar Excel** |
| `areas/private/admin/cash/CashForm/` | Formulário de lançamento (o tipo só mostra o que a API permite agora) |
| `areas/private/admin/cash/CashWeek/` | Uma semana: totais + tabela de lançamentos (cancelados riscados) |
| `areas/private/admin/cash/adminCashService.js` | Chamadas à API do caixa |
| `areas/private/admin/cash/cashFormat.js` | Dinheiro (R$), datas e leitura do valor digitado |
| `shared/services/api.js` | acrescenta `getBlob` (baixar arquivo, usado no Excel) |
| `areas/private/admin/AdminLayout/AdminLayout.jsx` | nova aba **Caixa** no painel |
| `App.jsx` | rota `/admin/caixa` (só administrador) |
| `areas/private/client-area/ClientAreaPage.jsx` | para o ADMIN: some "Meus pedidos" e "Meus agendamentos" e aparece o cartão **Caixa da loja**. O cliente continua igual |
| `areas/private/client-area/ClientAreaHeader/ClientAreaHeader.jsx` | subtítulo diferente para o administrador |

## Como testar
1. Suba a API (v0.12.0, com `pip install -r requirements.txt` para instalar `openpyxl` e `tzdata`) e o front.
2. Entre como administrador. Em `/conta` aparecem só "Caixa da loja" e "Meus dados".
3. Em **Caixa**: o tipo só oferece "Abertura de caixa". Lance abertura 60.
4. Agora o tipo oferece Entrada, Saída e Fechamento. Lance saída 10, saída 20, entrada 100, entrada 50.
5. Fechamento: digite 200. A tela mostra: esperado R$ 180,00, contado R$ 200,00, sobra de R$ 20,00.
6. Cancele um lançamento (motivo obrigatório): ele fica riscado e não entra nas somas.
7. **Baixar Excel**: uma aba "Resumo" e uma aba por semana.
8. Como cliente, `/admin/caixa` dá 403; sem login, 401.
