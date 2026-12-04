import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import Button from '@/shared/components/Button/Button';
import { resetPassword } from '@/shared/auth/authService';
import { toUserError } from '@/shared/errors/HttpError';
import { usePageTitle } from '@/shared/hooks/usePageTitle';
import './PasswordRecoveryPage.css';

export default function ResetPasswordPage() {
  usePageTitle('Redefinir senha');
  const { hash } = useLocation();
  const token = new URLSearchParams(hash.slice(1)).get('token') || '';
  const [senha, setSenha] = useState('');
  const [confirmacao, setConfirmacao] = useState('');
  const [status, setStatus] = useState({ type: '', text: '' });
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setStatus({ type: '', text: '' });
    if (!token) {
      setStatus({ type: 'error', text: 'O link está incompleto ou inválido.' });
      return;
    }
    if (new TextEncoder().encode(senha).length > 72) {
      setStatus({ type: 'error', text: 'A senha pode ter no máximo 72 bytes.' });
      return;
    }
    if (senha !== confirmacao) {
      setStatus({ type: 'error', text: 'A confirmação não é igual à nova senha.' });
      return;
    }

    setSaving(true);
    try {
      await resetPassword({ token, newPassword: senha });
      setSenha('');
      setConfirmacao('');
      setStatus({ type: 'ok', text: 'Senha redefinida. Você já pode entrar.' });
    } catch (error) {
      setStatus({ type: 'error', text: toUserError(error).message });
    } finally {
      setSaving(false);
    }
  }

  return (
    <main className="password-recovery">
      <h1>Redefinir senha</h1>
      <p>Escolha uma nova senha para sua conta.</p>
      <form className="password-recovery__card" onSubmit={handleSubmit}>
        <label htmlFor="new-password">Nova senha (mínimo 6 caracteres)</label>
        <input
          id="new-password"
          type="password"
          autoComplete="new-password"
          minLength={6}
          required
          value={senha}
          onChange={(event) => setSenha(event.target.value)}
        />
        <label htmlFor="confirm-password">Repita a nova senha</label>
        <input
          id="confirm-password"
          type="password"
          autoComplete="new-password"
          minLength={6}
          required
          value={confirmacao}
          onChange={(event) => setConfirmacao(event.target.value)}
        />
        {status.text && (
          <p className={`password-recovery__status password-recovery__status--${status.type}`} role="alert">
            {status.text}
          </p>
        )}
        <Button type="submit" disabled={saving}>
          {saving ? 'Salvando…' : 'Redefinir senha'}
        </Button>
      </form>
      <Link to="/login">Voltar para entrar</Link>
    </main>
  );
}
