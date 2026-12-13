import React from "react";

export const VoiceyIcon: React.FC<{ width?: number; height?: number; className?: string }> = ({
  width = 22,
  height = 22,
  className = "",
}) => (
  <svg
    width={width}
    height={height}
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
    aria-label="Voicey"
  >
    <path
      d="M8.5 7.5C11.2 10 11.2 14 8.5 16.5"
      stroke="var(--color-wordmark)"
      strokeWidth="2.8"
      strokeLinecap="round"
    />
    <path
      d="M14 4.5C18.2 8.6 18.2 15.4 14 19.5"
      stroke="var(--color-wordmark)"
      strokeWidth="2.8"
      strokeLinecap="round"
    />
  </svg>
);

export const VoiceyTextLogo: React.FC<{ width?: number; className?: string }> = ({
  width = 144,
  className = "",
}) => (
  <svg
    width={width}
    viewBox="0 0 260 82"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={`select-none ${className}`}
    aria-label="Voicey"
  >
    <g transform="rotate(-2 115 44)">
      <text
        x="10"
        y="60"
        fontFamily="'Arial Rounded MT Bold', 'Segoe UI', system-ui, sans-serif"
        fontSize="54"
        fontWeight="900"
        letterSpacing="-1.5"
        fill="var(--color-wordmark)"
        stroke="var(--color-wordmark-stroke)"
        strokeWidth="8"
        strokeLinejoin="round"
        paintOrder="stroke fill"
      >
        voicey
      </text>
    </g>
    <path
      d="M214 27C221 34 221 48 214 55"
      stroke="var(--color-wordmark)"
      strokeWidth="5.5"
      strokeLinecap="round"
    />
    <path
      d="M227 19C238 31 238 51 227 63"
      stroke="var(--color-wordmark)"
      strokeWidth="5.5"
      strokeLinecap="round"
    />
  </svg>
);

export default VoiceyTextLogo;
