import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ImageOff } from 'lucide-react';
import Button from '@/shared/components/Button/Button';
import './ProductCard.css';

/**
 * Card de um produto.
 *  - "VER MAIS" (e também a foto e o nome) abre a página do produto: /produtos/:id.
 *    O WhatsApp com a pergunta pronta agora fica na página de detalhe.
 *  - Se a imagem falhar (arquivo ausente, link quebrado), mostra um quadro com ícone em vez de
 *    o "ícone de imagem quebrada" do navegador.
 * @param {{id: number, name: string, brand: string, description: string, image: string}} product
 */
export default function ProductCard({ product }) {
  const { id, name, description, image } = product;
  const [imageFailed, setImageFailed] = useState(!image);
  const to = `/produtos/${id}`;

  return (
    <article className="product-card">
      {/* tabIndex=-1 e aria-hidden: a foto também é clicável, mas o teclado e o leitor de tela
          usam só o link do nome e o botão, para não repetir o mesmo destino três vezes. */}
      <Link to={to} className="product-card__media" tabIndex={-1} aria-hidden="true">
        {imageFailed
          ? <span className="product-card__fallback" role="img" aria-label={`Sem foto de ${name}`}><ImageOff size={30} /></span>
          : <img src={image} alt="" loading="lazy" width="121" height="121" onError={() => setImageFailed(true)} />}
      </Link>
      <div className="product-card__body">
        <h3><Link to={to}>{name}</Link></h3>
        <p>{description}</p>
        <Button to={to} className="product-card__btn">Ver mais</Button>
      </div>
    </article>
  );
}
