import { useNavigate } from 'react-router-dom';
import PageTitle from '@/shared/components/PageTitle/PageTitle';
import Button from '@/shared/components/Button/Button';
import { useAuth } from '@/shared/auth/AuthContext';
import './ClientAreaHeader.css';

/**
 * Topo da área do cliente: saudação com o nome + botões.
 * Quem é administrador vê também o atalho "Painel do administrador".
 * (Esconder o botão é só conforto: quem protege o painel de verdade é a API e o ProtectedRoute.)
 */
export default function ClientAreaHeader() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();

  // Encerra a sessão e volta para o login
  const handleSignOut = () => {
    signOut();
    navigate('/login', { replace: true });
  };

  const firstName = user?.name?.split(' ')[0];

  return (
    <div className="client-header">
      <PageTitle title={firstName ? `Olá, ${firstName}` : 'Minha conta'} subtitle="Acompanhe seus pedidos, agendamentos e dados." />
      <div className="client-header__actions">
        {user?.role === 'admin' && <Button to="/admin/produtos" variant="outline">Painel do administrador</Button>}
        <Button variant="ghost" onClick={handleSignOut}>Sair</Button>
      </div>
    </div>
  );
}
