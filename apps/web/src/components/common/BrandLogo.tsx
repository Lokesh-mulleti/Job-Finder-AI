import React from 'react';

interface BrandLogoProps {
  className?: string;
}

export const BrandLogo: React.FC<BrandLogoProps> = ({ className = 'w-8 h-8' }) => {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 32 32"
      fill="none"
      className={className}
      aria-hidden="true"
    >
      <rect
        x="1"
        y="1"
        width="30"
        height="30"
        rx="8"
        fill="#1b1d22"
        stroke="rgba(255, 255, 255, 0.12)"
        strokeWidth="1.25"
      />
      <path
        d="M16 6.75C10.8914 6.75 6.75 10.8914 6.75 16C6.75 21.1086 10.8914 25.25 16 25.25C21.1086 25.25 25.25 21.1086 25.25 16"
        stroke="#e3886c"
        strokeWidth="2.25"
        strokeLinecap="round"
      />
      <path
        d="M15.75 11.25L20.5 16L15.75 20.75L13.55 18.55L16.1 16L13.55 13.45L15.75 11.25Z"
        fill="#f4f4f1"
      />
      <circle cx="23.25" cy="8.75" r="2.25" fill="#d46b4c" />
    </svg>
  );
};
