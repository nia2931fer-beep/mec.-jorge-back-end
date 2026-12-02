import { getJson } from '@/shared/services/api';

/** Quantas novidades a API devolve por página (precisa ser igual a TAMANHO_DA_PAGINA no back-end). */
export const PAGE_SIZE = 20;

/**
 * Novidades já publicadas (exige login: sem login a API responde 401).
 * @param {{kind?: string, page?: number, signal?: AbortSignal}} options
 */
export function listNews({ kind = '', page = 1, signal } = {}) {
  const params = new URLSearchParams({ pagina: String(page) });
  if (kind) params.set('kind', kind);
  return getJson(`/news?${params.toString()}`, { signal });
}
