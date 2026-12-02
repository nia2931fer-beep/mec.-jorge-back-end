/**
 * Serviços LOCAIS: só são usados quando o site roda SEM API (sem VITE_API_URL).
 * Com a API, a lista vem de GET /services e quem edita é o administrador (/admin/servicos).
 * `icon` agora é o NOME do ícone (ver serviceIcons.js), não mais o componente.
 * Os textos de `details` são provisórios: o texto real vem do Jorge/Liliam.
 */
export const SERVICES = [
  { id: 1, title: 'Manutenção', description: 'Revisões e manutenção preventiva.', icon: 'wrench',
    details: 'Revisão geral do veículo: conferimos fluidos, correias, freios, suspensão e itens de segurança para evitar problemas antes que aconteçam.' },
  { id: 2, title: 'Troca de óleo', description: 'Óleo e filtros.', icon: 'droplets',
    details: 'Trocamos o óleo do motor e o filtro, conferindo o nível e o tipo de óleo indicado para o seu carro.' },
  { id: 3, title: 'Freios', description: 'Verificação e manutenção.', icon: 'circle-dot',
    details: 'Verificamos pastilhas, discos e fluido de freio e fazemos a troca quando necessário.' },
  { id: 4, title: 'Diagnóstico', description: 'Identificação de problemas.', icon: 'scan-search',
    details: 'Usamos scanner e testes para identificar a causa do problema antes de trocar qualquer peça.' },
  { id: 5, title: 'Elétrica', description: 'Sistema elétrico automotivo.', icon: 'zap',
    details: 'Bateria, alternador, motor de arranque, lâmpadas e fiação: testamos e consertamos o sistema elétrico.' },
  { id: 6, title: 'Suspensão', description: 'Amortecedores e componentes.', icon: 'arrow-down-up',
    details: 'Inspecionamos amortecedores, molas, buchas e pivôs, e trocamos o que estiver gasto.' },
];
