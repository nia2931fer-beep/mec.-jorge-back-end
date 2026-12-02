/**
 * Tipos de novidade. Os valores (value) precisam ser EXATAMENTE os de TIPOS_PERMITIDOS
 * no back-end (app/models/novidade.py). Para um tipo novo, acrescente aqui E lá.
 */
export const NEWS_KINDS = [
  { value: 'lancamento', label: 'Lançamento' },
  { value: 'novidade', label: 'Novidade' },
  { value: 'promocao', label: 'Promoção' },
  { value: 'aviso', label: 'Aviso' },
];

/** Nome legível do tipo; tipo desconhecido aparece como veio (nunca quebra a tela). */
export const kindLabel = (value) => NEWS_KINDS.find((k) => k.value === value)?.label ?? value;

/** Data/hora da API (UTC) -> texto no horário de São Paulo, ex.: "01/12/2026 18:30". */
export function formatDateTime(iso) {
  if (!iso) return '';
  return new Date(iso).toLocaleString('pt-BR', {
    day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit',
    timeZone: 'America/Sao_Paulo',
  });
}
