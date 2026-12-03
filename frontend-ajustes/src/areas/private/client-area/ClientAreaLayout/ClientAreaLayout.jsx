import { NavLink, Outlet } from 'react-router-dom';
import { Newspaper, Settings, UserRound } from 'lucide-react';
import './ClientAreaLayout.css';

/**
 * Moldura das telas da área do cliente (/conta): um sub-menu e, embaixo, a tela escolhida.
 * A proteção (precisa estar logado) fica em App.jsx, no <ProtectedRoute /> que envolve estas rotas.
 *
 * Para acrescentar uma aba: 1) crie a rota em App.jsx; 2) acrescente um item em ABAS.
 * `end` na primeira aba: sem ele, "Minha conta" ficaria marcada também em /conta/novidades.
 */
const ABAS = [
  { to: '/conta', label: 'Minha conta', icon: UserRound, end: true },
  { to: '/conta/novidades', label: 'Novidades', icon: Newspaper },
  { to: '/conta/dados', label: 'Meus dados', icon: Settings },
];

export default function ClientAreaLayout() {
  return (
    <div className="client-layout fill">
      <nav className="client-layout__tabs container" aria-label="Seções da sua conta">
        {ABAS.map(({ to, label, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end} className={({ isActive }) => `client-layout__tab ${isActive ? 'is-active' : ''}`}>
            <Icon size={18} aria-hidden="true" /> {label}
          </NavLink>
        ))}
      </nav>
      <Outlet />
    </div>
  );
}
