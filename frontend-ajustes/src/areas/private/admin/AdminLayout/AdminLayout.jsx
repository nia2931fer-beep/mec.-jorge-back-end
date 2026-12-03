import { NavLink, Outlet } from 'react-router-dom';
import { Newspaper, Package, UserRound, Wrench } from 'lucide-react';
import './AdminLayout.css';

/**
 * Moldura de TODAS as telas do painel do administrador.
 * Mostra o título, o sub-menu (Produtos | Serviços) e, embaixo, a tela escolhida (<Outlet />).
 *
 * A proteção (só administrador entra) NÃO fica aqui: fica em App.jsx, no
 * <ProtectedRoute roles={['admin']} /> que envolve estas rotas. Assim, uma tela nova
 * do painel (ex.: "Mensagens") só precisa de uma linha em App.jsx e já nasce protegida.
 *
 * Para acrescentar uma aba: 1) crie a rota em App.jsx; 2) acrescente um item em ABAS.
 */
const ABAS = [
  { to: '/admin/produtos', label: 'Produtos', icon: Package },
  { to: '/admin/servicos', label: 'Serviços', icon: Wrench },
  { to: '/admin/novidades', label: 'Novidades', icon: Newspaper },
  { to: '/admin/conta', label: 'Minha conta', icon: UserRound },
];

export default function AdminLayout() {
  return (
    <section className="admin container fill">
      <header className="admin__header">
        <p className="admin__eyebrow">Painel do administrador</p>
        <nav className="admin__tabs" aria-label="Seções do painel">
          {ABAS.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} className={({ isActive }) => `admin__tab ${isActive ? 'is-active' : ''}`}>
              <Icon size={18} aria-hidden="true" /> {label}
            </NavLink>
          ))}
        </nav>
      </header>
      <Outlet />
    </section>
  );
}
