import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import { Button } from '@/components/ui/button';
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';
import { useSaveDieselEntry } from '@/hooks/useDiesel';
import type { DieselEntry, DieselTank } from '@/lib/api';
import { formatLiters, todayIso } from './format';

const schema = z.object({
  tank_id: z.string().min(1, 'Selecione o tanque'),
  entry_date: z.string().min(1, 'Informe a data'),
  liters: z.coerce.number().positive('Litros deve ser maior que zero'),
  unit_price: z.coerce.number().min(0, 'Preço inválido'),
  supplier: z.string().optional(),
  invoice_number: z.string().optional(),
  notes: z.string().optional(),
});

type Values = z.infer<typeof schema>;

interface Props {
  tanks: DieselTank[];
  entry?: DieselEntry;
  onDone: () => void;
}

export default function DieselEntryForm({ tanks, entry, onDone }: Props) {
  const save = useSaveDieselEntry();
  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: {
      tank_id: entry ? String(entry.tank_id) : tanks.length === 1 ? String(tanks[0].id) : '',
      entry_date: entry?.entry_date ?? todayIso(),
      liters: entry?.liters ?? 0,
      unit_price: entry?.unit_price ?? 0,
      supplier: entry?.supplier ?? '',
      invoice_number: entry?.invoice_number ?? '',
      notes: entry?.notes ?? '',
    },
  });

  const liters = Number(form.watch('liters') || 0);
  const unitPrice = Number(form.watch('unit_price') || 0);
  const selectedTank = tanks.find((tank) => String(tank.id) === form.watch('tank_id'));
  const freeSpace = selectedTank
    ? selectedTank.capacity_liters - selectedTank.balance_liters + (entry?.tank_id === selectedTank.id ? entry.liters : 0)
    : null;

  const onSubmit = async (values: Values) => {
    try {
      await save.mutateAsync({
        id: entry?.id,
        data: {
          tank_id: Number(values.tank_id),
          entry_date: values.entry_date,
          liters: values.liters,
          unit_price: values.unit_price,
          supplier: values.supplier || null,
          invoice_number: values.invoice_number || null,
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
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="tank_id"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Tanque *</FormLabel>
                <Select value={field.value} onValueChange={field.onChange}>
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Selecione" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {tanks.map((tank) => (
                      <SelectItem key={tank.id} value={String(tank.id)}>
                        {tank.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                {freeSpace !== null && (
                  <p className="text-xs text-muted-foreground">Espaço livre: {formatLiters(freeSpace)}</p>
                )}
                <FormMessage />
              </FormItem>
            )}
          />
          <FormField
            control={form.control}
            name="entry_date"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Data *</FormLabel>
                <FormControl>
                  <Input type="date" {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          <FormField
            control={form.control}
            name="liters"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Litros *</FormLabel>
                <FormControl>
                  <Input type="number" min="0" step="0.01" {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          <FormField
            control={form.control}
            name="unit_price"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Preço por litro (R$) *</FormLabel>
                <FormControl>
                  <Input type="number" min="0" step="0.0001" {...field} />
                </FormControl>
                <p className="text-xs text-muted-foreground">Total: R$ {(liters * unitPrice).toFixed(2)}</p>
                <FormMessage />
              </FormItem>
            )}
          />
          <FormField
            control={form.control}
            name="supplier"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Fornecedor</FormLabel>
                <FormControl>
                  <Input {...field} />
                </FormControl>
              </FormItem>
            )}
          />
          <FormField
            control={form.control}
            name="invoice_number"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Nota fiscal</FormLabel>
                <FormControl>
                  <Input {...field} />
                </FormControl>
              </FormItem>
            )}
          />
        </div>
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
