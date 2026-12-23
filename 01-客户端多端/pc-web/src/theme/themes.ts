/**
 * 多主题注册表（theme/themes.ts）
 * 职责：集中声明 8 套主题（4 套 ready：山野汽水 / 晨雾薄荷 / 夜行荧光 / 留白 Air White；4 套 coming 占位）的色板、地球/地图调色板与语义令牌；
 * 新增主题只需在此登记并在 styles/themes.css 增加同名变量块，页面与组件不写主题判断。
 * 视觉延续「山野汽水 Alpine Pop」：粗墨线 + 硬投影 + 大圆角 + 扁平插画，换肤覆盖地球贴图与 2D 地图。
 */
import type { ThemeDefinition, ThemeId } from '@/types';

export const THEMES: ThemeDefinition[] = [
  {
    id: 'alpine-pop',
    name: '山野汽水',
    enName: 'Alpine Pop',
    mode: 'light',
    status: 'ready',
    description: '奶油底、森林墨线与汽水橙，当前默认主题。',
    swatch: ['#F6F1E3', '#FFFDF7', '#14261C', '#C6F36B', '#FF6B3A'],
    tokens: { bg: '#F6F1E3', panel: '#FFFDF7', text: '#14261C', muted: '#58695D', accent: '#C6F36B', caution: '#FF6B3A', border: '#14261C', radius: '22px' },
    globe: { oceanLight: '#8FE0FF', oceanDeep: '#4DB7E6', landLight: '#D8FB86', landDark: '#6FD06A', landEdge: '#2F9E57', graticule: '#FFFDF7', stageBg: '#BFE9F7', sun: '#FFD43B', hill1: '#6FD084', hill2: '#2F9E57', ink: '#14261C', marker: '#FF6B3A', markerSelected: '#C6F36B' },
    map: { background: '#F6F1E3', water: '#BFE9F7', park: '#C6F36B', roadMajor: '#FF6B3A', roadMajorAlt: '#FFD43B', roadMinor: '#FFFDF7', roadCase: '#14261C', label: '#14261C', labelHalo: '#FFFDF7', poi: '#FF6B3A', block: '#F1EAD8' },
  },
  {
    id: 'trail-neon',
    name: '夜行荧光',
    enName: 'Trail Neon',
    mode: 'dark',
    status: 'ready',
    description: '深空黑绿底 + 荧光青柠，夜间出行与暗光场景。',
    swatch: ['#040B08', '#112A1C', '#F2F8ED', '#C9FF4F', '#FF8A4C'],
    tokens: { bg: '#040B08', panel: '#112A1C', text: '#F2F8ED', muted: '#A9BFB4', accent: '#C9FF4F', caution: '#FF8A4C', border: '#C9FF4F', radius: '22px' },
    globe: { oceanLight: '#0E3A46', oceanDeep: '#051C24', landLight: '#2E8B57', landDark: '#165B3A', landEdge: '#C9FF4F', graticule: '#C9FF4F', stageBg: '#07160E', sun: '#FFD45E', hill1: '#0F3B2A', hill2: '#0A271C', ink: '#C9FF4F', marker: '#FF8A4C', markerSelected: '#C9FF4F' },
    map: { background: '#07120D', water: '#0B3340', park: '#14402C', roadMajor: '#FF8A4C', roadMajorAlt: '#FFD45E', roadMinor: '#1B3A2B', roadCase: '#C9FF4F', label: '#EAF6E4', labelHalo: '#040B08', poi: '#5FD3FF', block: '#0C1F16' },
  },
  {
    id: 'mist-mint',
    name: '晨雾薄荷',
    enName: 'Mist Mint',
    mode: 'light',
    status: 'ready',
    description: '薄荷与天青渐变、玻璃白卡，清爽柔和的晨间氛围。',
    swatch: ['#EAF8F0', '#FFFFFF', '#0B231B', '#0E8A57', '#B9F36B'],
    tokens: { bg: '#EAF8F0', panel: 'rgba(255,255,255,0.82)', text: '#0B231B', muted: '#4F6B60', accent: '#B9F36B', caution: '#FF9466', border: '#0B231B', radius: '26px' },
    globe: { oceanLight: '#C9F1F7', oceanDeep: '#7CC8F2', landLight: '#C9F7B4', landDark: '#27B56F', landEdge: '#0E8A57', graticule: '#FFFFFF', stageBg: '#DDF3FA', sun: '#FFD76A', hill1: '#7FD3A4', hill2: '#27B56F', ink: '#0B231B', marker: '#FF9466', markerSelected: '#B9F36B' },
    map: { background: '#EAF8F0', water: '#BFE9F7', park: '#B9F36B', roadMajor: '#FF9466', roadMajorAlt: '#FFD76A', roadMinor: '#FFFFFF', roadCase: '#0B231B', label: '#0B231B', labelHalo: '#FFFFFF', poi: '#0E8A57', block: '#E3F2FA' },
  },
  {
    // v0.7 M1 留白 Air White：雾白底 + 纯白卡片 + 石墨黑文字 + 山野绿单点强调，Apple 式极简浅色
    id: 'air-white',
    name: '留白',
    enName: 'Air White',
    mode: 'light',
    status: 'ready',
    description: '雾白底、纯白卡片与山野绿单点强调，Apple 式极简浅色。',
    swatch: ['#F5F5F7', '#FFFFFF', '#1D1D1F', '#2E9E6B', '#A9D6F5'],
    tokens: { bg: '#F5F5F7', panel: '#FFFFFF', text: '#1D1D1F', muted: '#6E6E73', accent: '#2E9E6B', caution: '#B26A24', border: 'rgba(0,0,0,0.08)', radius: '22px' },
    globe: { oceanLight: '#DFF2FF', oceanDeep: '#6BA9DD', landLight: '#C9EFC9', landDark: '#5FB987', landEdge: '#A8DFB4', graticule: '#FFFFFF', stageBg: '#EEF4FA', sun: '#FFF3C4', hill1: '#CFE6D6', hill2: '#B9D9C5', ink: '#1D1D1F', marker: '#2E9E6B', markerSelected: '#2E9E6B' },
    map: { background: '#F2F2F7', water: '#BFE0F7', park: '#D6EBD8', roadMajor: '#FFFFFF', roadMajorAlt: '#FFE3A8', roadMinor: '#FFFFFF', roadCase: '#D8D8DE', label: '#1D1D1F', labelHalo: '#FFFFFF', poi: '#2E9E6B', block: '#ECECF1' },
  },
  {
    id: 'sunset-ridge', name: '落日山脊', enName: 'Sunset Ridge', mode: 'dark', status: 'coming', description: '暖橙落日与山脊剪影，敬请期待。',
    swatch: ['#1A0E14', '#2B1620', '#FFE8D6', '#FF8A4C', '#FFD45E'],
    tokens: { bg: '#1A0E14', panel: '#2B1620', text: '#FFE8D6', muted: '#D0A996', accent: '#FFD45E', caution: '#FF8A4C', border: '#FFD45E', radius: '22px' },
    globe: { oceanLight: '#5B3A4A', oceanDeep: '#2A1626', landLight: '#C9774E', landDark: '#7A3F3A', landEdge: '#FFD45E', graticule: '#FFE8D6', stageBg: '#2B1620', sun: '#FFD45E', hill1: '#5A2A3A', hill2: '#341A2A', ink: '#FFD45E', marker: '#FF8A4C', markerSelected: '#FFD45E' },
    map: { background: '#1A0E14', water: '#3A2233', park: '#4A2A3A', roadMajor: '#FF8A4C', roadMajorAlt: '#FFD45E', roadMinor: '#3A1E2A', roadCase: '#FFD45E', label: '#FFE8D6', labelHalo: '#1A0E14', poi: '#FF8A4C', block: '#241420' },
  },
  {
    id: 'acid-cargo', name: '酸感机能', enName: 'Acid Cargo', mode: 'light', status: 'coming', description: '酸性黄绿与机能标签排版，敬请期待。',
    swatch: ['#F4F7E8', '#FFFFFF', '#101410', '#CCFF33', '#FF5C39'],
    tokens: { bg: '#F4F7E8', panel: '#FFFFFF', text: '#101410', muted: '#55604F', accent: '#CCFF33', caution: '#FF5C39', border: '#101410', radius: '14px' },
    globe: { oceanLight: '#CFE8C0', oceanDeep: '#7FBF8A', landLight: '#E6FF9A', landDark: '#9FD356', landEdge: '#101410', graticule: '#FFFFFF', stageBg: '#DCEBC8', sun: '#CCFF33', hill1: '#B7E06A', hill2: '#6D9E3F', ink: '#101410', marker: '#FF5C39', markerSelected: '#CCFF33' },
    map: { background: '#F4F7E8', water: '#BFE0DC', park: '#D7F59A', roadMajor: '#FF5C39', roadMajorAlt: '#CCFF33', roadMinor: '#FFFFFF', roadCase: '#101410', label: '#101410', labelHalo: '#FFFFFF', poi: '#FF5C39', block: '#E8EFDA' },
  },
  {
    id: 'editorial-zine', name: '山野杂志', enName: 'Editorial Zine', mode: 'light', status: 'coming', description: '纸张米白与杂志衬线排版，敬请期待。',
    swatch: ['#F3EDE0', '#FFFCF4', '#1C1A16', '#D95D39', '#5E7A52'],
    tokens: { bg: '#F3EDE0', panel: '#FFFCF4', text: '#1C1A16', muted: '#6B6255', accent: '#D95D39', caution: '#5E7A52', border: '#1C1A16', radius: '8px' },
    globe: { oceanLight: '#C9D9DE', oceanDeep: '#7FA3B0', landLight: '#C9D8A6', landDark: '#7C9A62', landEdge: '#1C1A16', graticule: '#FFFCF4', stageBg: '#DDE6E3', sun: '#D95D39', hill1: '#A8BE8E', hill2: '#5E7A52', ink: '#1C1A16', marker: '#D95D39', markerSelected: '#D95D39' },
    map: { background: '#F3EDE0', water: '#C9DDE2', park: '#C9D8A6', roadMajor: '#D95D39', roadMajorAlt: '#E1C16B', roadMinor: '#FFFCF4', roadCase: '#1C1A16', label: '#1C1A16', labelHalo: '#FFFCF4', poi: '#D95D39', block: '#E8E0D0' },
  },
  {
    id: 'clay-pop', name: '泡泡森林', enName: 'Clay Pop', mode: 'light', status: 'coming', description: '黏土质感与圆润泡泡造型，敬请期待。',
    swatch: ['#EDF7E4', '#FFFFFF', '#20361F', '#8ED36A', '#FFB56B'],
    tokens: { bg: '#EDF7E4', panel: '#FFFFFF', text: '#20361F', muted: '#5A7258', accent: '#8ED36A', caution: '#FFB56B', border: '#20361F', radius: '30px' },
    globe: { oceanLight: '#BFE6D8', oceanDeep: '#7FC2B0', landLight: '#C8EFA6', landDark: '#8ED36A', landEdge: '#20361F', graticule: '#FFFFFF', stageBg: '#D8F0DC', sun: '#FFB56B', hill1: '#A7DE8A', hill2: '#6FAF5A', ink: '#20361F', marker: '#FFB56B', markerSelected: '#8ED36A' },
    map: { background: '#EDF7E4', water: '#BFE6E0', park: '#C8EFA6', roadMajor: '#FFB56B', roadMajorAlt: '#FFE08A', roadMinor: '#FFFFFF', roadCase: '#20361F', label: '#20361F', labelHalo: '#FFFFFF', poi: '#FFB56B', block: '#E0F1D8' },
  },
];

export const DEFAULT_THEME_ID: ThemeId = 'alpine-pop';

export function getTheme(id: string | undefined | null): ThemeDefinition {
  return THEMES.find((item) => item.id === id) || THEMES[0];
}
