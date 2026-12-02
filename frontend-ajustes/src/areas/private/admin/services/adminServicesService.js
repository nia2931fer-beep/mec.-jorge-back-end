import { getJson, postJson, putJson, deleteJson } from '@/shared/services/api';

/**
 * Chamadas da API usadas só pelo painel de serviços (todas exigem login de administrador).
 * A tela não monta URL: pede aqui, e se a API mudar, só este arquivo muda.
 */

/** Lista TODOS os serviços, inclusive os escondidos (traz o campo "active"). */
export const listAllServices = () => getJson('/services/all');

/** Cadastra um serviço. Devolve o serviço criado, com o id. */
export const createService = (data) => postJson('/services', data);

/** Edita só os campos enviados. */
export const updateService = (id, data) => putJson(`/services/${id}`, data);

/** "Tirar" = esconder do site. O serviço continua no banco e pode voltar. */
export const hideService = (id) => deleteJson(`/services/${id}`);

/** Traz de volta um serviço escondido. */
export const showService = (id) => putJson(`/services/${id}`, { active: true });
