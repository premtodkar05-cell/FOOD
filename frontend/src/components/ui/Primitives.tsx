import React from 'react';

export const Card: React.FC<{
  children: React.ReactNode;
  className?: string;
}> = ({ children, className = '' }) => (
  <div className={`bg-[#FFFFFF] border border-[#E5E5E5] rounded-lg ${className}`}>
    {children}
  </div>
);

export const Button: React.FC<
  React.ButtonHTMLAttributes<HTMLButtonElement> & {
    variant?: 'primary' | 'secondary' | 'outline' | 'danger' | 'success';
    size?: 'sm' | 'md' | 'lg';
  }
> = ({ variant = 'primary', size = 'md', className = '', children, ...props }) => {
  const variants = {
    primary: 'bg-[#F26A21] text-white hover:bg-[#D95B18] border border-[#F26A21]',
    secondary: 'bg-[#252525] text-white hover:bg-[#333333] border border-[#252525]',
    outline: 'bg-[#FFFFFF] text-[#222222] hover:bg-[#F7F7F5] border border-[#E5E5E5]',
    danger: 'bg-[#D94343] text-white hover:bg-[#C03636] border border-[#D94343]',
    success: 'bg-[#27834A] text-white hover:bg-[#206E3E] border border-[#27834A]',
  };
  const sizes = {
    sm: 'px-2.5 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
    lg: 'px-5 py-2.5 text-sm',
  };
  return (
    <button
      {...props}
      className={`inline-flex items-center justify-center gap-1.5 font-medium rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${variants[variant]} ${sizes[size]} ${className}`}
    >
      {children}
    </button>
  );
};

export const Badge: React.FC<{
  children: React.ReactNode;
  tone?: 'neutral' | 'orange' | 'success' | 'warning' | 'error';
}> = ({ children, tone = 'neutral' }) => {
  const tones = {
    neutral: 'bg-[#F7F7F5] text-[#222222] border-[#E5E5E5]',
    orange: 'bg-[#FFF3EC] text-[#F26A21] border-[#F7C9AE]',
    success: 'bg-[#EDF7F0] text-[#27834A] border-[#BBE0C8]',
    warning: 'bg-[#FDF6E7] text-[#D89B20] border-[#F0D99C]',
    error: 'bg-[#FCECEC] text-[#D94343] border-[#F2BCBC]',
  };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-xs font-medium rounded border ${tones[tone]}`}>
      {children}
    </span>
  );
};

export const StatCard: React.FC<{
  label: string;
  value: string | number;
  sublabel?: string;
  icon?: React.ReactNode;
}> = ({ label, value, sublabel, icon }) => (
  <Card className="p-4">
    <div className="flex items-start justify-between">
      <div>
        <p className="text-xs font-medium uppercase tracking-wider text-[#777777]">{label}</p>
        <p className="mt-1.5 text-2xl font-semibold text-[#222222]">{value}</p>
        {sublabel && <p className="mt-1 text-xs text-[#777777]">{sublabel}</p>}
      </div>
      {icon && (
        <div className="p-2 rounded-md bg-[#F7F7F5] border border-[#E5E5E5] text-[#252525]">
          {icon}
        </div>
      )}
    </div>
  </Card>
);
