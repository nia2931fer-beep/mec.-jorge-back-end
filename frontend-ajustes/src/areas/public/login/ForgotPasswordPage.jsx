import { useState } from 'react';
import { Link } from 'react-router-dom';
import Button from '@/shared/components/Button/Button';
import { requestPasswordReset } from '@/shared/auth/authService';
import { toUserError } from '@/shared/errors/HttpError';
import { usePageTitle } from '@/shared/hooks/usePageTitle';
import './PasswordRecoveryPage.css';

const MENSAGEM_GENERICA =
  'Se houver uma conta com esse e-mail, enviaremos instruções para redefinir a senha.';

export default function ForgotPasswordPage() {
  usePageTitle('Esqueci minha senha');
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState({ type: '', text: '' });
  const [sending, setSending] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setStatus({ type: '', text: '' });
    setSending(true);
    try {
      const resposta = await requestPasswordReset(email);
      setStatus({ type: 'ok', text: resposta?.mensagem || MENSAGEM_GENERICA });
    } catch (error) {
      setStatus({ type: 'error', text: toUserError(error).message });
    } finally {
      setSending(false);
    }
  }

  return (
    <main className="password-recovery">
      <h1>Esqueci minha senha</h1>
      <p>Informe o e-mail da sua conta para receber um link de redefinição.</p>
      <form className="password-recovery__card" onSubmit={handleSubmit}>
        <label htmlFor="recovery-email">E-mail</label>
        <input
          id="recovery-email"
          type="email"
          autoComplete="email"
          maxLength={180}
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
        {status.text && (
          <p className={`password-recovery__status password-recovery__status--${status.type}`} role="alert">
            {status.text}
          </p>
        )}
        <Button type="submit" disabled={sending}>
          {sending ? 'Enviando…' : 'Enviar link'}
        </Button>
      </form>
      <Link to="/login">Voltar para entrar</Link>
    </main>
  );
}
