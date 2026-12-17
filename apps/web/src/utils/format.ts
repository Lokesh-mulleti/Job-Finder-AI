/**
 * Indian Rupee (INR) & Global Currency Formatting Utilities
 */

export function formatINR(amount: number | null | undefined): string {
  if (amount === null || amount === undefined || isNaN(amount)) return 'Not disclosed';

  // Format as Lakhs per Annum (LPA) if >= 100,000
  if (amount >= 10000000) {
    const cr = (amount / 10000000).toFixed(2).replace(/\.00$/, '');
    return `₹${cr} Cr`;
  }
  if (amount >= 100000) {
    const lpa = (amount / 100000).toFixed(1).replace(/\.0$/, '');
    return `₹${lpa} LPA`;
  }
  if (amount >= 1000) {
    const k = (amount / 1000).toFixed(0);
    return `₹${k}k`;
  }

  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(amount);
}

export function formatSalaryRange(
  min: number | null | undefined,
  max: number | null | undefined,
  currency: string = 'INR'
): string {
  if (!min && !max) return 'Competitive / Undisclosed';

  if (currency.toUpperCase() === 'INR' || !currency) {
    if (min && max) {
      const minLPA = min >= 100000 ? `${(min / 100000).toFixed(1).replace(/\.0$/, '')}` : `${min}`;
      const maxLPA = max >= 100000 ? `${(max / 100000).toFixed(1).replace(/\.0$/, '')} LPA` : `${max}`;
      return `₹${minLPA} - ₹${maxLPA}`;
    }
    if (min) return `From ${formatINR(min)}`;
    if (max) return `Up to ${formatINR(max)}`;
  }

  // Global currencies
  let symbol = '$';
  const c = currency.toUpperCase();
  if (c === 'EUR') symbol = '€';
  else if (c === 'GBP') symbol = '£';
  else if (c === 'CAD') symbol = 'CA$';
  else if (c === 'AUD') symbol = 'A$';
  else if (c === 'SGD') symbol = 'S$';
  else if (c === 'JPY') symbol = '¥';
  else if (c === 'AED') symbol = 'AED ';
  else if (c === 'CHF') symbol = 'CHF ';
  else symbol = '$';

  if (min && max) {
    const minK = min >= 1000 ? `${(min / 1000).toFixed(0)}k` : `${min}`;
    const maxK = max >= 1000 ? `${(max / 1000).toFixed(0)}k` : `${max}`;
    return `${symbol}${minK} - ${symbol}${maxK}`;
  }
  return `${symbol}${min || max}`;
}

export function getPortalBadgeInfo(source: string): { label: string; bg: string; text: string; border: string } {
  const s = source?.toLowerCase() || '';
  switch (s) {
    case 'internshala':
      return { label: 'Internshala', bg: 'bg-teal-500/10', text: 'text-teal-300', border: 'border-teal-500/25' };
    case 'remotive':
      return { label: 'Remotive', bg: 'bg-emerald-500/10', text: 'text-emerald-300', border: 'border-emerald-500/25' };
    case 'weworkremotely':
      return { label: 'WeWorkRemotely', bg: 'bg-rose-500/10', text: 'text-rose-300', border: 'border-rose-500/25' };
    case 'remoteok':
      return { label: 'RemoteOK', bg: 'bg-orange-500/10', text: 'text-orange-300', border: 'border-orange-500/25' };
    case 'greenhouse':
      return { label: 'Greenhouse ATS', bg: 'bg-emerald-500/10', text: 'text-emerald-300', border: 'border-emerald-500/25' };
    case 'lever':
      return { label: 'Lever ATS', bg: 'bg-amber-500/10', text: 'text-amber-300', border: 'border-amber-500/25' };
    case 'ashby':
      return { label: 'Ashby ATS', bg: 'bg-sky-500/10', text: 'text-sky-300', border: 'border-sky-500/25' };
    case 'hackernews':
      return { label: 'HN YC Jobs', bg: 'bg-brand-500/10', text: 'text-brand-300', border: 'border-brand-500/25' };
    case 'jobicy':
      return { label: 'Jobicy Live', bg: 'bg-teal-500/10', text: 'text-teal-300', border: 'border-teal-500/25' };
    case 'arbeitnow':
      return { label: 'Arbeitnow Live', bg: 'bg-stone-500/15', text: 'text-stone-300', border: 'border-stone-500/30' };
    case 'linkedin':
      return { label: 'LinkedIn', bg: 'bg-sky-500/10', text: 'text-sky-300', border: 'border-sky-500/25' };
    case 'naukri':
      return { label: 'Naukri.com', bg: 'bg-brand-500/10', text: 'text-brand-300', border: 'border-brand-500/25' };
    case 'instahyre':
      return { label: 'Instahyre', bg: 'bg-emerald-500/10', text: 'text-emerald-300', border: 'border-emerald-500/25' };
    case 'indeed':
      return { label: 'Indeed India', bg: 'bg-amber-500/10', text: 'text-amber-300', border: 'border-amber-500/25' };
    case 'foundit':
      return { label: 'Foundit (Monster)', bg: 'bg-rose-500/10', text: 'text-rose-300', border: 'border-rose-500/25' };
    default:
      return { label: source || 'Direct Portal', bg: 'bg-slate-800', text: 'text-slate-300', border: 'border-slate-700' };
  }
}
