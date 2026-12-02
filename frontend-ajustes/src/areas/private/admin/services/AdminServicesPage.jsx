import { useCallback, useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import Button from '@/shared/components/Button/Button';
import ErrorState from '@/shared/errors/ErrorState/ErrorState';
import { toUserError } from '@/shared/errors/HttpError';
import { isAbort } from '@/shared/services/api';
import { usePageTitle } from '@/shared/hooks/usePageTitle';
import ServiceTable from './ServiceTable/ServiceTable';
import ServiceForm from './ServiceForm/ServiceForm';
import { hideService, listAllServices, showService } from './adminServicesService';
import './AdminServicesPage.css';

/**
 * Painel de serviços (PRIVADO: só administrador; a proteção está em App.jsx).
 * Lista todos os serviços (inclusive escondidos), cadastra, edita, esconde e reativa.
 * Mesma ideia do painel de produtos, só que sem foto.
 */
export default function AdminServicesPage() {
  usePageTitle('Painel · Serviços');
  const [state, setState] = useState({ status: 'loading', services: [], error: null });
  // null = formulário fechado · {} = serviço novo · {...serviço} = editando
  const [editing, setEditing] = useState(null);
  const [actionError, setActionError] = useState('');

  const load = useCallback(() => {
    setState((s) => ({ ...s, status: 'loading', error: null }));
    return listAllServices()
      .then((services) => setState({ status: 'success', services, error: null }))
      .catch((error) => {
        if (isAbort(error)) return;
        setState({ status: 'error', services: [], error: toUserError(error) });
      });
  }, []);

  useEffect(() => { load(); }, [load]);

  async function toggle(service) {
    setActionError('');
    try {
      await (service.active ? hideService(service.id) : showService(service.id));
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
    <div className="admin-services">
      <header className="admin-services__header">
        <h1>Serviços</h1>
        {!editing && (
          <Button onClick={() => setEditing({})}><Plus size={18} aria-hidden="true" /> Novo serviço</Button>
        )}
      </header>

      {editing && (
        <ServiceForm
          key={editing.id ?? 'novo'}
          service={editing}
          onSaved={handleSaved}
          onCancel={() => setEditing(null)}
        />
      )}

      {actionError && <p className="admin-services__error" role="alert">{actionError}</p>}

      {state.status === 'loading' && <p className="admin-services__info">Carregando…</p>}
      {state.status === 'error' && (
        <ErrorState status={state.error.status} message={state.error.message} onRetry={load} />
      )}
      {state.status === 'success' && (
        <ServiceTable services={state.services} onEdit={setEditing} onToggle={toggle} />
      )}
    </div>
  );
}
