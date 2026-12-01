/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        space: {
          dark: '#060B14',
          surface: '#0C1425',
          elevated: '#111D35',
        },
        border: {
          hairline: '#1B2A4A',
        },
        ice: {
          primary: '#F0F6FC',
          muted: '#8B9BB4',
        },
        accent: {
          electric: '#1E6BFF',
          cyan: '#00D2FF',
        },
        status: {
          nominal: '#00E676',
          advisory: '#00D2FF',
          caution: '#FFB800',
          critical: '#FF3344',
          offline: '#64748B',
        }
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      animation: {
        'pulse-subtle': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'fade-in': 'fadeIn 0.25s cubic-bezier(0.16, 1, 0.3, 1)',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0', transform: 'translateY(4px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        }
      }
    },
  },
  plugins: [],
}
