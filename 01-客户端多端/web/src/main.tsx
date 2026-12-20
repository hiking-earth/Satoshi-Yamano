/**
 * 应用入口（main.tsx）
 * 职责：挂载 React 根节点并加载全局样式，是山野智途 Web 前端的启动文件。
 */
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import './styles.css';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
