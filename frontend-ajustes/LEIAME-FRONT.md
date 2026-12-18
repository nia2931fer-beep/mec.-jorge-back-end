# Ajustes no front-end — Dia 13 (página Sobre + carrossel do Instagram)

Copie a pasta `src/` DESTA pasta por cima da `src/` do seu projeto React (mesmo caminho,
substituindo o que já existir). Ela é CUMULATIVA: inclui os ajustes dos Dias 4 a 12.

## O que mudou no Dia 13
| Arquivo | O que faz |
|---|---|
| `areas/public/about/AboutPage.jsx` (+ `.css`) | A rota `/sobre` agora tem 3 blocos separados por linha vermelha: **oficina**, **Instagram** (metade / metade) e **loja**. Fundo preto |
| `areas/public/about/about.data.js` | Textos e fotos (troque aqui, sem mexer no JSX) |
| `areas/public/about/InstagramCarousel/InstagramCarousel.jsx` (+ `.css`) | Carrossel (rolagem do dedo no celular, setas no computador). Cada post abre no Instagram |
| `areas/public/about/InstagramCarousel/useInstagram.js` | Busca `GET /instagram/posts` na API |

`App.jsx` NÃO muda: a rota `sobre` já aponta para `AboutPage`, no mesmo caminho de antes
(`@/areas/public/about/AboutPage`). Se você tinha uma `AboutPage` antiga, ela é substituída.

## Fotos
Coloque duas fotos na pasta `public/images/` do projeto:
- `oficina.jpg` (bloco da oficina)
- `loja.jpg` (bloco da loja)

Outros nomes? Troque `OFFICE_PHOTO` e `STORE_PHOTO` em `about.data.js`.
Sem a foto, o bloco simplesmente ocupa a largura toda (nada quebra).

## Variável de ambiente
Nenhuma nova no front: ele já usa `VITE_API_URL`. O token do Instagram fica só no back-end.

## Como testar
1. Suba a API (v0.13.0) e o front, abra `/sobre`.
2. SEM `INSTAGRAM_TOKEN` na API: aparece o bloco do Instagram só com o botão **@mecanico_jorge_pa** (sem carrossel).
3. COM o token (veja o manual): aparece o carrossel com os últimos posts; clicar abre o post no Instagram.
4. Poste algo novo no Instagram: em até 10 minutos ele aparece no carrossel (é o tempo do cache da API).
5. Celular: arraste o carrossel com o dedo.
