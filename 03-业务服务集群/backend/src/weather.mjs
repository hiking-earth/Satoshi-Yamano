/**
 * 天气窗口模块（weather.mjs）
 * 职责：代理并规范化 Open-Meteo 公开预报接口，为行前规划提供天气窗口、风险阈值与数据来源；
 * 接口失败或超时时返回明确的“不确定/不可用”状态，不做静默降级或编造数据。
 */
const CACHE_TTL_MS = 10 * 60 * 1000;
const cache = new Map();

const WEATHER_TEXT = {
  0: '晴', 1: '少云', 2: '多云', 3: '阴', 45: '雾', 48: '雾凇',
  51: '小毛毛雨', 53: '毛毛雨', 55: '强毛毛雨', 61: '小雨', 63: '中雨', 65: '大雨',
  71: '小雪', 73: '中雪', 75: '大雪', 80: '阵雨', 81: '中等阵雨', 82: '强阵雨',
  95: '雷暴', 96: '雷暴伴冰雹', 99: '强雷暴伴冰雹',
};
const describeCode = (code) => WEATHER_TEXT[code] || '未知天气';

const round = (v, d = 1) => Number(Number(v).toFixed(d));

/** 根据单日预报评估风险提示（阈值可配置，MVP 先使用保守固定阈值）。 */
export function evaluateDayRisk(day) {
  const warnings = [];
  if (day.weatherCode >= 95) warnings.push('雷暴天气：避免山脊、裸露高地与水上活动');
  if (day.precipitationMm >= 20) warnings.push('强降水：注意山洪、落石与湿滑，必要时改线或取消');
  if (day.windMaxKmh >= 38) warnings.push('大风：山脊与高处风险高，注意保暖与行进稳定');
  if (day.tempMaxC >= 35) warnings.push('高温：减少正午活动，备足饮水与防暑');
  if (day.tempMinC <= -5) warnings.push('严寒：注意分层保暖与防冻伤');
  return warnings;
}

/**
 * 获取指定坐标未来 7 天天气窗口；并给出出发日期的逐日建议。
 * @param {{lat:number, lon:number, date?:string}} params
 */
export async function fetchWeatherWindow({ lat, lon, date = '' }) {
  if (process.env.WEATHER_OFFLINE === '1') {
    return { available: false, source: 'Open-Meteo', reason: '离线测试模式', fetchedAt: new Date().toISOString(), uncertainty: '测试环境未请求天气接口。' };
  }
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) {
    return { available: false, source: 'Open-Meteo', reason: '缺少有效坐标', uncertainty: '无法获取天气，请以当地气象部门信息为准' };
  }
  const key = `${lat.toFixed(2)},${lon.toFixed(2)}`;
  const cached = cache.get(key);
  const now = Date.now();
  if (cached && now - cached.at < CACHE_TTL_MS) {
    return selectTargetDay(cached.data, date);
  }

  const endpoint = new URL('https://api.open-meteo.com/v1/forecast');
  endpoint.searchParams.set('latitude', String(lat));
  endpoint.searchParams.set('longitude', String(lon));
  endpoint.searchParams.set('daily', 'weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max');
  endpoint.searchParams.set('timezone', 'auto');
  endpoint.searchParams.set('forecast_days', '7');

  try {
    const response = await fetch(endpoint, { signal: AbortSignal.timeout(4500), headers: { 'User-Agent': 'Shanyezhitu/0.0.1' } });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const payload = await response.json();
    const daily = payload.daily || {};
    const days = (daily.time || []).map((day, index) => ({
      date: day,
      weatherCode: daily.weather_code?.[index] ?? 0,
      weather: describeCode(daily.weather_code?.[index] ?? 0),
      tempMaxC: round(daily.temperature_2m_max?.[index] ?? 0),
      tempMinC: round(daily.temperature_2m_min?.[index] ?? 0),
      precipitationMm: round(daily.precipitation_sum?.[index] ?? 0),
      windMaxKmh: round(daily.wind_speed_10m_max?.[index] ?? 0),
    })).map((day) => ({ ...day, risks: evaluateDayRisk(day) }));
    if (!days.length) throw new Error('empty daily forecast');
    const data = { available: true, source: 'Open-Meteo', fetchedAt: new Date().toISOString(), days };
    cache.set(key, { at: now, data });
    return selectTargetDay(data, date);
  } catch (error) {
    return {
      available: false,
      source: 'Open-Meteo',
      reason: error?.name === 'TimeoutError' ? '天气接口超时' : String(error?.message || error),
      fetchedAt: new Date().toISOString(),
      uncertainty: '天气数据暂不可用或已过期；请以当地气象部门与现场信息为准。',
    };
  }
}

/** 从 7 天窗口中选取出发日或前 3 天作为建议窗口。 */
function selectTargetDay(data, date) {
  const days = data.days;
  let target = null;
  if (date) target = days.find((day) => day.date === date) || null;
  const windowDays = days.slice(0, 3);
  const warnings = target ? target.risks : windowDays.flatMap((day) => day.risks.map((risk) => `${day.date}：${risk}`));
  return {
    ...data,
    targetDate: date || null,
    target,
    window: windowDays,
    warnings: [...new Set(warnings)].slice(0, 6),
    note: date && !target ? `出发日期 ${date} 不在未来 7 天预报窗口内，临近出发时请重新查看天气。` : '天气为模型预报，存在不确定性；出行前请复核官方预警。',
  };
}
