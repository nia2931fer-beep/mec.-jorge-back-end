import { useCallback, useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import Button from '@/shared/components/Button/Button';
import ErrorState from '@/shared/errors/ErrorState/ErrorState';
import { toUserError } from '@/shared/errors/HttpError';
import { isAbort } from '@/shared/services/api';
import { usePageTitle } from '@/shared/hooks/usePageTitle';
import NewsTable from './NewsTable/NewsTable';
import NewsForm from './NewsForm/NewsForm';
import { hideNews, listAllNews, showNews } from './adminNewsService';
import './AdminNewsPage.css';

/**
 * Painel de novidades e lançamentos (PRIVADO: só administrador; a proteção está em App.jsx).
 * Lista todas (inclusive escondidas e agendadas), cadastra, edita, esconde e reativa.
 */
export default function AdminNewsPage() {
  usePageTitle('Painel · Novidades');
  const [state, setState] = useState({ status: 'loading', items: [], error: null });
  // null = formulário fechado · {} = novidade nova · {...novidade} = editando
  const [editing, setEditing] = useState(null);
  const [actionError, setActionError] = useState('');

  const load = useCallback(() => {
    setState((s) => ({ ...s, status: 'loading', error: null }));
    return listAllNews()
      .then((items) => setState({ status: 'success', items, error: null }))
      .catch((error) => {
        if (isAbort(error)) return;
        setState({ status: 'error', items: [], error: toUserError(error) });
      });
  }, []);

  useEffect(() => { load(); }, [load]);

  async function toggle(item) {
    setActionError('');
    try {
      await (item.active ? hideNews(item.id) : showNews(item.id));
      await load();
    } catch (error) {
      setActionError(toUserError(error).message);
    }
  }

  function handleSaved() {
    setEditing(null);
    load();
  }

  return (
    <div className="admin-news">
      <header className="admin-news__header">
        <h1>Novidades e lançamentos</h1>
        {!editing && (
          <Button onClick={() => setEditing({})}><Plus size={18} aria-hidden="true" /> Nova novidade</Button>
        )}
      </header>

      {editing && (
        <NewsForm
          key={editing.id ?? 'nova'}
          item={editing}
          onSaved={handleSaved}
          onCancel={() => setEditing(null)}
        />
      )}

      {actionError && <p className="admin-news__error" role="alert">{actionError}</p>}

      {state.status === 'loading' && <p className="admin-news__info">Carregando…</p>}
      {state.status === 'error' && (
        <ErrorState status={state.error.status} message={state.error.message} onRetry={load} />
      )}
      {state.status === 'success' && (
        <NewsTable items={state.items} onEdit={setEditing} onToggle={toggle} />
      )}
    </div>
  );
}
