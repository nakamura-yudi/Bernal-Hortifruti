import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import { Button } from '@/components/ui/button';
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';
import { useSaveDieselFueling } from '@/hooks/useDiesel';
import type { DieselFueling, DieselTank } from '@/lib/api';
import { formatLiters, todayIso, type VehicleOption } from './format';

const schema = z.object({
  tank_id: z.string().min(1, 'Selecione o tanque'),
  veiculo_id: z.string().min(1, 'Selecione o veículo'),
  fueling_date: z.string().min(1, 'Informe a data'),
  liters: z.coerce.number().positive('Litros deve ser maior que zero'),
  odometer_km: z.string().optional(),
  driver_name: z.string().optional(),
  notes: z.string().optional(),
});

type Values = z.infer<typeof schema>;

interface Props {
  tanks: DieselTank[];
  vehicles: VehicleOption[];
  fueling?: DieselFueling;
  onDone: () => void;
}

export default function DieselFuelingForm({ tanks, vehicles, fueling, onDone }: Props) {
  const save = useSaveDieselFueling();
  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: {
      tank_id: fueling ? String(fueling.tank_id) : tanks.length === 1 ? String(tanks[0].id) : '',
      veiculo_id: fueling ? String(fueling.veiculo_id) : '',
      fueling_date: fueling?.fueling_date ?? todayIso(),
      liters: fueling?.liters ?? 0,
      odometer_km: fueling?.odometer_km != null ? String(fueling.odometer_km) : '',
      driver_name: fueling?.driver_name ?? '',
      notes: fueling?.notes ?? '',
    },
  });

  const selectedTank = tanks.find((tank) => String(tank.id) === form.watch('tank_id'));
  const available = selectedTank
    ? selectedTank.balance_liters + (fueling?.tank_id === selectedTank.id ? fueling.liters : 0)
    : null;

  const onSubmit = async (values: Values) => {
    try {
      await save.mutateAsync({
        id: fueling?.id,
        data: {
          tank_id: Number(values.tank_id),
          veiculo_id: Number(values.veiculo_id),
          fueling_date: values.fueling_date,
          liters: values.liters,
          odometer_km: values.odometer_km ? Number(values.odometer_km) : null,
          driver_name: values.driver_name || null,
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
                {available !== null && (
                  <p className="text-xs text-muted-foreground">Disponível: {formatLiters(available)}</p>
                )}
                <FormMessage />
              </FormItem>
            )}
          />
          <FormField
            control={form.control}
            name="veiculo_id"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Veículo *</FormLabel>
                <Select value={field.value} onValueChange={field.onChange}>
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Selecione" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {vehicles.map((vehicle) => (
                      <SelectItem key={vehicle.id} value={String(vehicle.id)}>
                        {vehicle.plate} — {vehicle.model}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <FormMessage />
              </FormItem>
            )}
          />
          <FormField
            control={form.control}
            name="fueling_date"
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
            name="odometer_km"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Km do hodômetro</FormLabel>
                <FormControl>
                  <Input type="number" min="0" step="0.1" {...field} />
                </FormControl>
                <p className="text-xs text-muted-foreground">Necessário para calcular o km/l.</p>
              </FormItem>
            )}
          />
          <FormField
            control={form.control}
            name="driver_name"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Motorista</FormLabel>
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
