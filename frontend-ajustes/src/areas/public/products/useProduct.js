import { useCallback, useEffect, useState } from 'react';
import { API_URL, getJson, isAbort } from '@/shared/services/api';
import { HttpError, toUserError } from '@/shared/errors/HttpError';
import { PRODUCTS } from './products.data';

const NOT_FOUND = { status: 404, message: 'Esse produto não existe ou não está mais disponível.' };

/**
 * Carrega UM produto, para a página de detalhe (/produtos/:id).
 *  - Com API (VITE_API_URL): GET /products/{id}. A API responde 404 se o produto não
 *    existe ou foi escondido pela administradora.
 *  - Sem API: procura nos dados locais.
 *  - Endereço com id que não é número (ex.: /produtos/abc): 404 direto, sem chamar a API.
 * @param {string} id - Vem da URL (useParams), por isso chega como texto.
 * @returns {{status: 'loading'|'success'|'error', product: object|null, error: {status:number,message:string}|null, retry: Function}}
 */
export function useProduct(id) {
  const [state, setState] = useState({ status: 'loading', product: null, error: null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!/^\d+$/.test(String(id))) {
      setState({ status: 'error', product: null, error: NOT_FOUND });
      return undefined;
    }

    if (!API_URL) {
      const product = PRODUCTS.find((p) => String(p.id) === String(id));
      setState(product
        ? { status: 'success', product, error: null }
        : { status: 'error', product: null, error: NOT_FOUND });
      return undefined;
    }

    const controller = new AbortController();
    setState({ status: 'loading', product: null, error: null });

    getJson(`/products/${id}`, { signal: controller.signal })
      .then((data) => {
        // Resposta que não é um objeto = servidor devolveu algo inesperado → 502
        if (!data || typeof data !== 'object' || Array.isArray(data)) throw new HttpError(502);
        setState({ status: 'success', product: data, error: null });
      })
      .catch((error) => {
        if (isAbort(error)) return; // saiu da página: ignorar
        setState({ status: 'error', product: null, error: toUserError(error) });
      });

    return () => controller.abort('cancel');
  }, [id, attempt]);

  // Botão "Tentar novamente"
  const retry = useCallback(() => setAttempt((n) => n + 1), []);

  return { ...state, retry };
}
