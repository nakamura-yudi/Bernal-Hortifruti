import { useMutation, useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  cargasAPI,
  companiesAPI,
  embalagensAPI,
  freightRatesAPI,
  freteImportAPI,
  producerProductPricesAPI,
  produtoresAPI,
  produtosAPI,
  servicesAPI,
  type ImportacaoPdfConfirmar,
} from '@/lib/api';

export type Cadastro = {
  id: number;
  name?: string;
  nome?: string;
  tipo?: string;
  trade_name?: string | null;
  unit_price?: number | string | null;
  uses_own_packaging?: boolean;
};
type PrecoProdutor = { producer_id: number; product_id: number; unit_price: number | string };
type TarifaPadrao = { product_id: number; rate_per_unit: number | string };
export type Servico = { id: number; name: string; unit_price: number | string; is_active: boolean };
export type CargaResumo = { id: number; load_date: string; status?: string | null };

const asList = <T,>(data: unknown): T[] =>
  Array.isArray(data) ? data : ((data as { items?: T[] })?.items ?? []);

// Cadastros usados para vincular os nomes do PDF; só carregam com o diálogo aberto.
export const useCadastrosImportacao = (enabled: boolean) => {
  const options = { enabled };
  const cargas = useQuery({ queryKey: ['cargas'], queryFn: cargasAPI.list, ...options });
  const firmas = useQuery({ queryKey: ['firmas'], queryFn: companiesAPI.list, ...options });
  const produtores = useQuery({
    queryKey: ['produtores'],
    queryFn: produtoresAPI.list,
    ...options,
  });
  const produtos = useQuery({ queryKey: ['produtos'], queryFn: produtosAPI.list, ...options });
  const embalagens = useQuery({
    queryKey: ['embalagens'],
    queryFn: embalagensAPI.list,
    ...options,
  });
  const precosProdutor = useQuery({
    queryKey: ['producer-product-prices'],
    queryFn: () => producerProductPricesAPI.list(),
    ...options,
  });
  const tarifasPadrao = useQuery({ queryKey: ['freight-service-rates'], queryFn: freightRatesAPI.list, ...options });
  const servicos = useQuery({ queryKey: ['services'], queryFn: servicesAPI.list, ...options });
  return {
    // Sem price:view as listas de preço retornam 403: o diálogo só deixa de exibir os valores.
    precosDisponiveis: precosProdutor.isSuccess && tarifasPadrao.isSuccess,
    precosProdutor: asList<PrecoProdutor>(precosProdutor.data),
    tarifasPadrao: asList<TarifaPadrao>(tarifasPadrao.data),
    cargas: asList<CargaResumo>(cargas.data),
    firmas: asList<Cadastro>(firmas.data),
    produtores: asList<Cadastro>(produtores.data),
    produtos: asList<Cadastro>(produtos.data),
    embalagens: asList<Cadastro>(embalagens.data),
    // Sem service:view a lista retorna 403: aí não dá para marcar emissão de nota.
    servicos: asList<Servico>(servicos.data).filter((servico) => servico.is_active),
    servicosDisponiveis: servicos.isSuccess,
  };
};

// Mostra o motivo real da falha (status HTTP, validação ou sem conexão) em vez de uma mensagem genérica.
export const describeApiError = (error: unknown, fallback: string) => {
  const { response, message, config } = error as {
    message?: string;
    config?: { baseURL?: string; url?: string };
    response?: { status?: number; data?: { detail?: unknown } };
  };
  if (!response) return `${fallback}: sem resposta do servidor${message ? ` (${message})` : ''}`;
  const { detail } = response.data ?? {};
  if (typeof detail === 'string' && detail) return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return `${fallback}: ${detail.map((item) => (item as { msg?: string })?.msg ?? String(item)).join('; ')}`;
  }
  // Em 404 a URL chamada mostra na hora se o frontend está apontando para o backend errado.
  const url = response.status === 404 && config ? ` em ${config.baseURL ?? ''}${config.url ?? ''}` : '';
  return `${fallback} (HTTP ${response.status ?? '?'}${url})`;
};

export const useAnalisarPdfDescarga = () =>
  useMutation({
    mutationFn: freteImportAPI.analisar,
    onError: (error) => toast.error(describeApiError(error, 'Não foi possível ler o PDF')),
  });

export const useImportarPdfDescarga = () =>
  useMutation({
    mutationFn: (payload: ImportacaoPdfConfirmar) => freteImportAPI.importar(payload),
    onSuccess: (result) => toast.success(`${result.fretes_criados} fretes importados`),
    onError: (error) => toast.error(describeApiError(error, 'Erro ao importar fretes')),
  });
