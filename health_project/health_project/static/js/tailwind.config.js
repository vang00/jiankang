// static/js/tailwind.config.js
window.tailwind = window.tailwind || {};
window.tailwind.config = {
  theme: {
    extend: {
      colors: {
        primary: '#165DFF',       // 专业蓝色，用于主按钮、导航栏
        secondary: '#FF7D00',     // 活力橙色，用于辅助按钮、强调文本
        neutral: '#F5F7FA',       // 浅灰色，用于背景
        dark: '#1D2129'          // 深灰色，用于正文文本
      },
      fontFamily: {
        inter: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'Helvetica Neue', 'Arial', 'Noto Sans', 'sans-serif', 'Apple Color Emoji', 'Segoe UI Emoji', 'Segoe UI Symbol', 'Noto Color Emoji']
      }
    }
  },
  plugins: []
};