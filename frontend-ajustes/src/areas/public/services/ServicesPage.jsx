import PageTitle from '@/shared/components/PageTitle/PageTitle';
import ErrorState from '@/shared/errors/ErrorState/ErrorState';
import ServiceCard from './ServiceCard/ServiceCard';
import { useServices } from './useServices';
import { usePageTitle } from '@/shared/hooks/usePageTitle';
import './ServicesPage.css';

/**
 * Página "Serviços" (pública): título + grade com um ServiceCard por serviço.
 * Os serviços vêm da API (GET /services); sem API, de services.data.js.
 */
export default function ServicesPage() {
  usePageTitle('Serviços');
  const { status, services, error, retry } = useServices();

  return (
    <section className="services container fill">
      <PageTitle title="Nossos serviços" subtitle="Soluções para manter seu veículo em boas condições." />

      {status === 'loading' && <p className="services__info" aria-busy="true">Carregando serviços…</p>}
      {status === 'error' && <ErrorState status={error.status} message={error.message} onRetry={retry} />}
      {status === 'success' && services.length === 0 && (
        <p className="services__info">Nenhum serviço disponível no momento. Fale com a gente pelo WhatsApp!</p>
      )}
      {status === 'success' && services.length > 0 && (
        <div className="card-grid services__grid">
          {services.map((service) => <ServiceCard key={service.id} service={service} />)}
        </div>
      )}
    </section>
  );
}
