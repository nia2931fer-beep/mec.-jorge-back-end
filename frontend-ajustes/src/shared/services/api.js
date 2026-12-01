import { HttpError } from '@/shared/errors/HttpError';
import { getErrorInfo } from '@/shared/errors/errorCatalog';

/** URL base da API (arquivo .env → VITE_API_URL). Vazia = sem back-end configurado. */
export const API_URL = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');

const TIMEOUT_MS = 8000;

/**
 * Faz uma requisição JSON e SEMPRE devolve sucesso ou lança HttpError com o
 * código certo:
 *  - sem API configurada ........ 503
 *  - sem conexão / servidor off . 503
 *  - passou do tempo limite ..... 504
 *  - resposta HTTP não-2xx ...... o próprio status (400, 401, 404, 500...)
 *  - corpo que não é JSON ....... 502
 * @param {string} path - Ex.: '/products'.
 * @param {{method?: string, body?: object|FormData, signal?: AbortSignal, timeout?: number}} [options]
 * @returns {Promise<any>} JSON da resposta (ou null se 204).
 */
export async function request(path, { method = 'GET', body, signal, timeout = TIMEOUT_MS } = {}) {
  if (!API_URL) throw new HttpError(503, undefined, { code: 'NO_API' });

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort('timeout'), timeout);
  // Cancelamento pedido por quem chamou (ex.: o componente foi desmontado)
  signal?.addEventListener('abort', () => controller.abort('cancel'), { once: true });

  // Envio de foto usa FormData. Nesse caso o navegador monta o Content-Type sozinho
  // (multipart/form-data com o "boundary"): se nós o escrevêssemos, o envio quebraria.
  const isForm = body instanceof FormData;

  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers: body && !isForm ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
      signal: controller.signal,
      // Envia (e recebe) o cookie de login. Sem isto o navegador NÃO manda o cookie
      // para a API, e o login "não gruda".
      credentials: 'include',
    });
  } catch (error) {
    if (controller.signal.reason === 'timeout') throw new HttpError(504, undefined, { cause: error, code: 'TIMEOUT' });
    if (controller.signal.reason === 'cancel') throw error; // cancelamento voluntário: quem chamou ignora
    throw new HttpError(503, undefined, { cause: error, code: 'NETWORK' });
  } finally {
    clearTimeout(timer);
  }

  if (!response.ok) {
    // Erros 4xx da API vêm com a mensagem pronta em português (campo "detail"):
    // ex.: 401 "E-mail ou senha incorretos.", 409 "Já existe uma conta com este e-mail.".
    // Erros 5xx continuam com a mensagem genérica do catálogo.
    const detalhe = await lerDetalhe(response);
    throw new HttpError(response.status, detalhe ?? getErrorInfo(response.status).message);
  }
  if (response.status === 204) return null;
  try {
    return await response.json();
  } catch (error) {
    throw new HttpError(502, undefined, { cause: error });
  }
}

/**
 * Lê a mensagem de erro que a API mandou ({"detail": "texto"}). Devolve undefined
 * se não houver (ou se for erro de servidor), para valer a mensagem do catálogo.
 * @param {Response} response
 * @returns {Promise<string|undefined>}
 */
async function lerDetalhe(response) {
  if (response.status >= 500) return undefined;
  try {
    const corpo = await response.json();
    return typeof corpo?.detail === 'string' ? corpo.detail : undefined;
  } catch {
    return undefined;
  }
}

/** GET JSON. */
export const getJson = (path, options) => request(path, { ...options, method: 'GET' });
/** POST JSON. */
export const postJson = (path, body, options) => request(path, { ...options, method: 'POST', body });
/** PUT JSON (editar). */
export const putJson = (path, body, options) => request(path, { ...options, method: 'PUT', body });
/** DELETE (a API responde 204, sem corpo). */
export const deleteJson = (path, options) => request(path, { ...options, method: 'DELETE' });
/** POST de arquivo (FormData). */
export const postForm = (path, formData, options) => request(path, { ...options, method: 'POST', body: formData });

/** true quando o erro foi só um cancelamento voluntário (não deve aparecer na tela). */
export const isAbort = (error) => error?.name === 'AbortError';
