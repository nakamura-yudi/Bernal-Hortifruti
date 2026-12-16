import axios from 'axios';

declare global {
  interface Window {
    __APP_CONFIG__?: {
      API_BASE_URL?: string;
    };
  }
}

const isLocalDevHost =
  typeof window !== 'undefined' &&
  ['localhost', '127.0.0.1'].includes(window.location.hostname);

// public/env-config.js só é preenchido pelo entrypoint do container (nginx). No `vite` de
// desenvolvimento ele chega com o placeholder literal "${API_BASE_URL}", que não é uma URL.
const runtimeApiBaseUrl = window.__APP_CONFIG__?.API_BASE_URL;
const configuredApiBaseUrl =
  runtimeApiBaseUrl && !runtimeApiBaseUrl.includes('${') ? runtimeApiBaseUrl : undefined;

const API_BASE_URL =
  configuredApiBaseUrl ||
  import.meta.env.VITE_API_BASE_URL ||
  (isLocalDevHost ? 'http://localhost:8000/api/v1' : undefined) ||
  '/api/v1';

export const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
});

const refreshClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config as any;
    const requestUrl = String(originalRequest?.url ?? '');
    const isAuthEndpoint = requestUrl.includes('/auth/login') || requestUrl.includes('/auth/refresh') || requestUrl.includes('/auth/logout');

    if (error.response?.status === 401 && originalRequest && !originalRequest._retry && !isAuthEndpoint) {
      originalRequest._retry = true;
      try {
        await refreshClient.post('/auth/refresh', {});
        return api(originalRequest);
      } catch (_refreshError) {
        if (window.location.pathname !== '/login') {
          window.location.href = '/login';
        }
      }
    } else if (error.response?.status === 401 && !isAuthEndpoint && window.location.pathname !== '/login') {
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  login: async (credentials: { login: string; password: string }) => {
    const response = await api.post('/auth/login', credentials);
    return response.data;
  },

  me: async () => {
    const response = await api.get('/auth/me');
    return response.data;
  },
  
  logout: async () => {
    const response = await api.post('/auth/logout');
    return response.data;
  },

  changePassword: async (data: { current_password: string; new_password: string }) => {
    const response = await api.post('/auth/change-password', data);
    return response.data;
  },
};

// Users API
export const usersAPI = {
  list: async () => {
    const response = await api.get('/users');
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/users', data);
    return response.data;
  },

  update: async (id: number, data: any) => {
    const response = await api.put(`/users/${id}`, data);
    return response.data;
  },

  updatePermissions: async (id: number, permissionNames: string[]) => {
    const response = await api.put(`/users/${id}/permissions`, { permission_names: permissionNames });
    return response.data;
  },

  resetPassword: async (id: number, newPassword: string) => {
    const response = await api.post(`/users/${id}/reset-password`, { new_password: newPassword });
    return response.data;
  },

  delete: async (id: number) => {
    const response = await api.delete(`/users/${id}`);
    return response.data;
  },
};

// Roles API
export const rolesAPI = {
  list: async () => {
    const response = await api.get('/roles');
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/roles', data);
    return response.data;
  },

  update: async (id: number, data: any) => {
    const response = await api.put(`/roles/${id}`, data);
    return response.data;
  },

  delete: async (id: number) => {
    const response = await api.delete(`/roles/${id}`);
    return response.data;
  },
};

export const permissionsAPI = {
  list: async () => {
    const response = await api.get('/permissions');
    return response.data;
  },
};

// Produtores API
export const produtoresAPI = {
  list: async () => {
    const response = await api.get('/producers');
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/producers', data);
    return response.data;
  },

  update: async (id: number, data: any) => {
    const response = await api.put(`/producers/${id}`, data);
    return response.data;
  },

  delete: async (id: number) => {
    const response = await api.delete(`/producers/${id}`);
    return response.data;
  },
};

// Companies API
export const companiesAPI = {
  list: async () => {
    const response = await api.get('/companies');
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/companies', data);
    return response.data;
  },

  update: async (id: number, data: any) => {
    const response = await api.put(`/companies/${id}`, data);
    return response.data;
  },

  delete: async (id: number) => {
    const response = await api.delete(`/companies/${id}`);
    return response.data;
  },
};

// Producer product prices API
export const producerProductPricesAPI = {
  list: async (params?: { producer_id?: number; product_id?: number }) => {
    const response = await api.get('/producer-product-prices', { params });
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/producer-product-prices', data);
    return response.data;
  },

  update: async (id: number, data: any) => {
    const response = await api.put(`/producer-product-prices/${id}`, data);
    return response.data;
  },

  delete: async (id: number) => {
    const response = await api.delete(`/producer-product-prices/${id}`);
    return response.data;
  },
};

// Produtos API
export const produtosAPI = {
  list: async () => {
    const response = await api.get('/products');
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/products', data);
    return response.data;
  },

  update: async (id: number, data: any) => {
    const response = await api.put(`/products/${id}`, data);
    return response.data;
  },

  delete: async (id: number) => {
    const response = await api.delete(`/products/${id}`);
    return response.data;
  },

  listServices: async (id: number) => {
    const response = await api.get(`/products/${id}/services`);
    return response.data;
  },

  updateServices: async (id: number, serviceIds: number[]) => {
    const response = await api.put(`/products/${id}/services`, { service_ids: serviceIds });
    return response.data;
  },
};

// Freight service rates API
export const freightRatesAPI = {
  list: async () => {
    const response = await api.get('/freight-service-rates');
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/freight-service-rates', data);
    return response.data;
  },

  update: async (id: number, data: any) => {
    const response = await api.put(`/freight-service-rates/${id}`, data);
    return response.data;
  },

  delete: async (id: number) => {
    const response = await api.delete(`/freight-service-rates/${id}`);
    return response.data;
  },
};

// Services API
export const servicesAPI = {
  list: async () => {
    const response = await api.get('/services');
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/services', data);
    return response.data;
  },

  update: async (id: number, data: any) => {
    const response = await api.put(`/services/${id}`, data);
    return response.data;
  },

  delete: async (id: number) => {
    const response = await api.delete(`/services/${id}`);
    return response.data;
  },
};

// Embalagens API
export const embalagensAPI = {
  list: async () => {
    const response = await api.get('/package-types');
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/package-types', data);
    return response.data;
  },

  update: async (id: number, data: any) => {
    const response = await api.put(`/package-types/${id}`, data);
    return response.data;
  },

  delete: async (id: number) => {
    const response = await api.delete(`/package-types/${id}`);
    return response.data;
  },
};

// Envios de Embalagens API
export const packageDeliveriesAPI = {
  list: async () => {
    const response = await api.get('/package-deliveries');
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/package-deliveries', data);
    return response.data;
  },

  update: async (id: number, data: any) => {
    const response = await api.put(`/package-deliveries/${id}`, data);
    return response.data;
  },

  delete: async (id: number) => {
    await api.delete(`/package-deliveries/${id}`);
  },
};

// Estoque de Embalagens API
export const packageStockAPI = {
  list: async () => {
    const response = await api.get('/package-stock');
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/package-stock', data);
    return response.data;
  },
};

// Fretes API
export const fretesAPI = {
  list: async () => {
    const response = await api.get('/fretes');
    return response.data;
  },
  
  create: async (data: any) => {
    const response = await api.post('/fretes', data);
    return response.data;
  },
  
  update: async (id: number, data: any) => {
    const response = await api.put(`/fretes/${id}`, data);
    return response.data;
  },
  
  delete: async (id: number) => {
    const response = await api.delete(`/fretes/${id}`);
    return response.data;
  },
};

// Importação de fretes pelo PDF "Relatório de Descarga"
export type LinhaImportacaoPreview = {
  firma: string;
  produtor: string;
  produto: string;
  embalagem: string;
  quantidade: number;
  company_id: number | null;
  producer_id: number | null;
  product_id: number | null;
  package_type_id: number | null;
};

export type ImportacaoPdfPreview = {
  placa: string | null;
  motorista: string | null;
  data_carga: string | null;
  total: number | null;
  soma_linhas: number;
  total_confere: boolean;
  carga_sugerida_id: number | null;
  linhas: LinhaImportacaoPreview[];
};

export type ImportacaoPdfConfirmar = {
  carga_id: number;
  linhas: {
    company_id: number;
    producer_id: number;
    product_id: number;
    package_type_id: number | null;
    quantity: number;
  }[];
  // Serviço cobrado nos fretes (produtor + firma) que tiveram emissão de nota.
  servico_nota_id?: number | null;
  fretes_com_nota?: { producer_id: number; company_id: number }[];
};

export type ImportacaoPdfResultado = { fretes_criados: number; frete_ids: number[] };

export const freteImportAPI = {
  analisar: async (file: File): Promise<ImportacaoPdfPreview> => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post('/fretes/importacao-pdf/analisar', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  importar: async (data: ImportacaoPdfConfirmar): Promise<ImportacaoPdfResultado> =>
    (await api.post('/fretes/importacao-pdf', data)).data,
};

// Diesel API
export type DieselTank = {
  id: number;
  name: string;
  capacity_liters: number;
  is_active: boolean;
  notes: string | null;
  balance_liters: number;
  total_in_liters: number;
  total_out_liters: number;
  average_price: number | null;
};

export type DieselTankInput = Pick<DieselTank, 'name' | 'capacity_liters' | 'is_active' | 'notes'>;

export type DieselEntry = {
  id: number;
  tank_id: number;
  entry_date: string;
  liters: number;
  unit_price: number;
  supplier: string | null;
  invoice_number: string | null;
  notes: string | null;
};

export type DieselEntryInput = Omit<DieselEntry, 'id'>;

export type DieselFueling = {
  id: number;
  tank_id: number;
  veiculo_id: number;
  fueling_date: string;
  liters: number;
  odometer_km: number | null;
  driver_name: string | null;
  notes: string | null;
};

export type DieselFuelingInput = Omit<DieselFueling, 'id'>;

export type VehicleConsumption = {
  veiculo_id: number;
  total_liters: number;
  fuelings: number;
  km_traveled: number | null;
  km_per_liter: number | null;
};

export const dieselAPI = {
  listTanks: async (): Promise<DieselTank[]> => (await api.get('/tanques-diesel')).data,
  createTank: async (data: DieselTankInput): Promise<DieselTank> =>
    (await api.post('/tanques-diesel', data)).data,
  updateTank: async (id: number, data: DieselTankInput): Promise<DieselTank> =>
    (await api.put(`/tanques-diesel/${id}`, data)).data,
  deleteTank: async (id: number) => {
    await api.delete(`/tanques-diesel/${id}`);
  },

  listEntries: async (): Promise<DieselEntry[]> => (await api.get('/entradas-diesel')).data,
  createEntry: async (data: DieselEntryInput): Promise<DieselEntry> =>
    (await api.post('/entradas-diesel', data)).data,
  updateEntry: async (id: number, data: DieselEntryInput): Promise<DieselEntry> =>
    (await api.put(`/entradas-diesel/${id}`, data)).data,
  deleteEntry: async (id: number) => {
    await api.delete(`/entradas-diesel/${id}`);
  },

  listFuelings: async (): Promise<DieselFueling[]> => (await api.get('/abastecimentos')).data,
  createFueling: async (data: DieselFuelingInput): Promise<DieselFueling> =>
    (await api.post('/abastecimentos', data)).data,
  updateFueling: async (id: number, data: DieselFuelingInput): Promise<DieselFueling> =>
    (await api.put(`/abastecimentos/${id}`, data)).data,
  deleteFueling: async (id: number) => {
    await api.delete(`/abastecimentos/${id}`);
  },

  consumption: async (params?: { start?: string; end?: string }): Promise<VehicleConsumption[]> =>
    (await api.get('/abastecimentos/consumo', { params })).data,
};

// Veículos API
export const veiculosAPI = {
  list: async () => {
    const response = await api.get('/veiculos');
    return response.data;
  },
  
  create: async (data: any) => {
    const response = await api.post('/veiculos', data);
    return response.data;
  },
  
  update: async (id: string, data: any) => {
    const response = await api.put(`/veiculos/${id}`, data);
    return response.data;
  },
  
  delete: async (id: string) => {
    const response = await api.delete(`/veiculos/${id}`);
    return response.data;
  },
};

// Tipos de Manutenção API
export const tiposManutencaoAPI = {
  list: async () => {
    const response = await api.get('/tipos-manutencao');
    return response.data;
  },
  
  create: async (data: any) => {
    const response = await api.post('/tipos-manutencao', data);
    return response.data;
  },
  
  update: async (id: string, data: any) => {
    const response = await api.put(`/tipos-manutencao/${id}`, data);
    return response.data;
  },
  
  delete: async (id: string) => {
    const response = await api.delete(`/tipos-manutencao/${id}`);
    return response.data;
  },
};

// Caminhoes API
export const caminhoesAPI = {
  list: async () => {
    const response = await api.get('/caminhoes');
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/caminhoes', data);
    return response.data;
  },
};

// Cargas API
export const cargasAPI = {
  list: async () => {
    const response = await api.get('/cargas');
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/cargas', data);
    return response.data;
  },

  update: async (id: number, data: any) => {
    const response = await api.put(`/cargas/${id}`, data);
    return response.data;
  },

  updateStatus: async (id: number, status: string) => {
    const response = await api.patch(`/cargas/${id}/status`, { status });
    return response.data;
  },

  delete: async (id: number) => {
    const response = await api.delete(`/cargas/${id}`);
    return response.data;
  },
};

// Reports API
export const reportsAPI = {
  unloadingByCarga: async (cargaId: number) => {
    const response = await api.get(`/reports/unloading/${cargaId}`);
    return response.data;
  },
  paymentByCargas: async (cargaIds: number[]) => {
    const params = new URLSearchParams();
    cargaIds.forEach((id) => params.append('carga_ids', String(id)));
    const response = await api.get('/reports/payment', { params });
    return response.data;
  },
  history: async (limit = 50) => {
    const response = await api.get('/reports/history', { params: { limit } });
    return response.data;
  },
  historyById: async (reportId: number) => {
    const response = await api.get(`/reports/history/${reportId}`);
    return response.data;
  },
  deleteHistory: async (reportId: number) => {
    const response = await api.delete(`/reports/history/${reportId}`);
    return response.data;
  },
};

// Manutenções Realizadas API
export const manutencoesAPI = {
  list: async () => {
    const response = await api.get('/manutencoes');
    return response.data;
  },
  
  create: async (data: any) => {
    const response = await api.post('/manutencoes', data);
    return response.data;
  },
  
  update: async (id: string, data: any) => {
    const response = await api.put(`/manutencoes/${id}`, data);
    return response.data;
  },
  
  delete: async (id: string) => {
    const response = await api.delete(`/manutencoes/${id}`);
    return response.data;
  },
};

// Vendas de Embalagens API
export const vendasEmbalagensAPI = {
  list: async () => {
    const response = await api.get('/vendas-embalagens');
    return response.data;
  },
  
  create: async (data: any) => {
    const response = await api.post('/vendas-embalagens', data);
    return response.data;
  },
  
  update: async (id: string, data: any) => {
    const response = await api.put(`/vendas-embalagens/${id}`, data);
    return response.data;
  },
  
  delete: async (id: string) => {
    const response = await api.delete(`/vendas-embalagens/${id}`);
    return response.data;
  },
};

// Contas Firma API
export const contasFirmaAPI = {
  list: async (params?: { firma_id?: number; data_de?: string; data_ate?: string; status?: string }) => {
    const response = await api.get('/contas-firma', { params });
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/contas-firma', data);
    return response.data;
  },

  gerar: async (carga_id: number) => {
    const response = await api.post('/contas-firma/gerar', { carga_id });
    return response.data;
  },

  pagar: async (id: number, data_pagamento: string) => {
    const response = await api.patch(`/contas-firma/${id}/pagar`, { data_pagamento });
    return response.data;
  },

  delete: async (id: number) => {
    await api.delete(`/contas-firma/${id}`);
  },
};

// Pagamentos API
export const lotesAPI = {
  list: async () => {
    const response = await api.get('/lotes-pagamento');
    return response.data;
  },

  get: async (id: number) => {
    const response = await api.get(`/lotes-pagamento/${id}`);
    return response.data;
  },

  create: async (data: any) => {
    const response = await api.post('/lotes-pagamento', data);
    return response.data;
  },

  update: async (id: number, data: any) => {
    const response = await api.put(`/lotes-pagamento/${id}`, data);
    return response.data;
  },

  delete: async (id: number) => {
    await api.delete(`/lotes-pagamento/${id}`);
  },

  addItem: async (loteId: number, data: any) => {
    const response = await api.post(`/lotes-pagamento/${loteId}/itens`, data);
    return response.data;
  },

  updateItem: async (loteId: number, itemId: number, data: any) => {
    const response = await api.patch(`/lotes-pagamento/${loteId}/itens/${itemId}`, data);
    return response.data;
  },
};

// Audit API
export const auditAPI = {
  list: async (params?: {
    action?: string;
    resource_type?: string;
    user_email?: string;
    date_from?: string;
    date_to?: string;
    skip?: number;
    limit?: number;
  }) => {
    const response = await api.get('/audit', { params });
    return response.data as { items: any[]; total: number; skip: number; limit: number };
  },
};
