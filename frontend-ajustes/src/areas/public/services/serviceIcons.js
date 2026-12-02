import {
  Wrench, Droplets, CircleDot, ScanSearch, Zap, ArrowDownUp,
  Settings, Gauge, Car, BatteryCharging,
} from 'lucide-react';

/**
 * Tabela "nome do ícone -> desenho".
 * A API guarda só o NOME (ex.: "droplets"); quem sabe o desenho é o front.
 * Os nomes precisam ser EXATAMENTE os de ICONES_PERMITIDOS no back-end
 * (app/models/servico_da_oficina.py). Para ter um ícone novo, acrescente aqui E lá.
 */
export const SERVICE_ICONS = {
  wrench: Wrench,
  droplets: Droplets,
  'circle-dot': CircleDot,
  'scan-search': ScanSearch,
  zap: Zap,
  'arrow-down-up': ArrowDownUp,
  settings: Settings,
  gauge: Gauge,
  car: Car,
  'battery-charging': BatteryCharging,
};

/** Opções do <select> do painel (valor guardado + nome que a pessoa lê). */
export const ICON_OPTIONS = [
  { value: 'wrench', label: 'Chave inglesa' },
  { value: 'droplets', label: 'Gotas (óleo)' },
  { value: 'circle-dot', label: 'Disco (freios)' },
  { value: 'scan-search', label: 'Lupa (diagnóstico)' },
  { value: 'zap', label: 'Raio (elétrica)' },
  { value: 'arrow-down-up', label: 'Setas (suspensão)' },
  { value: 'settings', label: 'Engrenagem' },
  { value: 'gauge', label: 'Medidor' },
  { value: 'car', label: 'Carro' },
  { value: 'battery-charging', label: 'Bateria' },
];

/** Devolve o componente do ícone; nome desconhecido cai na chave inglesa (nunca quebra a tela). */
export const iconFor = (name) => SERVICE_ICONS[name] ?? Wrench;
