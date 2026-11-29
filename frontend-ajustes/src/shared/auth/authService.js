import { API_URL, getJson, postJson } from '@/shared/services/api';
import { HttpError } from '@/shared/errors/HttpError';

/**
 * Converte o usuário no formato da API ({id, nome, email, papel, criadoEm}) para o
 * formato que o site usa ({id, name, email, role}). Só dados de EXIBIÇÃO: quem manda
 * de verdade é o cookie de sessão, que o JavaScript nem consegue ler.
 */
function paraUsuarioDoSite(usuario) {
  return { id: usuario.id, name: usuario.nome, email: usuario.email, role: usuario.papel };
}

/**
 * Login: POST /auth/login. A API confere a senha (hash) e grava o cookie httpOnly.
 * @param {{email: string, password: string}} credentials
 * @returns {Promise<{user: {id: number, name: string, email: string, role: string}}>}
 * @throws {HttpError} 401 (e-mail ou senha incorretos), 429 (tentativas demais), 503/504 (API fora)
 */
export async function login({ email, password }) {
  if (!API_URL) throw new HttpError(503, 'O login está indisponível no momento. Tente novamente mais tarde.');
  const usuario = await postJson('/auth/login', { email: email.trim(), senha: password });
  return { user: paraUsuarioDoSite(usuario) };
}

/**
 * Pergunta à API quem está logado (GET /auth/me), usando o cookie de sessão.
 * @returns {Promise<object|null|undefined>}
 *   - usuário .... a sessão vale
 *   - null ....... a sessão não vale mais (401): é preciso entrar de novo
 *   - undefined .. não deu para saber (API fora do ar): mantenha o que já estava
 */
export async function fetchSession() {
  try {
    return paraUsuarioDoSite(await getJson('/auth/me'));
  } catch (error) {
    if (error instanceof HttpError && error.status === 401) return null;
    return undefined;
  }
}

/** Encerra a sessão na API (apaga o cookie). Se a API estiver fora, a saída local continua valendo. */
export async function logout() {
  try {
    await postJson('/auth/logout');
  } catch {
    /* ignora: o usuário já foi deslogado na tela */
  }
}
