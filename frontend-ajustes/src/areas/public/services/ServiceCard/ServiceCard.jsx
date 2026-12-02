import { Link } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import { iconFor } from '../serviceIcons';
import './ServiceCard.css';

/**
 * Card de um serviço da oficina.
 * "Saiba mais" abre a tela do serviço (/servicos/:id), com a explicação de como ele é feito.
 * @param {{id: number, title: string, description: string, icon: string}} service
 *   `icon` é o NOME do ícone (ex.: "droplets"); iconFor() troca pelo desenho.
 */
export default function ServiceCard({ service }) {
  const { id, title, description, icon } = service;
  const Icon = iconFor(icon);
  return (
    <article className="service-card">
      <span className="service-card__icon"><Icon size={24} aria-hidden="true" /></span>
      <div>
        <h3>{title}</h3>
        <p>{description}</p>
        <Link to={`/servicos/${id}`} className="service-card__link">
          Saiba mais <ArrowRight size={14} aria-hidden="true" />
        </Link>
      </div>
    </article>
  );
}
