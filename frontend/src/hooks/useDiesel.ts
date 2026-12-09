import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  dieselAPI,
  type DieselEntryInput,
  type DieselFuelingInput,
  type DieselTankInput,
} from '@/lib/api';

const keys = {
  all: ['diesel'] as const,
  tanks: ['diesel', 'tanks'] as const,
  entries: ['diesel', 'entries'] as const,
  fuelings: ['diesel', 'fuelings'] as const,
  consumption: (start?: string, end?: string) => ['diesel', 'consumption', start ?? '', end ?? ''] as const,
};

export const apiErrorMessage = (error: unknown, fallback: string) =>
  (error as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail?.toString() || fallback;

export const useDieselTanks = () => useQuery({ queryKey: keys.tanks, queryFn: dieselAPI.listTanks });
export const useDieselEntries = () => useQuery({ queryKey: keys.entries, queryFn: dieselAPI.listEntries });
export const useDieselFuelings = () => useQuery({ queryKey: keys.fuelings, queryFn: dieselAPI.listFuelings });
export const useVehicleConsumption = (start?: string, end?: string) =>
  useQuery({
    queryKey: keys.consumption(start, end),
    queryFn: () => dieselAPI.consumption({ start: start || undefined, end: end || undefined }),
  });

// Any movement changes tank balances and consumption, so every diesel query is refreshed.
const useDieselMutation = <TArgs,>(
  mutationFn: (args: TArgs) => Promise<unknown>,
  successMessage: string,
  errorMessage: string,
) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: () => {
      toast.success(successMessage);
      queryClient.invalidateQueries({ queryKey: keys.all });
    },
    onError: (error) => toast.error(apiErrorMessage(error, errorMessage)),
  });
};

export const useSaveDieselTank = () =>
  useDieselMutation(
    ({ id, data }: { id?: number; data: DieselTankInput }) =>
      id ? dieselAPI.updateTank(id, data) : dieselAPI.createTank(data),
    'Tanque salvo com sucesso',
    'Erro ao salvar tanque',
  );

export const useDeleteDieselTank = () =>
  useDieselMutation(dieselAPI.deleteTank, 'Tanque excluído', 'Erro ao excluir tanque');

export const useSaveDieselEntry = () =>
  useDieselMutation(
    ({ id, data }: { id?: number; data: DieselEntryInput }) =>
      id ? dieselAPI.updateEntry(id, data) : dieselAPI.createEntry(data),
    'Entrada salva com sucesso',
    'Erro ao salvar entrada',
  );

export const useDeleteDieselEntry = () =>
  useDieselMutation(dieselAPI.deleteEntry, 'Entrada excluída', 'Erro ao excluir entrada');

export const useSaveDieselFueling = () =>
  useDieselMutation(
    ({ id, data }: { id?: number; data: DieselFuelingInput }) =>
      id ? dieselAPI.updateFueling(id, data) : dieselAPI.createFueling(data),
    'Abastecimento salvo com sucesso',
    'Erro ao salvar abastecimento',
  );

export const useDeleteDieselFueling = () =>
  useDieselMutation(dieselAPI.deleteFueling, 'Abastecimento excluído', 'Erro ao excluir abastecimento');
