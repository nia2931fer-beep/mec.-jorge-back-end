import { useState } from 'react';
import { ImageOff } from 'lucide-react';
import Button from '@/shared/components/Button/Button';
import { formatDateTime, kindLabel } from '@/shared/news/newsKinds';
import './NewsCard.css';

/**
 * Uma novidade na lista: foto (ou ícone, se não tiver), etiqueta do tipo, data, título e resumo.
 * "Ler mais" abre o texto completo ali mesmo (sem trocar de página); "Mostrar menos" fecha.
 * @param {{id:number,title:string,summary:string,body:string,kind:string,image:string,publishedAt:string}} item
 */
export default function NewsCard({ item }) {
  const { title, summary, body, kind, image, publishedAt } = item;
  const [open, setOpen] = useState(false);
  const [imageFailed, setImageFailed] = useState(!image); // sem foto ou foto quebrada: mostra o ícone

  return (
    <article className="news-card">
      <div className="news-card__media">
        {imageFailed
          ? <span className="news-card__fallback" role="img" aria-label="Sem foto"><ImageOff size={32} /></span>
          : <img src={image} alt="" loading="lazy" onError={() => setImageFailed(true)} />}
      </div>
      <div className="news-card__body">
        <p className="news-card__meta">
          <span className={`news-card__badge news-card__badge--${kind}`}>{kindLabel(kind)}</span>
          <time dateTime={publishedAt}>{formatDateTime(publishedAt)}</time>
        </p>
        <h2>{title}</h2>
        {summary && <p className="news-card__summary">{summary}</p>}
        {open && <p className="news-card__text">{body || 'Sem texto completo por enquanto.'}</p>}
        <Button variant="ghost" onClick={() => setOpen((v) => !v)} aria-expanded={open}>
          {open ? 'Mostrar menos' : 'Ler mais'}
        </Button>
      </div>
    </article>
  );
}
