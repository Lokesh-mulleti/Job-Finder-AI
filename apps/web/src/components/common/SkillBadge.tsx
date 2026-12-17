import React from 'react';
import { Check, X } from 'lucide-react';

interface SkillBadgeProps {
  name: string;
  matched?: boolean;
  missing?: boolean;
  size?: 'sm' | 'md';
}

export const SkillBadge: React.FC<SkillBadgeProps> = ({
  name,
  matched = false,
  missing = false,
  size = 'md',
}) => {
  const sizeClasses = size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-2.5 py-1 text-xs';

  if (matched) {
    return (
      <span className={`inline-flex items-center gap-1 font-medium rounded-full bg-emerald-500/10 text-emerald-300 border border-emerald-500/30 ${sizeClasses}`}>
        <Check className="w-3 h-3 text-emerald-400" />
        {name}
      </span>
    );
  }

  if (missing) {
    return (
      <span className={`inline-flex items-center gap-1 font-medium rounded-full bg-rose-500/10 text-rose-300 border border-rose-500/20 ${sizeClasses}`}>
        <X className="w-3 h-3 text-rose-400" />
        {name}
      </span>
    );
  }

  return (
    <span className={`inline-flex items-center font-medium rounded-full bg-slate-800 text-slate-300 border border-slate-700/60 ${sizeClasses}`}>
      {name}
    </span>
  );
};
