import { useCallback, useEffect, useState } from 'react';
import ErrorState from '@/shared/errors/ErrorState/ErrorState';
import Button from '@/shared/components/Button/Button';
import { HttpError, toUserError } from '@/shared/errors/HttpError';
import { isAbort } from '@/shared/services/api';
import { usePageTitle } from '@/shared/hooks/usePageTitle';
import { NEWS_KINDS } from '@/shared/news/newsKinds';
import NewsCard from './NewsCard/NewsCard';
import { PAGE_SIZE, listNews } from './newsService';
import './ClientNewsPage.css';

/**
 * Aba "Novidades" da área do cliente (PRIVADA: precisa estar logado).
 * Mostra o que o administrador publicou, das mais novas para as mais antigas,
 * com filtro por tipo e botão "Carregar mais" (20 por página).
 */
export default function ClientNewsPage() {
  usePageTitle('Novidades');
  const [kind, setKind] = useState('');
  const [page, setPage] = useState(1);
  const [state, setState] = useState({ status: 'loading', items: [], hasMore: false, error: null });

  // Trocar o filtro recomeça da página 1.
  const chooseKind = (value) => { setKind(value); setPage(1); };

  const [attempt, setAttempt] = useState(0);
  const retry = useCallback(() => setAttempt((n) => n + 1), []);

  useEffect(() => {
    const controller = new AbortController();
    setState((s) => ({ ...s, status: page === 1 ? 'loading' : s.status, error: null }));

    listNews({ kind, page, signal: controller.signal })
      .then((data) => {
        if (!Array.isArray(data)) throw new HttpError(502); // resposta inesperada
        setState((s) => ({
          status: 'success',
          // página 1 substitui a lista; as seguintes acrescentam no fim
          items: page === 1 ? data : [...s.items, ...data],
          hasMore: data.length === PAGE_SIZE,
          error: null,
        }));
      })
      .catch((error) => {
        if (isAbort(error)) return;
        setState({ status: 'error', items: [], hasMore: false, error: toUserError(error) });
      });

    return () => controller.abort('cancel');
  }, [kind, page, attempt]);

  return (
    <section className="client-news container fill">
      <h1>Novidades e lançamentos</h1>

      <div className="client-news__filters" role="group" aria-label="Filtrar por tipo">
        {[{ value: '', label: 'Todas' }, ...NEWS_KINDS].map((k) => (
          <button
            key={k.value || 'todas'} type="button"
            className={`client-news__chip ${kind === k.value ? 'is-active' : ''}`}
            aria-pressed={kind === k.value}
            onClick={() => chooseKind(k.value)}
          >
            {k.label}
          </button>
        ))}
      </div>

      {state.status === 'loading' && <p className="client-news__info" aria-busy="true">Carregando…</p>}
      {state.status === 'error' && (
        <ErrorState status={state.error.status} message={state.error.message} onRetry={retry} />
      )}
      {state.status === 'success' && state.items.length === 0 && (
        <p className="client-news__info">Nenhuma novidade por aqui ainda. Volte em breve!</p>
      )}
      {state.status === 'success' && state.items.length > 0 && (
        <div className="client-news__list">
          {state.items.map((item) => <NewsCard key={item.id} item={item} />)}
        </div>
      )}
      {state.status === 'success' && state.hasMore && (
        <Button variant="outline" onClick={() => setPage((p) => p + 1)}>Carregar mais</Button>
      )}
    </section>
  );
}
