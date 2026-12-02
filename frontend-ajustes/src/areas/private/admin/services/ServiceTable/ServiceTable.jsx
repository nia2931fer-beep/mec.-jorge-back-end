import Button from '@/shared/components/Button/Button';
import { iconFor } from '@/areas/public/services/serviceIcons';
import './ServiceTable.css';

/**
 * Lista do painel: ícone, título, situação e ações.
 * @param {Array} services - Resposta de GET /services/all (traz "active").
 * @param {(service: object) => void} onEdit - Abre o formulário para editar.
 * @param {(service: object) => void} onToggle - Esconde (se ativo) ou reativa (se escondido).
 */
export default function ServiceTable({ services, onEdit, onToggle }) {
  if (services.length === 0) {
    return <p className="service-table__empty">Nenhum serviço cadastrado ainda.</p>;
  }

  return (
    <div className="service-table__wrap">
      <table className="service-table">
        <thead>
          <tr><th>Ícone</th><th>Serviço</th><th>Situação</th><th>Ações</th></tr>
        </thead>
        <tbody>
          {services.map((s) => {
            const Icon = iconFor(s.icon);
            return (
              <tr key={s.id} className={s.active ? '' : 'service-table__row--hidden'}>
                <td><span className="service-table__icon"><Icon size={20} aria-hidden="true" /></span></td>
                <td><strong>{s.title}</strong><small>{s.description}</small></td>
                <td>{s.active ? 'Visível no site' : 'Escondido'}</td>
                <td className="service-table__actions">
                  <Button variant="ghost" onClick={() => onEdit(s)}>Editar</Button>
                  <Button variant="ghost" onClick={() => onToggle(s)}>{s.active ? 'Esconder' : 'Reativar'}</Button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
