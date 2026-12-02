import { useCallback, useEffect, useState } from 'react';
import { API_URL, getJson, isAbort } from '@/shared/services/api';
import { HttpError, toUserError } from '@/shared/errors/HttpError';
import { SERVICES } from './services.data';

const NOT_FOUND = { status: 404, message: 'Esse serviço não existe ou não está mais disponível.' };

/**
 * Carrega a lista de serviços (página "Serviços").
 *  - Com API: GET /services (só os ativos), com estados de carregando e de erro.
 *  - Sem API: usa os dados locais.
 */
export function useServices() {
  const [state, setState] = useState(() => (
    API_URL ? { status: 'loading', services: [], error: null } : { status: 'success', services: SERVICES, error: null }
  ));
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!API_URL) return undefined;
    const controller = new AbortController();
    setState((current) => ({ ...current, status: 'loading', error: null }));

    getJson('/services', { signal: controller.signal })
      .then((data) => {
        if (!Array.isArray(data)) throw new HttpError(502); // resposta inesperada
        setState({ status: 'success', services: data, error: null });
      })
      .catch((error) => {
        if (isAbort(error)) return;
        setState({ status: 'error', services: [], error: toUserError(error) });
      });

    return () => controller.abort('cancel');
  }, [attempt]);

  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  return { ...state, retry };
}

/**
 * Carrega UM serviço (tela "Saiba mais", /servicos/:id).
 * A API responde 404 se o serviço não existe ou foi escondido pelo administrador.
 */
export function useService(id) {
  const [state, setState] = useState({ status: 'loading', service: null, error: null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!/^\d+$/.test(String(id))) {
      setState({ status: 'error', service: null, error: NOT_FOUND });
      return undefined;
    }

    if (!API_URL) {
      const service = SERVICES.find((s) => String(s.id) === String(id));
      setState(service
        ? { status: 'success', service, error: null }
        : { status: 'error', service: null, error: NOT_FOUND });
      return undefined;
    }

    const controller = new AbortController();
    setState({ status: 'loading', service: null, error: null });

    getJson(`/services/${id}`, { signal: controller.signal })
      .then((data) => {
        if (!data || typeof data !== 'object' || Array.isArray(data)) throw new HttpError(502);
        setState({ status: 'success', service: data, error: null });
      })
      .catch((error) => {
        if (isAbort(error)) return;
        setState({ status: 'error', service: null, error: toUserError(error) });
      });

    return () => controller.abort('cancel');
  }, [id, attempt]);

  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  return { ...state, retry };
}
