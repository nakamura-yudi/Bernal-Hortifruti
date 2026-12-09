import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import { Button } from '@/components/ui/button';
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import { Switch } from '@/components/ui/switch';
import { Textarea } from '@/components/ui/textarea';
import { useSaveDieselTank } from '@/hooks/useDiesel';
import type { DieselTank } from '@/lib/api';

const schema = z.object({
  name: z.string().trim().min(1, 'Informe o nome'),
  capacity_liters: z.coerce.number().positive('Capacidade deve ser maior que zero'),
  is_active: z.boolean(),
  notes: z.string().optional(),
});

type Values = z.infer<typeof schema>;

interface Props {
  tank?: DieselTank;
  onDone: () => void;
}

export default function DieselTankForm({ tank, onDone }: Props) {
  const save = useSaveDieselTank();
  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: {
      name: tank?.name ?? '',
      capacity_liters: tank?.capacity_liters ?? 0,
      is_active: tank?.is_active ?? true,
      notes: tank?.notes ?? '',
    },
  });

  const onSubmit = async (values: Values) => {
    try {
      await save.mutateAsync({
        id: tank?.id,
        data: {
          name: values.name,
          capacity_liters: values.capacity_liters,
          is_active: values.is_active,
          notes: values.notes || null,
        },
      });
      onDone();
    } catch {
      // useDieselMutation already shows the error toast; keep the dialog open for correction.
    }
  };

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        <FormField
          control={form.control}
          name="name"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Nome *</FormLabel>
              <FormControl>
                <Input placeholder="Ex: Tanque do pátio" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="capacity_liters"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Capacidade (litros) *</FormLabel>
              <FormControl>
                <Input type="number" min="0" step="0.01" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="is_active"
          render={({ field }) => (
            <FormItem>
              <FormControl>
                <label className="inline-flex h-10 items-center gap-3 rounded-md border px-3 text-sm font-semibold">
                  <span>Ativo</span>
                  <Switch checked={field.value} onCheckedChange={field.onChange} />
                </label>
              </FormControl>
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="notes"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Observações</FormLabel>
              <FormControl>
                <Textarea rows={2} {...field} />
              </FormControl>
            </FormItem>
          )}
        />
        <div className="flex justify-end gap-3">
          <Button type="button" variant="outline" onClick={onDone}>
            Cancelar
          </Button>
          <Button type="submit" disabled={save.isPending}>
            {save.isPending ? 'Salvando...' : 'Salvar'}
          </Button>
        </div>
      </form>
    </Form>
  );
}
