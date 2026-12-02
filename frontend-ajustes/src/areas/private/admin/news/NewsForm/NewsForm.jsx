import { useState } from 'react';
import Button from '@/shared/components/Button/Button';
import { toUserError } from '@/shared/errors/HttpError';
import { NEWS_KINDS } from '@/shared/news/newsKinds';
import { createNews, updateNews, uploadNewsImage } from '../adminNewsService';
import './NewsForm.css';

const TIPOS_DE_FOTO = 'image/jpeg,image/png,image/webp';
const pad = (n) => String(n).padStart(2, '0');

/** ISO da API (UTC) -> texto do <input type="datetime-local"> no horário do navegador. */
function toInputValue(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

/** Texto do <input type="datetime-local"> (horário local) -> ISO em UTC para a API. */
const fromInputValue = (value) => new Date(value).toISOString();

/**
 * Formulário de criar e de editar novidade, com foto e data de publicação.
 *
 * FLUXO AO SALVAR (duas chamadas, como no formulário de produtos):
 *   1. createNews/updateNews(dados)  -> devolve a novidade com o id
 *   2. uploadNewsImage(id, foto)     -> só se o admin escolheu uma foto
 * Se o passo 2 falhar, a novidade JÁ EXISTE. Por isso lembramos que os dados foram
 * salvos (`dataSaved`): o botão passa a tentar SÓ a foto, sem cadastrar duas vezes.
 *
 * DATA DE PUBLICAÇÃO: vazia = publicar agora. Data futura = fica agendada (só o admin a vê até lá).
 */
export default function NewsForm({ item, onSaved, onCancel }) {
  const isEditing = Boolean(item.id);
  const [fields, setFields] = useState({
    title: item.title ?? '',
    kind: item.kind ?? 'novidade',
    summary: item.summary ?? '',
    body: item.body ?? '',
    publishedAt: toInputValue(item.publishedAt),
  });
  const [file, setFile] = useState(null);
  const [savedId, setSavedId] = useState(item.id ?? null);
  const [dataSaved, setDataSaved] = useState(false);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const change = (e) => setFields((f) => ({ ...f, [e.target.name]: e.target.value }));

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setSaving(true);
    let dataOk = dataSaved; // variável local: o catch precisa saber se o passo 1 já deu certo
    try {
      let id = savedId;
      if (!dataOk) {
        const { publishedAt, ...rest } = fields;
        // Só envia a data se foi preenchida: vazia = "agora" (novo) ou "não mexer" (edição).
        const payload = publishedAt ? { ...rest, publishedAt: fromInputValue(publishedAt) } : rest;
        const saved = isEditing ? await updateNews(id, payload) : await createNews(payload);
        id = saved.id;
        setSavedId(id);
        setDataSaved(true);
        dataOk = true;
      }
      if (file) await uploadNewsImage(id, file);
      onSaved();
    } catch (err) {
      const message = toUserError(err).message;
      setError(dataOk
        ? `Os dados foram salvos, mas a foto não: ${message} Escolha a foto de novo e clique em salvar.`
        : message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="news-form" onSubmit={handleSubmit}>
      <h2>{isEditing ? 'Editar novidade' : 'Nova novidade'}</h2>

      <label>Título
        <input name="title" value={fields.title} onChange={change} maxLength={120} required disabled={dataSaved} />
      </label>
      <label>Tipo
        <select name="kind" value={fields.kind} onChange={change} disabled={dataSaved}>
          {NEWS_KINDS.map((k) => <option key={k.value} value={k.value}>{k.label}</option>)}
        </select>
      </label>
      <label>Resumo (aparece na lista)
        <input name="summary" value={fields.summary} onChange={change} maxLength={300} disabled={dataSaved} />
      </label>
      <label>Texto completo
        <textarea name="body" value={fields.body} onChange={change} maxLength={5000} rows={7} disabled={dataSaved} />
        <small className="news-form__hint">{fields.body.length}/5000. Uma linha em branco separa os parágrafos.</small>
      </label>
      <label>Publicar em
        <input type="datetime-local" name="publishedAt" value={fields.publishedAt} onChange={change} disabled={dataSaved} />
        <small className="news-form__hint">
          Deixe em branco para publicar agora. Com uma data futura, a novidade fica agendada: os clientes só a veem a partir dela.
        </small>
      </label>
      <label>Foto (opcional · JPG, PNG ou WebP, até 2 MB)
        <input type="file" accept={TIPOS_DE_FOTO} onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      </label>

      {error && <p className="news-form__error" role="alert">{error}</p>}

      <div className="news-form__actions">
        <Button type="submit" disabled={saving}>{saving ? 'Salvando…' : 'Salvar'}</Button>
        <Button variant="ghost" onClick={onCancel} disabled={saving}>Cancelar</Button>
      </div>
    </form>
  );
}
