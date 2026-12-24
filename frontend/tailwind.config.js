/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ['class'],
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#040812',
          900: '#070E1F',
          850: '#0B152B',
          800: '#0F1D3A',
          700: '#17294F',
          600: '#21396B',
        },
        cyber: {
          blue: '#38BDF8',
          accent: '#2563EB',
          glow: '#0EA5E9',
          cyan: '#22D3EE',
          red: '#EF4444',
          amber: '#F59E0B',
          emerald: '#10B981',
          violet: '#8B5CF6',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'Consolas', 'monospace'],
      },
      boxShadow: {
        glow: '0 0 24px -4px rgba(56, 189, 248, 0.25)',
        'glow-red': '0 0 20px -4px rgba(239, 68, 68, 0.35)',
        card: '0 4px 24px rgba(2, 6, 23, 0.6)',
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'scan-line': 'scanLine 3.5s linear infinite',
      },
      keyframes: {
        scanLine: {
          '0%': { transform: 'translateY(-100%)' },
          '100%': { transform: 'translateY(100%)' },
        },
      },
    },
  },
  plugins: [],
}
