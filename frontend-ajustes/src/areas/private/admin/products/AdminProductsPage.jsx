import { useCallback, useEffect, useMemo, useState } from 'react';
import { Plus } from 'lucide-react';
import Button from '@/shared/components/Button/Button';
import ErrorState from '@/shared/errors/ErrorState/ErrorState';
import { toUserError } from '@/shared/errors/HttpError';
import { isAbort } from '@/shared/services/api';
import { usePageTitle } from '@/shared/hooks/usePageTitle';
import ProductTable from './ProductTable/ProductTable';
import ProductForm from './ProductForm/ProductForm';
import { hideProduct, listAllProducts, showProduct } from './adminProductsService';
import './AdminProductsPage.css';

/** Marca provisória que a API usa quando o admin não informa: não vale como sugestão. */
const MARCA_PADRAO = 'A definir';

/** Valores únicos (sem repetir, em ordem alfabética) de um campo dos produtos. */
const uniqueSorted = (products, field) => (
  [...new Set(products.map((p) => p[field]).filter((v) => v && v !== MARCA_PADRAO))]
    .sort((a, b) => a.localeCompare(b, 'pt-BR'))
);

/**
 * Painel de produtos (PRIVADO: só administrador; a proteção está em App.jsx).
 * Lista todos os produtos (inclusive escondidos), cadastra, edita, esconde e reativa.
 *
 * "NOVOS FILTROS": os filtros do site (marca e categoria) são montados a partir dos
 * próprios produtos. Então criar um filtro novo = cadastrar um produto com uma categoria
 * (ou marca) que ainda não existe. Para ajudar, o formulário recebe as categorias e marcas
 * JÁ usadas como sugestões (evita criar "Filtros" e "Filtro" por engano).
 */
export default function AdminProductsPage() {
  usePageTitle('Painel · Produtos');
  const [state, setState] = useState({ status: 'loading', products: [], error: null });
  // null = formulário fechado · {} = produto novo · {...produto} = editando
  const [editing, setEditing] = useState(null);
  const [actionError, setActionError] = useState('');

  const load = useCallback(() => {
    setState((s) => ({ ...s, status: 'loading', error: null }));
    return listAllProducts()
      .then((products) => setState({ status: 'success', products, error: null }))
      .catch((error) => {
        if (isAbort(error)) return;
        setState({ status: 'error', products: [], error: toUserError(error) });
      });
  }, []);

  useEffect(() => { load(); }, [load]);

  const categories = useMemo(() => uniqueSorted(state.products, 'category'), [state.products]);
  const brands = useMemo(() => uniqueSorted(state.products, 'brand'), [state.products]);

  // Esconder e reativar são a mesma ação com sentido contrário.
  async function toggle(product) {
    setActionError('');
    try {
      await (product.active ? hideProduct(product.id) : showProduct(product.id));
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
    <div className="admin-products">
      <header className="admin-products__header">
        <h1>Produtos</h1>
        {!editing && (
          <Button onClick={() => setEditing({})}><Plus size={18} aria-hidden="true" /> Novo produto</Button>
        )}
      </header>

      {editing && (
        <ProductForm
          // key: ao trocar de produto (ou de "novo" para "editar") o formulário recomeça do zero
          key={editing.id ?? 'novo'}
          product={editing}
          categories={categories}
          brands={brands}
          onSaved={handleSaved}
          onCancel={() => setEditing(null)}
        />
      )}

      {actionError && <p className="admin-products__error" role="alert">{actionError}</p>}

      {state.status === 'loading' && <p className="admin-products__info">Carregando…</p>}
      {state.status === 'error' && (
        <ErrorState status={state.error.status} message={state.error.message} onRetry={load} />
      )}
      {state.status === 'success' && (
        <ProductTable products={state.products} onEdit={setEditing} onToggle={toggle} />
      )}
    </div>
  );
}
