import React from 'react';

interface ScoreGaugeProps {
  score: number;
  size?: 'sm' | 'md' | 'lg';
  label?: string;
}

export const ScoreGauge: React.FC<ScoreGaugeProps> = ({ score, size = 'md', label }) => {
  const normalized = Math.max(0, Math.min(100, score));

  // Determine color theme based on score
  const getColor = (s: number) => {
    if (s >= 85) return { stroke: '#22c55e', text: 'text-emerald-400', bg: 'bg-emerald-500/10' };
    if (s >= 70) return { stroke: '#2dd4bf', text: 'text-teal-400', bg: 'bg-teal-500/10' };
    if (s >= 50) return { stroke: '#eab308', text: 'text-amber-400', bg: 'bg-amber-500/10' };
    return { stroke: '#ef4444', text: 'text-rose-400', bg: 'bg-rose-500/10' };
  };

  const color = getColor(normalized);

  const dimensions = {
    sm: { radius: 18, strokeWidth: 3.5, width: 44, textSize: 'text-xs' },
    md: { radius: 26, strokeWidth: 4.5, width: 64, textSize: 'text-sm' },
    lg: { radius: 38, strokeWidth: 6, width: 92, textSize: 'text-xl font-bold' },
  }[size];

  const circumference = 2 * Math.PI * dimensions.radius;
  const offset = circumference - (normalized / 100) * circumference;

  return (
    <div className="flex flex-col items-center justify-center">
      <div className="relative flex items-center justify-center" style={{ width: dimensions.width, height: dimensions.width }}>
        <svg className="w-full h-full transform -rotate-90" viewBox={`0 0 ${dimensions.width} ${dimensions.width}`}>
          <circle
            cx={dimensions.width / 2}
            cy={dimensions.width / 2}
            r={dimensions.radius}
            stroke="#26292e"
            strokeWidth={dimensions.strokeWidth}
            fill="transparent"
          />
          <circle
            cx={dimensions.width / 2}
            cy={dimensions.width / 2}
            r={dimensions.radius}
            stroke={color.stroke}
            strokeWidth={dimensions.strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            fill="transparent"
            className="transition-all duration-1000 ease-out"
          />
        </svg>
        <span className={`absolute font-semibold ${dimensions.textSize} ${color.text}`}>
          {Math.round(normalized)}%
        </span>
      </div>
      {label && <span className="text-[11px] font-medium text-slate-400 mt-1">{label}</span>}
    </div>
  );
};
