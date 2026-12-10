import React from 'react';

const TONE_MAP: Record<string, string> = {
  critical: 'bg-red-500/15 text-red-400 border-red-500/35',
  blocked: 'bg-red-500/15 text-red-400 border-red-500/35',
  failed: 'bg-red-500/15 text-red-400 border-red-500/35',
  rejected: 'bg-red-500/15 text-red-400 border-red-500/35',
  error: 'bg-red-500/15 text-red-400 border-red-500/35',

  high: 'bg-orange-500/15 text-orange-400 border-orange-500/35',
  restricted: 'bg-orange-500/15 text-orange-400 border-orange-500/35',
  rerouting: 'bg-orange-500/15 text-orange-300 border-orange-500/35',
  awaiting_human: 'bg-amber-500/15 text-amber-300 border-amber-500/40',
  awaiting_approval: 'bg-amber-500/15 text-amber-300 border-amber-500/40',
  requires_human_approval: 'bg-amber-500/15 text-amber-300 border-amber-500/40',
  pending: 'bg-amber-500/15 text-amber-300 border-amber-500/40',

  moderate: 'bg-yellow-500/15 text-yellow-300 border-yellow-500/35',
  medium: 'bg-yellow-500/15 text-yellow-300 border-yellow-500/35',
  congested: 'bg-yellow-500/15 text-yellow-300 border-yellow-500/35',
  pending_matching: 'bg-yellow-500/15 text-yellow-300 border-yellow-500/35',

  flooded: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/35',
  monitoring: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/35',
  analyzing: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/35',
  coordinating: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/35',
  en_route: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/35',
  in_transit: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/35',
  assigned: 'bg-sky-500/15 text-sky-300 border-sky-500/35',
  simulated: 'bg-slate-700/60 text-slate-300 border-slate-600/70',

  low: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/35',
  clear: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/35',
  operational: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/35',
  available: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/35',
  active: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/35',
  delivered: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/35',
  approved: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/35',
  human_approved: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40',
  executed: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/35',
  idle: 'bg-slate-700/50 text-slate-300 border-slate-600/60',
};

interface StatusBadgeProps {
  value: string;
  label?: string;
  pulse?: boolean;
  className?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ value, label, pulse = false, className = '' }) => {
  const key = value.toLowerCase();
  const tone = TONE_MAP[key] || 'bg-slate-700/50 text-slate-300 border-slate-600/60';
  const text = label || value.replace(/_/g, ' ').toUpperCase();

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md text-[11px] font-semibold tracking-wide border ${tone} ${className}`}
    >
      {pulse && <span className="h-1.5 w-1.5 rounded-full bg-current animate-ping" />}
      {text}
    </span>
  );
};
