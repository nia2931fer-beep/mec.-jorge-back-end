import { Link, useParams } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import Button from '@/shared/components/Button/Button';
import ErrorPage from '@/shared/errors/ErrorPage/ErrorPage';
import ErrorState from '@/shared/errors/ErrorState/ErrorState';
import { usePageTitle } from '@/shared/hooks/usePageTitle';
import { getWhatsAppLink } from '@/shared/utils/whatsapp';
import { iconFor } from '../serviceIcons';
import { useService } from '../useServices';
import './ServiceDetailPage.css';

/**
 * Tela "Saiba mais" de um serviço (pública, rota /servicos/:id):
 * título, descrição curta e "como o serviço é feito", com botões de orçamento e WhatsApp.
 * Estados: carregando · 404 (inexistente ou escondido) · outro erro com "Tentar novamente" · sucesso.
 */
export default function ServiceDetailPage() {
  const { id } = useParams();
  const { status, service, error, retry } = useService(id);
  usePageTitle(service?.title ?? 'Serviço');

  if (status === 'error' && error?.status === 404) {
    return (
      <ErrorPage
        code={404}
        title="Serviço não encontrado"
        message={error.message}
        actions={[
          { label: 'Ver todos os serviços', to: '/servicos' },
          { label: 'Voltar ao início', to: '/', variant: 'outline' },
        ]}
      />
    );
  }

  return (
    <div className="service-detail fill">
      <section className="container service-detail__inner">
        <Link to="/servicos" className="service-detail__back">
          <ArrowLeft size={18} aria-hidden="true" /> Voltar aos serviços
        </Link>

        {status === 'loading' && <div className="service-detail__skeleton" aria-busy="true" aria-label="Carregando serviço" />}
        {status === 'error' && <ErrorState tone="light" status={error?.status} message={error?.message} onRetry={retry} />}
        {status === 'success' && <ServiceDetail service={service} />}
      </section>
    </div>
  );
}

function ServiceDetail({ service }) {
  const { title, description, details, icon } = service;
  const Icon = iconFor(icon);
  const whatsapp = getWhatsAppLink(`Olá! Gostaria de saber mais sobre o serviço: ${title}.`);

  return (
    <article className="service-detail__card">
      <span className="service-detail__icon"><Icon size={32} aria-hidden="true" /></span>
      <h1>{title}</h1>
      <p className="service-detail__lead">{description}</p>

      <h2>Como é feito</h2>
      {/* whiteSpace pre-line (no CSS): as quebras de linha que o admin digitou viram parágrafos */}
      <p className="service-detail__text">{details || 'Em breve teremos mais detalhes sobre este serviço.'}</p>

      <div className="service-detail__actions">
        <Button to={`/contato?servico=${encodeURIComponent(title)}`}>Pedir orçamento</Button>
        <Button href={whatsapp} variant="whatsapp">Chamar no WhatsApp</Button>
      </div>
    </article>
  );
}
