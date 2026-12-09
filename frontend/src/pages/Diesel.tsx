import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Fuel, Pencil, Plus, Trash2 } from 'lucide-react';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Progress } from '@/components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import DieselEntryForm from '@/components/diesel/DieselEntryForm';
import DieselFuelingForm from '@/components/diesel/DieselFuelingForm';
import DieselTankForm from '@/components/diesel/DieselTankForm';
import { formatDateBr, formatLiters, formatMoney, type VehicleOption } from '@/components/diesel/format';
import {
  useDeleteDieselEntry,
  useDeleteDieselFueling,
  useDeleteDieselTank,
  useDieselEntries,
  useDieselFuelings,
  useDieselTanks,
  useVehicleConsumption,
} from '@/hooks/useDiesel';
import { veiculosAPI, type DieselEntry, type DieselFueling, type DieselTank } from '@/lib/api';

type DialogState =
  | { kind: 'tank'; tank?: DieselTank }
  | { kind: 'entry'; entry?: DieselEntry }
  | { kind: 'fueling'; fueling?: DieselFueling }
  | null;

const LOW_LEVEL_PERCENT = 20;
const NO_TANKS: DieselTank[] = [];
const NO_ENTRIES: DieselEntry[] = [];
const NO_FUELINGS: DieselFueling[] = [];
const NO_VEHICLES: VehicleOption[] = [];

function ConfirmDelete({ title, description, onConfirm }: { title: string; description: string; onConfirm: () => void }) {
  return (
    <AlertDialog>
      <AlertDialogTrigger asChild>
        <Button size="icon" variant="ghost" className="text-destructive hover:bg-destructive/10" aria-label={title}>
          <Trash2 className="h-4 w-4" />
        </Button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{title}</AlertDialogTitle>
          <AlertDialogDescription>{description}</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancelar</AlertDialogCancel>
          <AlertDialogAction onClick={onConfirm}>Excluir</AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

export default function Diesel() {
  const [dialog, setDialog] = useState<DialogState>(null);
  const [periodStart, setPeriodStart] = useState('');
  const [periodEnd, setPeriodEnd] = useState('');

  const tanksQuery = useDieselTanks();
  const entriesQuery = useDieselEntries();
  const fuelingsQuery = useDieselFuelings();
  const consumptionQuery = useVehicleConsumption(periodStart, periodEnd);
  const vehiclesQuery = useQuery({
    queryKey: ['veiculos'],
    queryFn: async (): Promise<VehicleOption[]> => {
      const data = await veiculosAPI.list();
      return Array.isArray(data) ? data : data?.items ?? [];
    },
  });

  const deleteTank = useDeleteDieselTank();
  const deleteEntry = useDeleteDieselEntry();
  const deleteFueling = useDeleteDieselFueling();

  const tanks = tanksQuery.data ?? NO_TANKS;
  const entries = entriesQuery.data ?? NO_ENTRIES;
  const fuelings = fuelingsQuery.data ?? NO_FUELINGS;
  const vehicles = vehiclesQuery.data ?? NO_VEHICLES;

  const tankName = useMemo(() => new Map(tanks.map((tank) => [tank.id, tank.name])), [tanks]);
  const vehicleLabel = useMemo(
    () => new Map(vehicles.map((vehicle) => [vehicle.id, `${vehicle.plate} — ${vehicle.model}`])),
    [vehicles],
  );

  // Inactive tanks only appear in the forms when editing a movement that already uses them.
  const tanksForForm = (currentTankId?: number) =>
    tanks.filter((tank) => tank.is_active || tank.id === currentTankId);

  const totals = useMemo(
    () => ({
      balance: tanks.reduce((sum, tank) => sum + tank.balance_liters, 0),
      capacity: tanks.filter((tank) => tank.is_active).reduce((sum, tank) => sum + tank.capacity_liters, 0),
      stockValue: tanks.reduce((sum, tank) => sum + tank.balance_liters * (tank.average_price ?? 0), 0),
    }),
    [tanks],
  );

  const closeDialog = () => setDialog(null);

  return (
    <div className="space-y-6">
      <div className="rounded-xl border bg-card/60 px-4 py-4 sm:px-6">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-muted-foreground">Diesel</p>
            <h1 className="text-2xl sm:text-3xl font-bold text-foreground">Controle de tanques</h1>
            <p className="text-muted-foreground mt-1 text-sm sm:text-base">
              Entradas de diesel, abastecimentos da frota e consumo por veículo.
            </p>
          </div>
          <div className="flex flex-col gap-2 sm:flex-row">
            <Button variant="outline" onClick={() => setDialog({ kind: 'tank' })}>
              <Plus className="mr-2 h-4 w-4" />
              Novo tanque
            </Button>
            <Button variant="outline" onClick={() => setDialog({ kind: 'entry' })} disabled={tanksForForm().length === 0}>
              <Plus className="mr-2 h-4 w-4" />
              Registrar entrada
            </Button>
            <Button onClick={() => setDialog({ kind: 'fueling' })} disabled={tanksForForm().length === 0}>
              <Fuel className="mr-2 h-4 w-4" />
              Registrar abastecimento
            </Button>
          </div>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Diesel em estoque</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{formatLiters(totals.balance)}</div>
            <p className="text-xs text-muted-foreground mt-1">de {formatLiters(totals.capacity)} de capacidade ativa</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Valor do estoque</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{formatMoney(totals.stockValue)}</div>
            <p className="text-xs text-muted-foreground mt-1">Pelo preço médio de cada tanque</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Abastecimentos</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{fuelings.length}</div>
            <p className="text-xs text-muted-foreground mt-1">
              {formatLiters(fuelings.reduce((sum, item) => sum + item.liters, 0))} no total
            </p>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {tanksQuery.isLoading ? (
          <p className="text-muted-foreground">Carregando tanques...</p>
        ) : tanks.length === 0 ? (
          <Card className="md:col-span-2 xl:col-span-3">
            <CardContent className="py-8 text-center text-muted-foreground">
              Nenhum tanque cadastrado. Cadastre um tanque para registrar entradas e abastecimentos.
            </CardContent>
          </Card>
        ) : (
          tanks.map((tank) => {
            const percent = tank.capacity_liters > 0 ? (tank.balance_liters / tank.capacity_liters) * 100 : 0;
            const isLow = tank.is_active && percent < LOW_LEVEL_PERCENT;
            return (
              <Card key={tank.id} className={tank.is_active ? '' : 'opacity-60'}>
                <CardHeader className="flex flex-row items-start justify-between gap-2 pb-2">
                  <div>
                    <CardTitle className="text-base">{tank.name}</CardTitle>
                    <div className="mt-1 flex gap-2">
                      {!tank.is_active && <Badge variant="secondary">Inativo</Badge>}
                      {isLow && <Badge variant="destructive">Nível baixo</Badge>}
                    </div>
                  </div>
                  <div className="flex">
                    <Button
                      size="icon"
                      variant="ghost"
                      aria-label="Editar tanque"
                      onClick={() => setDialog({ kind: 'tank', tank })}
                    >
                      <Pencil className="h-4 w-4" />
                    </Button>
                    <ConfirmDelete
                      title="Excluir tanque"
                      description="Só é possível excluir tanques sem entradas nem abastecimentos. Para os demais, desative o tanque."
                      onConfirm={() => deleteTank.mutate(tank.id)}
                    />
                  </div>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div>
                    <div className="flex items-baseline justify-between">
                      <span className="text-2xl font-bold">{formatLiters(tank.balance_liters)}</span>
                      <span className="text-sm text-muted-foreground">{percent.toFixed(0)}%</span>
                    </div>
                    <Progress value={Math.min(percent, 100)} className="mt-2" />
                    <p className="mt-1 text-xs text-muted-foreground">
                      Capacidade: {formatLiters(tank.capacity_liters)}
                    </p>
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-xs">
                    <div>
                      <p className="text-muted-foreground">Entradas</p>
                      <p className="font-medium">{formatLiters(tank.total_in_liters)}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Saídas</p>
                      <p className="font-medium">{formatLiters(tank.total_out_liters)}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Preço médio</p>
                      <p className="font-medium">
                        {tank.average_price != null ? `${formatMoney(tank.average_price)}/L` : '—'}
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          })
        )}
      </div>

      <Tabs defaultValue="abastecimentos" className="space-y-4">
        <TabsList>
          <TabsTrigger value="abastecimentos">Abastecimentos</TabsTrigger>
          <TabsTrigger value="entradas">Entradas</TabsTrigger>
          <TabsTrigger value="consumo">Consumo por veículo</TabsTrigger>
        </TabsList>

        <TabsContent value="abastecimentos">
          <Card>
            <CardContent className="pt-6">
              {fuelings.length === 0 ? (
                <p className="py-8 text-center text-muted-foreground">Nenhum abastecimento registrado.</p>
              ) : (
                <div className="space-y-2">
                  <div className="hidden grid-cols-[1fr_2fr_1.5fr_1fr_1fr_1.5fr_90px] gap-3 rounded-md bg-muted/40 px-4 py-2 text-sm font-medium text-muted-foreground lg:grid">
                    <span>Data</span>
                    <span>Veículo</span>
                    <span>Tanque</span>
                    <span>Litros</span>
                    <span>Km</span>
                    <span>Motorista</span>
                    <span className="text-right">Ações</span>
                  </div>
                  {fuelings.map((fueling) => (
                    <div
                      key={fueling.id}
                      className="grid gap-2 rounded-xl border px-4 py-3 text-sm lg:grid-cols-[1fr_2fr_1.5fr_1fr_1fr_1.5fr_90px] lg:items-center lg:gap-3"
                    >
                      <span className="text-muted-foreground">{formatDateBr(fueling.fueling_date)}</span>
                      <span className="font-medium">
                        {vehicleLabel.get(fueling.veiculo_id) ?? `Veículo #${fueling.veiculo_id}`}
                      </span>
                      <span>{tankName.get(fueling.tank_id) ?? `Tanque #${fueling.tank_id}`}</span>
                      <span>{formatLiters(fueling.liters)}</span>
                      <span>{fueling.odometer_km != null ? fueling.odometer_km.toLocaleString('pt-BR') : '—'}</span>
                      <span>{fueling.driver_name || '—'}</span>
                      <div className="flex justify-end">
                        <Button
                          size="icon"
                          variant="ghost"
                          aria-label="Editar abastecimento"
                          onClick={() => setDialog({ kind: 'fueling', fueling })}
                        >
                          <Pencil className="h-4 w-4" />
                        </Button>
                        <ConfirmDelete
                          title="Excluir abastecimento"
                          description="Os litros voltam para o saldo do tanque."
                          onConfirm={() => deleteFueling.mutate(fueling.id)}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="entradas">
          <Card>
            <CardContent className="pt-6">
              {entries.length === 0 ? (
                <p className="py-8 text-center text-muted-foreground">Nenhuma entrada registrada.</p>
              ) : (
                <div className="space-y-2">
                  <div className="hidden grid-cols-[1fr_1.5fr_1fr_1fr_1fr_1.5fr_90px] gap-3 rounded-md bg-muted/40 px-4 py-2 text-sm font-medium text-muted-foreground lg:grid">
                    <span>Data</span>
                    <span>Tanque</span>
                    <span>Litros</span>
                    <span>Preço/L</span>
                    <span>Total</span>
                    <span>Fornecedor / NF</span>
                    <span className="text-right">Ações</span>
                  </div>
                  {entries.map((entry) => (
                    <div
                      key={entry.id}
                      className="grid gap-2 rounded-xl border px-4 py-3 text-sm lg:grid-cols-[1fr_1.5fr_1fr_1fr_1fr_1.5fr_90px] lg:items-center lg:gap-3"
                    >
                      <span className="text-muted-foreground">{formatDateBr(entry.entry_date)}</span>
                      <span className="font-medium">{tankName.get(entry.tank_id) ?? `Tanque #${entry.tank_id}`}</span>
                      <span>{formatLiters(entry.liters)}</span>
                      <span>{formatMoney(entry.unit_price)}</span>
                      <span className="font-medium">{formatMoney(entry.liters * entry.unit_price)}</span>
                      <span>
                        {entry.supplier || '—'}
                        {entry.invoice_number && (
                          <span className="block text-xs text-muted-foreground">NF {entry.invoice_number}</span>
                        )}
                      </span>
                      <div className="flex justify-end">
                        <Button
                          size="icon"
                          variant="ghost"
                          aria-label="Editar entrada"
                          onClick={() => setDialog({ kind: 'entry', entry })}
                        >
                          <Pencil className="h-4 w-4" />
                        </Button>
                        <ConfirmDelete
                          title="Excluir entrada"
                          description="Não é possível excluir uma entrada cujo diesel já foi consumido."
                          onConfirm={() => deleteEntry.mutate(entry.id)}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="consumo">
          <Card>
            <CardHeader>
              <CardTitle>Consumo por veículo</CardTitle>
              <p className="text-sm text-muted-foreground">
                O km/l usa o método do tanque cheio: os km entre a primeira e a última leitura do hodômetro, divididos
                pelos litros abastecidos depois da primeira leitura.
              </p>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2 lg:w-1/2">
                <div className="space-y-2">
                  <Label htmlFor="consumo-inicio">De</Label>
                  <Input
                    id="consumo-inicio"
                    type="date"
                    value={periodStart}
                    onChange={(event) => setPeriodStart(event.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="consumo-fim">Até</Label>
                  <Input
                    id="consumo-fim"
                    type="date"
                    value={periodEnd}
                    onChange={(event) => setPeriodEnd(event.target.value)}
                  />
                </div>
              </div>
              {(consumptionQuery.data ?? []).length === 0 ? (
                <p className="py-8 text-center text-muted-foreground">Nenhum abastecimento no período.</p>
              ) : (
                <div className="space-y-2">
                  <div className="hidden grid-cols-[2fr_1fr_1fr_1fr_1fr] gap-3 rounded-md bg-muted/40 px-4 py-2 text-sm font-medium text-muted-foreground sm:grid">
                    <span>Veículo</span>
                    <span>Abastecimentos</span>
                    <span>Litros</span>
                    <span>Km rodados</span>
                    <span>Km/l</span>
                  </div>
                  {(consumptionQuery.data ?? []).map((row) => (
                    <div
                      key={row.veiculo_id}
                      className="grid gap-2 rounded-xl border px-4 py-3 text-sm sm:grid-cols-[2fr_1fr_1fr_1fr_1fr] sm:items-center sm:gap-3"
                    >
                      <span className="font-medium">
                        {vehicleLabel.get(row.veiculo_id) ?? `Veículo #${row.veiculo_id}`}
                      </span>
                      <span>{row.fuelings}</span>
                      <span>{formatLiters(row.total_liters)}</span>
                      <span>{row.km_traveled != null ? row.km_traveled.toLocaleString('pt-BR') : '—'}</span>
                      <span className="font-semibold">
                        {row.km_per_liter != null ? row.km_per_liter.toLocaleString('pt-BR') : '—'}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      <Dialog open={dialog !== null} onOpenChange={(open) => !open && closeDialog()}>
        <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-2xl">
          {dialog?.kind === 'tank' && (
            <>
              <DialogHeader>
                <DialogTitle>{dialog.tank ? 'Editar tanque' : 'Novo tanque'}</DialogTitle>
              </DialogHeader>
              <DieselTankForm tank={dialog.tank} onDone={closeDialog} />
            </>
          )}
          {dialog?.kind === 'entry' && (
            <>
              <DialogHeader>
                <DialogTitle>{dialog.entry ? 'Editar entrada' : 'Entrada de diesel'}</DialogTitle>
              </DialogHeader>
              <DieselEntryForm tanks={tanksForForm(dialog.entry?.tank_id)} entry={dialog.entry} onDone={closeDialog} />
            </>
          )}
          {dialog?.kind === 'fueling' && (
            <>
              <DialogHeader>
                <DialogTitle>{dialog.fueling ? 'Editar abastecimento' : 'Abastecimento'}</DialogTitle>
              </DialogHeader>
              <DieselFuelingForm
                tanks={tanksForForm(dialog.fueling?.tank_id)}
                vehicles={vehicles}
                fueling={dialog.fueling}
                onDone={closeDialog}
              />
            </>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
