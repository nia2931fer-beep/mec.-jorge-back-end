import { useState } from 'react';
import Button from '@/shared/components/Button/Button';
import { toUserError } from '@/shared/errors/HttpError';
import { ICON_OPTIONS, iconFor } from '@/areas/public/services/serviceIcons';
import { createService, updateService } from '../adminServicesService';
import './ServiceForm.css';

/**
 * Formulário de criar e de editar serviço (uma única chamada à API, sem foto).
 * @param {object} service - {} para novo, ou o serviço a editar.
 * @param {() => void} onSaved - Chamado quando deu certo.
 * @param {() => void} onCancel - Fecha o formulário.
 */
export default function ServiceForm({ service, onSaved, onCancel }) {
  const isEditing = Boolean(service.id);
  const [fields, setFields] = useState({
    title: service.title ?? '',
    description: service.description ?? '',
    details: service.details ?? '',
    icon: service.icon ?? 'wrench',
  });
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const change = (e) => setFields((f) => ({ ...f, [e.target.name]: e.target.value }));
  const Icon = iconFor(fields.icon); // pré-visualização do ícone escolhido

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setSaving(true);
    try {
      await (isEditing ? updateService(service.id, fields) : createService(fields));
      onSaved();
    } catch (err) {
      setError(toUserError(err).message); // mensagem em português da API (ex.: "Escolha um ícone da lista.")
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="service-form" onSubmit={handleSubmit}>
      <h2>{isEditing ? 'Editar serviço' : 'Novo serviço'}</h2>

      <label>Título
        <input name="title" value={fields.title} onChange={change} maxLength={120} required />
      </label>
      <label>Descrição curta (aparece no card)
        <input name="description" value={fields.description} onChange={change} maxLength={500} />
      </label>
      <label>Como o serviço é feito (aparece em "Saiba mais")
        <textarea name="details" value={fields.details} onChange={change} maxLength={4000} rows={8} />
        <small className="service-form__hint">{fields.details.length}/4000. Uma linha em branco separa os parágrafos.</small>
      </label>
      <label>Ícone
        <span className="service-form__icon-row">
          <span className="service-form__preview"><Icon size={22} aria-hidden="true" /></span>
          <select name="icon" value={fields.icon} onChange={change}>
            {ICON_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
          </select>
        </span>
      </label>

      {error && <p className="service-form__error" role="alert">{error}</p>}

      <div className="service-form__actions">
        <Button type="submit" disabled={saving}>{saving ? 'Salvando…' : 'Salvar'}</Button>
        <Button variant="ghost" onClick={onCancel} disabled={saving}>Cancelar</Button>
      </div>
    </form>
  );
}
