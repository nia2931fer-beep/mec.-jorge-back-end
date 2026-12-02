import { useState } from 'react';
import Button from '@/shared/components/Button/Button';
import { toUserError } from '@/shared/errors/HttpError';
import { createProduct, updateProduct, uploadProductImage } from '../adminProductsService';
import './ProductForm.css';

const TIPOS_DE_FOTO = 'image/jpeg,image/png,image/webp';

/**
 * Formulário de criar e de editar produto, com envio de foto.
 *
 * FLUXO AO SALVAR UM PRODUTO NOVO (são duas chamadas):
 *   1. createProduct(dados)           -> devolve o produto com o id
 *   2. uploadProductImage(id, foto)   -> só se o admin escolheu uma foto
 * Se o passo 2 falhar, o produto JÁ EXISTE (sem foto). Por isso guardamos o id
 * em `savedId`: o formulário avisa e o botão passa a tentar SÓ a foto de novo,
 * em vez de cadastrar o produto duas vezes.
 *
 * @param {object} product - {} para novo, ou o produto a editar.
 * @param {string[]} [categories] - Categorias já usadas (sugestões: é assim que o admin "cria filtros").
 * @param {string[]} [brands] - Marcas já usadas (sugestões).
 * @param {() => void} onSaved - Chamado quando tudo deu certo.
 * @param {() => void} onCancel - Fecha o formulário.
 */
export default function ProductForm({ product, categories = [], brands = [], onSaved, onCancel }) {
  const isEditing = Boolean(product.id);
  const [fields, setFields] = useState({
    name: product.name ?? '',
    brand: product.brand ?? '',
    category: product.category ?? '',
    description: product.description ?? '',
  });
  const [file, setFile] = useState(null);
  const [savedId, setSavedId] = useState(product.id ?? null); // id do produto, assim que ele existir
  const [dataSaved, setDataSaved] = useState(false); // os dados já foram gravados nesta sessão?
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const change = (e) => setFields((f) => ({ ...f, [e.target.name]: e.target.value }));

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setSaving(true);
    // Variável local (e não só o estado): o `catch` abaixo precisa saber se o passo 1
    // já deu certo, e o estado só se atualiza na próxima renderização.
    let dataOk = dataSaved;
    try {
      let id = savedId;
      if (!dataOk) {
        // Passo 1: dados. Marca e descrição vazias a API completa/aceita sozinha.
        const saved = isEditing ? await updateProduct(id, fields) : await createProduct(fields);
        id = saved.id;
        setSavedId(id);
        setDataSaved(true);
        dataOk = true;
      }
      // Passo 2: foto (opcional)
      if (file) await uploadProductImage(id, file);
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
    <form className="product-form" onSubmit={handleSubmit}>
      <h2>{isEditing ? 'Editar produto' : 'Novo produto'}</h2>

      <label>Nome
        <input name="name" value={fields.name} onChange={change} maxLength={120} required disabled={dataSaved} />
      </label>
      <label>Marca
        {/* list= liga o campo à <datalist> abaixo: sugere as marcas existentes, mas aceita uma nova */}
        <input name="brand" value={fields.brand} onChange={change} maxLength={60} placeholder="A definir" list="sugestoes-de-marca" disabled={dataSaved} />
        <datalist id="sugestoes-de-marca">{brands.map((b) => <option key={b} value={b} />)}</datalist>
      </label>
      <label>Categoria
        <input name="category" value={fields.category} onChange={change} maxLength={60} required list="sugestoes-de-categoria" disabled={dataSaved} />
        <datalist id="sugestoes-de-categoria">{categories.map((c) => <option key={c} value={c} />)}</datalist>
        <small className="product-form__hint">
          Escolha uma categoria da lista ou digite uma nova: ela vira um filtro no site assim que o produto for salvo.
        </small>
      </label>
      <label>Descrição
        <textarea name="description" value={fields.description} onChange={change} maxLength={500} rows={3} disabled={dataSaved} />
      </label>
      <label>Foto (JPG, PNG ou WebP, até 2 MB)
        <input type="file" accept={TIPOS_DE_FOTO} onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      </label>

      {error && <p className="product-form__error" role="alert">{error}</p>}

      <div className="product-form__actions">
        <Button type="submit" disabled={saving}>{saving ? 'Salvando…' : 'Salvar'}</Button>
        <Button variant="ghost" onClick={onCancel} disabled={saving}>Cancelar</Button>
      </div>
    </form>
  );
}
