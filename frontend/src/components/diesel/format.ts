export type VehicleOption = { id: number; plate: string; model: string };

const litersFormatter = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 });
const moneyFormatter = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });

export const formatLiters = (value: number) => `${litersFormatter.format(value)} L`;
export const formatMoney = (value: number) => moneyFormatter.format(value);

// API dates are plain YYYY-MM-DD; formatting them via Date would shift the day by the timezone.
export const formatDateBr = (isoDate: string) => isoDate.split('-').reverse().join('/');

export const todayIso = () => new Date().toLocaleDateString('sv-SE');
