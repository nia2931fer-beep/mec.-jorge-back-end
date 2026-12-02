import { getJson, postJson, putJson, deleteJson, postForm } from '@/shared/services/api';

/**
 * Chamadas da API usadas só pelo painel de novidades (todas exigem login de administrador).
 */

/** Lista TODAS, inclusive escondidas e agendadas (traz "active"). */
export const listAllNews = () => getJson('/news/all');

/** Cadastra (sem foto). Devolve a novidade criada, com o id. */
export const createNews = (data) => postJson('/news', data);

/** Edita só os campos enviados. */
export const updateNews = (id, data) => putJson(`/news/${id}`, data);

/** "Tirar do ar" = esconder. Continua no banco e pode voltar. */
export const hideNews = (id) => deleteJson(`/news/${id}`);

/** Traz de volta uma novidade escondida. */
export const showNews = (id) => putJson(`/news/${id}`, { active: true });

/** Envia a foto. Devolve a novidade já com a URL nova da imagem. */
export function uploadNewsImage(id, file) {
  const form = new FormData();
  form.append('file', file); // o campo precisa se chamar exatamente "file"
  return postForm(`/news/${id}/image`, form, { timeout: 20000 });
}
