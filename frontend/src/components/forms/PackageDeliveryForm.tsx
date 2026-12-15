import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import { Button } from '@/components/ui/button';
import { Checkbox } from '@/components/ui/checkbox';
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { SearchCombobox } from '@/components/forms/SearchCombobox';
import { embalagensAPI, packageDeliveriesAPI, produtoresAPI } from '@/lib/api';
import { toast } from 'sonner';

const deliverySchema = z.object({
  producer_id: z.string().min(1, 'Selecione um produtor'),
  package_type_id: z.string().min(1, 'Selecione a embalagem'),
  quantity: z.coerce.number().positive('Quantidade obrigatoria'),
  delivery_date: z.string().min(1, 'Informe a data do envio'),
  skip_component_ids: z.array(z.number()).default([]),
});

type DeliveryFormValues = z.infer<typeof deliverySchema>;

type PackageComponent = { component_id: number; component_name: string; quantity: number };

export type EditableDelivery = {
  id: number;
  producer_id: number;
  package_type_id: number;
  quantity: number;
  delivery_date: string;
  skip_component_ids: number[];
};

interface PackageDeliveryFormProps {
  delivery?: EditableDelivery;
  onSuccess?: (delivery?: any) => void;
  onCancel?: () => void;
}

const todayIso = () => new Date().toLocaleDateString('sv-SE');

const emptyValues = (): DeliveryFormValues => ({
  producer_id: '',
  package_type_id: '',
  quantity: 1,
  delivery_date: todayIso(),
  skip_component_ids: [],
});

export default function PackageDeliveryForm({ delivery, onSuccess, onCancel }: PackageDeliveryFormProps) {
  const [produtores, setProdutores] = useState<any[]>([]);
  const [embalagens, setEmbalagens] = useState<any[]>([]);

  const form = useForm<DeliveryFormValues>({
    resolver: zodResolver(deliverySchema),
    defaultValues: emptyValues(),
  });

  useEffect(() => {
    loadProdutores();
    loadEmbalagens();
  }, []);

  useEffect(() => {
    if (delivery) {
      form.reset({
        producer_id: String(delivery.producer_id),
        package_type_id: String(delivery.package_type_id),
        quantity: Number(delivery.quantity),
        delivery_date: delivery.delivery_date,
        skip_component_ids: delivery.skip_component_ids,
      });
    }
  }, [form, delivery]);

  const loadProdutores = async () => {
    try {
      const data = await produtoresAPI.list();
      setProdutores(Array.isArray(data) ? data : data?.items ?? []);
    } catch (error) {
      console.error('Erro ao carregar produtores:', error);
    }
  };

  const loadEmbalagens = async () => {
    try {
      const data = await embalagensAPI.list();
      setEmbalagens(Array.isArray(data) ? data : data?.items ?? []);
    } catch (error) {
      console.error('Erro ao carregar embalagens:', error);
    }
  };

  const selectedPackageId = form.watch('package_type_id');
  const quantity = Number(form.watch('quantity') || 0);
  const skipped = form.watch('skip_component_ids');
  const components: PackageComponent[] =
    embalagens.find((embalagem) => String(embalagem.id) === selectedPackageId)?.components ?? [];

  const toggleComponent = (componentId: number, send: boolean) => {
    const current = form.getValues('skip_component_ids');
    form.setValue(
      'skip_component_ids',
      send ? current.filter((id) => id !== componentId) : [...current, componentId],
    );
  };

  const onSubmit = async (values: DeliveryFormValues) => {
    try {
      const componentIds = new Set(components.map((component) => component.component_id));
      const payload = {
        producer_id: Number(values.producer_id),
        package_type_id: Number(values.package_type_id),
        quantity: Number(values.quantity),
        delivery_date: values.delivery_date,
        skip_component_ids: values.skip_component_ids.filter((id) => componentIds.has(id)),
      };
      const saved = delivery
        ? await packageDeliveriesAPI.update(delivery.id, payload)
        : await packageDeliveriesAPI.create(payload);
      toast.success(delivery ? 'Envio atualizado com sucesso!' : 'Envio de embalagem registrado com sucesso!');
      form.reset(emptyValues());
      onSuccess?.(saved);
    } catch (error: any) {
      console.error('Erro ao salvar envio de embalagem:', error);
      toast.error(error.response?.data?.detail || 'Erro ao salvar envio de embalagem');
    }
  };

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        <FormField
          control={form.control}
          name="producer_id"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Produtor *</FormLabel>
              <FormControl>
                <SearchCombobox
                  value={field.value}
                  placeholder="Selecione um produtor"
                  onChange={field.onChange}
                  options={produtores.map((produtor) => ({
                    value: String(produtor.id),
                    label: produtor.trade_name
                      ? `${produtor.name ?? produtor.nome} (${produtor.trade_name})`
                      : produtor.name ?? produtor.nome,
                  }))}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={form.control}
          name="package_type_id"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Embalagem *</FormLabel>
              <Select onValueChange={field.onChange} value={field.value}>
                <FormControl>
                  <SelectTrigger>
                    <SelectValue placeholder="Selecione a embalagem" />
                  </SelectTrigger>
                </FormControl>
                <SelectContent>
                  {embalagens.map((embalagem) => (
                    <SelectItem key={embalagem.id} value={String(embalagem.id)}>
                      {embalagem.name ?? embalagem.tipo}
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
          name="delivery_date"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Data do envio *</FormLabel>
              <FormControl>
                <Input type="date" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={form.control}
          name="quantity"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Quantidade *</FormLabel>
              <FormControl>
                <Input type="number" min="0" step="0.01" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        {components.length > 0 && (
          <div className="space-y-2 rounded-md border p-3">
            <p className="text-sm font-medium">Embalagens vinculadas</p>
            <p className="text-xs text-muted-foreground">Desmarque as que não serão enviadas.</p>
            {components.map((component) => {
              const send = !skipped.includes(component.component_id);
              return (
                <label key={component.component_id} className="flex items-center gap-3 text-sm">
                  <Checkbox
                    checked={send}
                    onCheckedChange={(checked) => toggleComponent(component.component_id, checked === true)}
                  />
                  <span className="flex-1">{component.component_name}</span>
                  <span className="text-muted-foreground">
                    {send ? (quantity * Number(component.quantity)).toFixed(2) : '—'}
                  </span>
                </label>
              );
            })}
          </div>
        )}

        <div className="flex gap-3 justify-end">
          {onCancel && (
            <Button type="button" variant="outline" onClick={onCancel}>
              Cancelar
            </Button>
          )}
          <Button type="submit">Salvar</Button>
        </div>
      </form>
    </Form>
  );
}
