import { getJson, postJson, putJson, deleteJson, postForm } from '@/shared/services/api';

/**
 * Chamadas da API usadas só pelo painel de produtos. A tela não monta URL nem
 * FormData: pede aqui, e se a API mudar, só este arquivo muda.
 * Todas exigem login de administrador (o cookie vai junto; ver credentials em api.js).
 */

/** Lista TODOS os produtos, inclusive os escondidos (traz o campo "active"). */
export const listAllProducts = () => getJson('/products/all');

/** Cadastra um produto (sem foto). Devolve o produto criado, com o id. */
export const createProduct = (data) => postJson('/products', data);

/** Edita só os campos enviados. */
export const updateProduct = (id, data) => putJson(`/products/${id}`, data);

/** "Apagar" = esconder do site. O produto continua no banco e pode voltar. */
export const hideProduct = (id) => deleteJson(`/products/${id}`);

/** Traz de volta um produto escondido. */
export const showProduct = (id) => putJson(`/products/${id}`, { active: true });

/** Envia a foto. Devolve o produto já com a URL nova da imagem. */
export function uploadProductImage(id, file) {
  const form = new FormData();
  form.append('file', file); // o nome do campo precisa ser exatamente "file" (é o que a API lê)
  return postForm(`/products/${id}/image`, form, { timeout: 20000 }); // upload pode passar de 8 s
}
