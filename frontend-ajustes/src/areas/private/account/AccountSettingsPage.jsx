import { useState } from 'react';
import Button from '@/shared/components/Button/Button';
import { useAuth } from '@/shared/auth/AuthContext';
import { changePassword, updateProfile } from '@/shared/auth/authService';
import { toUserError } from '@/shared/errors/HttpError';
import { usePageTitle } from '@/shared/hooks/usePageTitle';
import './AccountSettingsPage.css';

/**
 * "Meus dados": cada pessoa edita a PRÓPRIA conta. É a MESMA tela para o administrador
 * (em /admin/conta) e para o cliente (em /conta/dados): a API decide quem é a pessoa
 * pelo cookie de login, então ninguém consegue editar a conta de outro.
 *
 * Dois formulários separados, cada um com a sua mensagem de sucesso e de erro:
 *   1. Dados: nome e e-mail. Trocar o e-mail exige a senha atual.
 *   2. Senha: senha atual + nova senha (digitada duas vezes).
 */
export default function AccountSettingsPage() {
  usePageTitle('Meus dados');
  return (
    <div className="account">
      <h1>Meus dados</h1>
      <ProfileForm />
      <PasswordForm />
    </div>
  );
}

function ProfileForm() {
  const { user, updateUser } = useAuth();
  const [name, setName] = useState(user?.name ?? '');
  const [email, setEmail] = useState(user?.email ?? '');
  const [currentPassword, setCurrentPassword] = useState('');
  const [status, setStatus] = useState({ type: '', text: '' }); // type: 'ok' | 'error'
  const [saving, setSaving] = useState(false);

  const emailChanged = email.trim().toLowerCase() !== (user?.email ?? '').toLowerCase();
  const nameChanged = name.trim() !== (user?.name ?? '');

  async function handleSubmit(e) {
    e.preventDefault();
    setStatus({ type: '', text: '' });
    if (!nameChanged && !emailChanged) {
      setStatus({ type: 'error', text: 'Você não alterou nada.' });
      return;
    }
    setSaving(true);
    try {
      // Só envia o que mudou. A senha atual só vai junto se o e-mail mudou.
      const updated = await updateProfile({
        ...(nameChanged && { name }),
        ...(emailChanged && { email, currentPassword }),
      });
      updateUser(updated); // o nome no topo da tela muda na hora
      setName(updated.name);
      setEmail(updated.email);
      setCurrentPassword('');
      setStatus({ type: 'ok', text: 'Dados salvos.' });
    } catch (error) {
      setStatus({ type: 'error', text: toUserError(error).message });
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="account__card" onSubmit={handleSubmit}>
      <h2>Nome e e-mail</h2>
      <label>Nome
        <input value={name} onChange={(e) => setName(e.target.value)} maxLength={120} required autoComplete="name" />
      </label>
      <label>E-mail
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} maxLength={180} required autoComplete="email" />
      </label>
      {/* A senha atual só aparece quando o e-mail foi alterado */}
      {emailChanged && (
        <label>Senha atual (para confirmar a troca de e-mail)
          <input type="password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} required autoComplete="current-password" />
        </label>
      )}
      <Status status={status} />
      <div className="account__actions">
        <Button type="submit" disabled={saving}>{saving ? 'Salvando…' : 'Salvar dados'}</Button>
      </div>
    </form>
  );
}

function PasswordForm() {
  const [fields, setFields] = useState({ currentPassword: '', newPassword: '', confirm: '' });
  const [status, setStatus] = useState({ type: '', text: '' });
  const [saving, setSaving] = useState(false);

  const change = (e) => setFields((f) => ({ ...f, [e.target.name]: e.target.value }));

  async function handleSubmit(e) {
    e.preventDefault();
    setStatus({ type: '', text: '' });
    // Conferências simples aqui, para não gastar uma chamada à API à toa (a API confere de novo)
    if (fields.newPassword.length < 6) {
      setStatus({ type: 'error', text: 'A nova senha precisa ter pelo menos 6 caracteres.' });
      return;
    }
    if (fields.newPassword !== fields.confirm) {
      setStatus({ type: 'error', text: 'A confirmação não é igual à nova senha.' });
      return;
    }
    setSaving(true);
    try {
      await changePassword({ currentPassword: fields.currentPassword, newPassword: fields.newPassword });
      setFields({ currentPassword: '', newPassword: '', confirm: '' });
      setStatus({ type: 'ok', text: 'Senha alterada.' });
    } catch (error) {
      setStatus({ type: 'error', text: toUserError(error).message });
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="account__card" onSubmit={handleSubmit}>
      <h2>Trocar senha</h2>
      <label>Senha atual
        <input type="password" name="currentPassword" value={fields.currentPassword} onChange={change} required autoComplete="current-password" />
      </label>
      <label>Nova senha (mínimo 6 caracteres)
        <input type="password" name="newPassword" value={fields.newPassword} onChange={change} required autoComplete="new-password" />
      </label>
      <label>Repita a nova senha
        <input type="password" name="confirm" value={fields.confirm} onChange={change} required autoComplete="new-password" />
      </label>
      <Status status={status} />
      <div className="account__actions">
        <Button type="submit" disabled={saving}>{saving ? 'Salvando…' : 'Trocar senha'}</Button>
      </div>
    </form>
  );
}

/** Mensagem de sucesso (verde) ou de erro (vermelha). role=alert: leitores de tela leem na hora. */
function Status({ status }) {
  if (!status.text) return null;
  return <p className={`account__status account__status--${status.type}`} role="alert">{status.text}</p>;
}
