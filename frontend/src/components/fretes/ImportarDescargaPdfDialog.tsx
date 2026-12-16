import { useMemo, useState } from 'react';
import { AlertTriangle, CheckCircle2, FileUp, Loader2 } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Checkbox } from '@/components/ui/checkbox';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { SearchCombobox, type ComboOption } from '@/components/forms/SearchCombobox';
import {
  type Cadastro,
  useAnalisarPdfDescarga,
  useCadastrosImportacao,
  useImportarPdfDescarga,
} from '@/hooks/useFreteImport';
import type { ImportacaoPdfPreview, LinhaImportacaoPreview } from '@/lib/api';

// Cada nome do PDF é vinculado uma única vez; todas as linhas com o mesmo nome herdam o vínculo.
type Categoria = 'firma' | 'produtor' | 'produto' | 'embalagem';
type Vinculos = Record<Categoria, Record<string, string>>;

const CAMPO_ID: Record<Categoria, keyof LinhaImportacaoPreview> = {
  firma: 'company_id',
  produtor: 'producer_id',
  produto: 'product_id',
  embalagem: 'package_type_id',
};

const TITULOS: Record<Categoria, string> = {
  firma: 'Firmas',
  produtor: 'Produtores',
  produto: 'Produtos',
  embalagem: 'Embalagens',
};

const OBRIGATORIAS: Categoria[] = ['firma', 'produtor', 'produto'];
const SEM_EMBALAGEM = 'sem-embalagem';

const chaveFrete = (producerId: number | null, companyId: number | null) => `${producerId}-${companyId}`;
const semAcento = (texto: string) =>
  texto.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

const formatDateBr = (isoDate?: string | null) => (isoDate ? isoDate.split('-').reverse().join('/') : '—');
const formatQtd = (value: number) => new Intl.NumberFormat('pt-BR').format(value);
const formatMoney = (value: number) =>
  new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(value);

const nomeCadastro = (item: Cadastro) => {
  const nome = item.name ?? item.nome ?? item.tipo ?? '';
  return item.trade_name ? `${nome} (${item.trade_name})` : nome;
};

const vinculosIniciais = (preview: ImportacaoPdfPreview): Vinculos => {
  const vinculos: Vinculos = { firma: {}, produtor: {}, produto: {}, embalagem: {} };
  for (const linha of preview.linhas) {
    (Object.keys(CAMPO_ID) as Categoria[]).forEach((categoria) => {
      const id = linha[CAMPO_ID[categoria]];
      vinculos[categoria][linha[categoria]] = id ? String(id) : '';
    });
  }
  return vinculos;
};

interface ImportarDescargaPdfDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onImported: () => void;
}

export default function ImportarDescargaPdfDialog({
  open,
  onOpenChange,
  onImported,
}: ImportarDescargaPdfDialogProps) {
  const cadastros = useCadastrosImportacao(open);
  const analisar = useAnalisarPdfDescarga();
  const importar = useImportarPdfDescarga();

  const [preview, setPreview] = useState<ImportacaoPdfPreview | null>(null);
  const [vinculos, setVinculos] = useState<Vinculos | null>(null);
  const [cargaId, setCargaId] = useState('');
  const [excluidas, setExcluidas] = useState<Set<number>>(new Set());
  // Fretes (produtor + firma) que tiveram emissão de nota; por padrão nenhum.
  const [comNota, setComNota] = useState<Set<string>>(new Set());
  const [servicoNotaId, setServicoNotaId] = useState('');

  const reset = () => {
    setPreview(null);
    setVinculos(null);
    setCargaId('');
    setExcluidas(new Set());
    setComNota(new Set());
    setServicoNotaId('');
    analisar.reset();
  };

  const handleOpenChange = (value: boolean) => {
    if (!value) reset();
    onOpenChange(value);
  };

  const handleFile = (file?: File) => {
    if (!file) return;
    analisar.mutate(file, {
      onSuccess: (data) => {
        setPreview(data);
        setVinculos(vinculosIniciais(data));
        setCargaId(data.carga_sugerida_id ? String(data.carga_sugerida_id) : '');
        setExcluidas(new Set());
        setComNota(new Set());
      },
    });
  };

  // Sugere o serviço cadastrado como "Emissão de nota"; o usuário pode trocar.
  const servicoNotaPadrao = useMemo(
    () => cadastros.servicos.find((servico) => semAcento(servico.name).includes('nota')),
    [cadastros.servicos],
  );
  const servicoNotaEscolhido = servicoNotaId || (servicoNotaPadrao ? String(servicoNotaPadrao.id) : '');
  const precoNota = Number(
    cadastros.servicos.find((servico) => String(servico.id) === servicoNotaEscolhido)?.unit_price ?? 0,
  );

  const opcoes = useMemo<Record<Categoria, ComboOption[]>>(() => {
    const toOptions = (lista: Cadastro[]) =>
      lista
        .map((item) => ({ value: String(item.id), label: nomeCadastro(item) }))
        .sort((a, b) => a.label.localeCompare(b.label, 'pt-BR'));
    return {
      firma: toOptions(cadastros.firmas),
      produtor: toOptions(cadastros.produtores),
      produto: toOptions(cadastros.produtos),
      embalagem: [{ value: SEM_EMBALAGEM, label: 'Sem embalagem' }, ...toOptions(cadastros.embalagens)],
    };
  }, [cadastros.firmas, cadastros.produtores, cadastros.produtos, cadastros.embalagens]);

  const opcoesCarga = useMemo(() => {
    const abertas = cadastros.cargas.filter((carga) => {
      const status = String(carga.status ?? '').toLowerCase();
      return (status !== 'concluida' && status !== 'encerrada') || String(carga.id) === cargaId;
    });
    return abertas.map((carga) => ({
      value: String(carga.id),
      label: `Carga #${carga.id} — ${formatDateBr(carga.load_date)}`,
    }));
  }, [cadastros.cargas, cargaId]);

  // Mesmas regras do formulário/backend: preço da lista do produtor, senão tarifa padrão do produto;
  // embalagem pelo preço padrão do cadastro, zerada se o produtor usa embalagem própria.
  const precos = useMemo(() => {
    const lista = new Map(
      cadastros.precosProdutor.map((p) => [`${p.producer_id}-${p.product_id}`, Number(p.unit_price)]),
    );
    const padrao = new Map(cadastros.tarifasPadrao.map((t) => [Number(t.product_id), Number(t.rate_per_unit)]));
    const embalagem = new Map(cadastros.embalagens.map((e) => [e.id, Number(e.unit_price ?? 0)]));
    const proprio = new Set(cadastros.produtores.filter((p) => p.uses_own_packaging).map((p) => p.id));
    return { lista, padrao, embalagem, proprio };
  }, [cadastros.precosProdutor, cadastros.tarifasPadrao, cadastros.embalagens, cadastros.produtores]);

  const linhas = useMemo(() => {
    if (!preview || !vinculos) return [];
    return preview.linhas.map((linha, index) => {
      const id = (categoria: Categoria) => {
        const valor = vinculos[categoria][linha[categoria]];
        return valor && valor !== SEM_EMBALAGEM ? Number(valor) : null;
      };
      const ids = {
        company_id: id('firma'),
        producer_id: id('produtor'),
        product_id: id('produto'),
        package_type_id: id('embalagem'),
      };
      const vinculada = OBRIGATORIAS.every((categoria) => id(categoria) !== null);
      const precoLista = precos.lista.get(`${ids.producer_id}-${ids.product_id}`);
      const precoPadrao = ids.product_id ? precos.padrao.get(ids.product_id) : undefined;
      const precoFrete = precoLista ?? precoPadrao ?? null;
      const origemPreco = precoLista !== undefined ? 'lista' : precoPadrao !== undefined ? 'padrão' : null;
      const embalagemPropria = ids.producer_id !== null && precos.proprio.has(ids.producer_id);
      const precoEmbalagem =
        ids.package_type_id && !embalagemPropria ? (precos.embalagem.get(ids.package_type_id) ?? 0) : 0;
      const temNota = comNota.has(chaveFrete(ids.producer_id, ids.company_id));
      const precoServicoNota = temNota ? precoNota : 0;
      const total =
        precoFrete === null ? null : (precoFrete + precoEmbalagem + precoServicoNota) * linha.quantidade;
      const completa = vinculada && (precoFrete !== null || !cadastros.precosDisponiveis);
      return {
        index,
        linha,
        ids,
        vinculada,
        completa,
        precoFrete,
        origemPreco,
        precoEmbalagem,
        embalagemPropria,
        temNota,
        total,
        incluida: !excluidas.has(index),
      };
    });
  }, [preview, vinculos, excluidas, precos, cadastros.precosDisponiveis, comNota, precoNota]);

  const incluidas = linhas.filter((item) => item.incluida);
  const pendentes = incluidas.filter((item) => !item.completa);
  const valorTotal = incluidas.reduce((soma, item) => soma + (item.total ?? 0), 0);
  const totalFretes = new Set(incluidas.map((item) => chaveFrete(item.ids.producer_id, item.ids.company_id))).size;

  // Um frete por produtor + firma, na ordem em que aparecem no PDF.
  const fretesPrevistos = useMemo(() => {
    const porChave = new Map<
      string,
      { chave: string; producerId: number; companyId: number; produtor: string; firma: string; quantidade: number }
    >();
    for (const { ids, linha, incluida, vinculada } of linhas) {
      if (!incluida || !vinculada) continue;
      const chave = chaveFrete(ids.producer_id, ids.company_id);
      const atual = porChave.get(chave);
      if (atual) {
        atual.quantidade += linha.quantidade;
      } else {
        porChave.set(chave, {
          chave,
          producerId: ids.producer_id as number,
          companyId: ids.company_id as number,
          produtor: opcoes.produtor.find((o) => o.value === String(ids.producer_id))?.label ?? linha.produtor,
          firma: opcoes.firma.find((o) => o.value === String(ids.company_id))?.label ?? linha.firma,
          quantidade: linha.quantidade,
        });
      }
    }
    return [...porChave.values()];
  }, [linhas, opcoes.produtor, opcoes.firma]);

  const fretesComNota = fretesPrevistos.filter((frete) => comNota.has(frete.chave));
  const notaSemServico = fretesComNota.length > 0 && !servicoNotaEscolhido;
  const podeImportar = Boolean(cargaId) && incluidas.length > 0 && pendentes.length === 0 && !notaSemServico;

  const toggleNota = (chave: string, marcar: boolean) =>
    setComNota((atual) => {
      const proximo = new Set(atual);
      if (marcar) proximo.add(chave);
      else proximo.delete(chave);
      return proximo;
    });

  const nomesPorCategoria = useMemo(() => {
    const resultado = {} as Record<Categoria, string[]>;
    if (!vinculos) return resultado;
    (Object.keys(vinculos) as Categoria[]).forEach((categoria) => {
      // Sem vínculo primeiro, para o usuário resolver as pendências logo no topo.
      resultado[categoria] = Object.keys(vinculos[categoria]).sort((a, b) => {
        const semA = vinculos[categoria][a] ? 1 : 0;
        const semB = vinculos[categoria][b] ? 1 : 0;
        return semA - semB || a.localeCompare(b, 'pt-BR');
      });
    });
    return resultado;
    // Ordena pelo estado inicial: reordenar a cada escolha faria a lista "pular".
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [preview]);

  const setVinculo = (categoria: Categoria, nome: string, valor: string) =>
    setVinculos((atual) => (atual ? { ...atual, [categoria]: { ...atual[categoria], [nome]: valor } } : atual));

  const toggleLinha = (index: number, incluir: boolean) =>
    setExcluidas((atual) => {
      const proximo = new Set(atual);
      if (incluir) proximo.delete(index);
      else proximo.add(index);
      return proximo;
    });

  const handleImportar = () => {
    if (!podeImportar) return;
    importar.mutate(
      {
        carga_id: Number(cargaId),
        linhas: incluidas.map(({ ids, linha }) => ({
          company_id: ids.company_id as number,
          producer_id: ids.producer_id as number,
          product_id: ids.product_id as number,
          package_type_id: ids.package_type_id,
          quantity: linha.quantidade,
        })),
        servico_nota_id: fretesComNota.length > 0 ? Number(servicoNotaEscolhido) : null,
        fretes_com_nota: fretesComNota.map((frete) => ({
          producer_id: frete.producerId,
          company_id: frete.companyId,
        })),
      },
      {
        onSuccess: () => {
          handleOpenChange(false);
          onImported();
        },
      },
    );
  };

  const nomeVinculado = (categoria: Categoria, nome: string) => {
    const valor = vinculos?.[categoria][nome];
    if (!valor) return null;
    return opcoes[categoria].find((opcao) => opcao.value === valor)?.label ?? null;
  };

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="max-w-6xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Importar fretes do Relatório de Descarga</DialogTitle>
          <DialogDescription>
            Envie o PDF, confira os vínculos com os cadastros e escolha a carga. Será criado um frete por
            produtor e firma.
          </DialogDescription>
        </DialogHeader>

        {!preview ? (
          <label
            htmlFor="pdf-descarga"
            className="flex cursor-pointer flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed px-6 py-12 text-center hover:border-primary/50"
          >
            {analisar.isPending ? (
              <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
            ) : (
              <FileUp className="h-8 w-8 text-muted-foreground" />
            )}
            <span className="font-medium">
              {analisar.isPending ? 'Lendo o PDF...' : 'Clique para selecionar o PDF da descarga'}
            </span>
            <span className="text-sm text-muted-foreground">Relatório de Descarga (.pdf, até 10 MB)</span>
            <Input
              id="pdf-descarga"
              type="file"
              accept="application/pdf,.pdf"
              className="hidden"
              disabled={analisar.isPending}
              onChange={(event) => {
                handleFile(event.target.files?.[0]);
                event.target.value = '';
              }}
            />
          </label>
        ) : (
          <div className="space-y-6">
            <div className="grid gap-3 rounded-xl border bg-muted/20 p-4 text-sm sm:grid-cols-4">
              <div>
                <p className="text-muted-foreground">Placa</p>
                <p className="font-medium">{preview.placa ?? '—'}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Motorista</p>
                <p className="font-medium">{preview.motorista ?? '—'}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Formação da carga</p>
                <p className="font-medium">{formatDateBr(preview.data_carga)}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Quantidade total</p>
                <p className="flex items-center gap-2 font-medium">
                  {formatQtd(preview.soma_linhas)}
                  {preview.total_confere ? (
                    <Badge variant="secondary" className="gap-1">
                      <CheckCircle2 className="h-3 w-3" /> confere
                    </Badge>
                  ) : (
                    <Badge variant="destructive">PDF indica {formatQtd(preview.total ?? 0)}</Badge>
                  )}
                </p>
              </div>
            </div>

            <div className="space-y-2">
              <Label>Carga *</Label>
              <SearchCombobox
                value={cargaId}
                placeholder="Selecione a carga"
                options={opcoesCarga}
                onChange={setCargaId}
              />
              {preview.carga_sugerida_id && String(preview.carga_sugerida_id) === cargaId && (
                <p className="text-xs text-muted-foreground">Sugerida pela data e placa do PDF.</p>
              )}
            </div>

            <div className="space-y-4">
              <h3 className="font-semibold">Vínculos com os cadastros</h3>
              <div className="grid gap-4 lg:grid-cols-2">
                {(Object.keys(TITULOS) as Categoria[]).map((categoria) => (
                  <div key={categoria} className="min-w-0 space-y-2 rounded-xl border p-3">
                    <p className="text-sm font-medium">
                      {TITULOS[categoria]}
                      {categoria === 'embalagem' && (
                        <span className="font-normal text-muted-foreground"> (opcional)</span>
                      )}
                    </p>
                    {(nomesPorCategoria[categoria] ?? []).map((nome) => {
                      const vinculado = Boolean(vinculos?.[categoria][nome]);
                      return (
                        <div key={nome} className="grid items-center gap-2 sm:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]">
                          <span className="flex min-w-0 items-center gap-2 text-sm">
                            {!vinculado && <AlertTriangle className="h-4 w-4 shrink-0 text-amber-500" />}
                            <span className="truncate" title={nome}>
                              {nome}
                            </span>
                          </span>
                          <SearchCombobox
                            value={vinculos?.[categoria][nome] ?? ''}
                            placeholder={categoria === 'embalagem' ? 'Sem vínculo' : 'Vincular...'}
                            options={opcoes[categoria]}
                            onChange={(valor) => setVinculo(categoria, nome, valor)}
                          />
                        </div>
                      );
                    })}
                  </div>
                ))}
              </div>
            </div>

            {fretesPrevistos.length > 0 && (
              <div className="space-y-3">
                <div className="flex flex-wrap items-end justify-between gap-3">
                  <div>
                    <h3 className="font-semibold">Emissão de nota</h3>
                    <p className="text-xs text-muted-foreground">
                      Marque os fretes que tiveram nota emitida: o serviço é cobrado por unidade em todos os
                      itens do frete.
                    </p>
                  </div>
                  {cadastros.servicosDisponiveis ? (
                    <div className="w-full space-y-1 sm:w-72">
                      <Label>Serviço cobrado</Label>
                      <SearchCombobox
                        value={servicoNotaEscolhido}
                        placeholder="Escolha o serviço de nota"
                        options={cadastros.servicos.map((servico) => ({
                          value: String(servico.id),
                          label: `${servico.name} (${formatMoney(Number(servico.unit_price))}/un.)`,
                        }))}
                        onChange={setServicoNotaId}
                      />
                    </div>
                  ) : (
                    <p className="text-xs text-amber-600">
                      Sem permissão para ver os serviços: não é possível cobrar emissão de nota.
                    </p>
                  )}
                </div>
                <div className="grid gap-2 rounded-xl border p-3 sm:grid-cols-2 lg:grid-cols-3">
                  {fretesPrevistos.map((frete) => (
                    <label
                      key={frete.chave}
                      className="flex min-w-0 cursor-pointer items-center gap-2 rounded-lg p-1 text-sm hover:bg-muted/40"
                    >
                      <Checkbox
                        checked={comNota.has(frete.chave)}
                        onCheckedChange={(checked) => toggleNota(frete.chave, checked === true)}
                        disabled={!cadastros.servicosDisponiveis}
                        aria-label={`Emitiu nota: ${frete.produtor} / ${frete.firma}`}
                      />
                      <span className="min-w-0">
                        <span className="block truncate font-medium" title={frete.produtor}>
                          {frete.produtor}
                        </span>
                        <span className="block truncate text-xs text-muted-foreground" title={frete.firma}>
                          {frete.firma}
                          {comNota.has(frete.chave) && precoNota > 0 && (
                            <> · nota {formatMoney(precoNota * frete.quantidade)}</>
                          )}
                        </span>
                      </span>
                    </label>
                  ))}
                </div>
                {notaSemServico && (
                  <p className="text-xs text-amber-600">Escolha o serviço de nota para importar.</p>
                )}
              </div>
            )}

            <div className="space-y-2">
              <h3 className="font-semibold">Linhas do PDF</h3>
              <div className="rounded-xl border">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead className="w-10" />
                      <TableHead>Firma</TableHead>
                      <TableHead>Produtor</TableHead>
                      <TableHead>Produto</TableHead>
                      <TableHead>Embalagem</TableHead>
                      <TableHead className="text-right">Qtd.</TableHead>
                      <TableHead className="text-right">Frete/un.</TableHead>
                      <TableHead className="text-right">Embal./un.</TableHead>
                      <TableHead className="text-right">Total</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {linhas.map(({ index, linha, completa, incluida, vinculada, ...valores }) => (
                      <TableRow key={index} className={incluida ? '' : 'opacity-50'}>
                        <TableCell>
                          <Checkbox
                            checked={incluida}
                            onCheckedChange={(checked) => toggleLinha(index, checked === true)}
                            aria-label="Incluir linha"
                          />
                        </TableCell>
                        {(['firma', 'produtor', 'produto', 'embalagem'] as Categoria[]).map((categoria) => {
                          const vinculado = nomeVinculado(categoria, linha[categoria]);
                          const pendente = !vinculado && OBRIGATORIAS.includes(categoria);
                          return (
                            <TableCell key={categoria} className={pendente ? 'text-amber-600' : ''}>
                              {vinculado ?? linha[categoria]}
                            </TableCell>
                          );
                        })}
                        <TableCell className="text-right font-medium">{formatQtd(linha.quantidade)}</TableCell>
                        <TableCell className="whitespace-nowrap text-right">
                          {valores.precoFrete !== null ? (
                            <>
                              {formatMoney(valores.precoFrete)}{' '}
                              <span className="text-xs text-muted-foreground">({valores.origemPreco})</span>
                            </>
                          ) : vinculada && cadastros.precosDisponiveis ? (
                            <span className="text-amber-600">sem preço</span>
                          ) : (
                            '—'
                          )}
                        </TableCell>
                        <TableCell className="whitespace-nowrap text-right">
                          {valores.embalagemPropria ? (
                            <span className="text-xs text-muted-foreground">própria</span>
                          ) : (
                            formatMoney(valores.precoEmbalagem)
                          )}
                        </TableCell>
                        <TableCell className="whitespace-nowrap text-right font-medium">
                          {valores.total !== null ? formatMoney(valores.total) : '—'}
                          {valores.temNota && (
                            <Badge variant="secondary" className="ml-2">
                              nota
                            </Badge>
                          )}
                          {!completa && incluida && (
                            <AlertTriangle className="ml-2 inline h-4 w-4 text-amber-500" />
                          )}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            </div>
          </div>
        )}

        <DialogFooter className="gap-2 sm:items-center">
          {preview && (
            <p className="mr-auto text-sm text-muted-foreground">
              {pendentes.length > 0
                ? `${pendentes.length} linha(s) com vínculo ou preço pendente`
                : `${incluidas.length} linha(s) → ${totalFretes} frete(s) · ${formatMoney(valorTotal)}`}
            </p>
          )}
          {preview && (
            <Button variant="outline" onClick={reset} disabled={importar.isPending}>
              Trocar PDF
            </Button>
          )}
          <Button variant="ghost" onClick={() => handleOpenChange(false)} disabled={importar.isPending}>
            Cancelar
          </Button>
          {preview && (
            <Button onClick={handleImportar} disabled={!podeImportar || importar.isPending}>
              {importar.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Importar fretes
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
