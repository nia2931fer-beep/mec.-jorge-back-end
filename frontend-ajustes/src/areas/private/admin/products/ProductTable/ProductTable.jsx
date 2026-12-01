import { ImageOff } from 'lucide-react';
import Button from '@/shared/components/Button/Button';
import './ProductTable.css';

/**
 * Lista do painel: foto, nome, categoria, situação e ações.
 * @param {Array} products - Resposta de GET /products/all (traz "active").
 * @param {(product: object) => void} onEdit - Abre o formulário para editar.
 * @param {(product: object) => void} onToggle - Esconde (se ativo) ou reativa (se escondido).
 */
export default function ProductTable({ products, onEdit, onToggle }) {
  if (products.length === 0) {
    return <p className="product-table__empty">Nenhum produto cadastrado ainda.</p>;
  }

  return (
    <div className="product-table__wrap">
      <table className="product-table">
        <thead>
          <tr><th>Foto</th><th>Nome</th><th>Categoria</th><th>Situação</th><th>Ações</th></tr>
        </thead>
        <tbody>
          {products.map((p) => (
            <tr key={p.id} className={p.active ? '' : 'product-table__row--hidden'}>
              <td>
                {p.image
                  ? <img src={p.image} alt="" width="56" height="56" loading="lazy" />
                  : <span className="product-table__nophoto" title="Sem foto"><ImageOff size={20} aria-hidden="true" /></span>}
              </td>
              <td><strong>{p.name}</strong><small>{p.brand}</small></td>
              <td>{p.category}</td>
              <td>{p.active ? 'Visível no site' : 'Escondido'}</td>
              <td className="product-table__actions">
                <Button variant="ghost" onClick={() => onEdit(p)}>Editar</Button>
                <Button variant="ghost" onClick={() => onToggle(p)}>{p.active ? 'Esconder' : 'Reativar'}</Button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
