import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, ImageOff } from 'lucide-react';
import Button from '@/shared/components/Button/Button';
import ErrorPage from '@/shared/errors/ErrorPage/ErrorPage';
import ErrorState from '@/shared/errors/ErrorState/ErrorState';
import { usePageTitle } from '@/shared/hooks/usePageTitle';
import { getWhatsAppLink } from '@/shared/utils/whatsapp';
import { useProduct } from '../useProduct';
import './ProductDetailPage.css';

/**
 * Página de um produto (pública): foto, nome, marca, categoria e descrição.
 * Abre pelo "Ver mais" do ProductCard (rota /produtos/:id).
 * Cobre todos os estados para nunca ficar em branco:
 *  - carregando ... quadro animado
 *  - 404 .......... página "não encontrado" (produto inexistente ou escondido)
 *  - outro erro ... erro com o código (503, 504...) e botão "Tentar novamente"
 *  - sucesso ...... o produto, com botão para chamar no WhatsApp
 */
export default function ProductDetailPage() {
  const { id } = useParams();
  const { status, product, error, retry } = useProduct(id);
  usePageTitle(product?.name ?? 'Produto');

  if (status === 'error' && error?.status === 404) {
    return (
      <ErrorPage
        code={404}
        title="Produto não encontrado"
        message={error.message}
        actions={[
          { label: 'Ver todos os produtos', to: '/produtos' },
          { label: 'Voltar ao início', to: '/', variant: 'outline' },
        ]}
      />
    );
  }

  return (
    <div className="product-detail fill">
      <section className="container product-detail__inner">
        <Link to="/produtos" className="product-detail__back">
          <ArrowLeft size={18} aria-hidden="true" /> Voltar aos produtos
        </Link>

        {status === 'loading' && <div className="product-detail__skeleton" aria-busy="true" aria-label="Carregando produto" />}
        {status === 'error' && <ErrorState tone="light" status={error?.status} message={error?.message} onRetry={retry} />}
        {status === 'success' && <ProductDetail key={product.id} product={product} />}
      </section>
    </div>
  );
}

/** O conteúdo do produto. Separado para o estado da foto (se quebrou) valer por produto. */
function ProductDetail({ product }) {
  const { name, brand, category, description, image } = product;
  // Foto ausente ou link quebrado: mostra um quadro com ícone em vez do "ícone de imagem quebrada".
  const [imageFailed, setImageFailed] = useState(!image);
  const link = getWhatsAppLink(`Olá! Tenho interesse no produto: ${name} (${brand}). Poderia me passar mais informações?`);

  return (
    <article className="product-detail__card">
      <div className="product-detail__media">
        {imageFailed
          ? <span className="product-detail__fallback" role="img" aria-label={`Sem foto de ${name}`}><ImageOff size={48} /></span>
          : <img src={image} alt={name} onError={() => setImageFailed(true)} />}
      </div>

      <div className="product-detail__body">
        <p className="product-detail__category">{category}</p>
        <h1>{name}</h1>
        <p className="product-detail__brand"><strong>Marca:</strong> {brand}</p>
        <p className="product-detail__description">{description || 'Sem descrição por enquanto.'}</p>

        <div className="product-detail__actions">
          <Button href={link}>Chamar no WhatsApp</Button>
          <Button to="/produtos" variant="ghost">Ver outros produtos</Button>
        </div>

        {/* TODO: ajustar o texto final com o Jorge e a Liliam. */}
        <p className="product-detail__note">As melhores peças para o seu carro você encontra no Mecânico Jorge.</p>
      </div>
    </article>
  );
}
