/** 路线库可分享的查询状态。列表、地图和离线缓存使用同一参数顺序，不携带其他页面的参数。 */
export const keys=['sport','kind','entryType','source','mapInfo','status','region','difficulty','hours','distance','group','capability','q'] as const
export type Filters=Record<typeof keys[number],string>
export function readFilters(params:Record<string,string>={}):Filters{
  const f={} as Filters
  for(const k of keys) f[k]=(params[k]||'').trim()
  if(params.legacy==='1') f.source='demo'
  if(!f.sport && params.activity) f.sport=({徒步登山:'hiking',骑行:'cycling',自驾:'driving',滑雪:'skiing',越野跑:'trailRunning',攀岩:'climbing',水上:'surfing'} as Record<string,string>)[params.activity] || ''
  return f
}
export const pageSize=12
export function catalogPageCount(total:number){return Math.ceil(total/pageSize)}
// 先检查完整字符串再转数值，避免 parseInt 截断小数、指数和粘贴的混合文本。
export function parsePage(value:string,limit:number){
  if(!/^[0-9]+$/.test(value))return 0
  const n=Number(value)
  return Number.isSafeInteger(n) && n>=1 && n<=limit ? n : 0
}
export function restoreCatalog(params:Record<string,string>){
  const positive=(v:string)=>parsePage(v,Number.MAX_SAFE_INTEGER)
  return {filters:readFilters(params),page:positive(params.page)||1,scroll:positive(params.scroll)}
}
export function changeSport(f:Filters,next:string,kinds:string[]){
  const sport=f.sport===next?'':next
  const reset=!!sport && !!f.kind && !kinds.includes(f.kind)
  const groupKinds:Record<string,string[]>={routes:['route','itinerary'],land:['peak','crag'],dive:['diveSite']}
  const resetGroup=!!sport && !!f.group && !kinds.some(k=>groupKinds[f.group]?.includes(k))
  const diving=!!sport && sport!=='diving' && (f.sport==='diving' || f.kind==='diveSite' || !!f.entryType)
  return {...f,sport,entryType:diving?'':f.entryType,
    region:diving?'':f.region,difficulty:diving?'':f.difficulty,kind:reset?'':f.kind,group:resetGroup?'':f.group}
}

/** 仅翻译来源等级，不能据此决定规划资格或潜水资质。 */
export function sourceLabel(value:string){
  return ({beginner:'初级',intermediate:'中级',advanced:'高级',boat:'船潜',shore:'岸潜',both:'岸潜 / 船潜',
    mild:'较弱',moderate:'中等',variable:'多变',none:'无明显水流',strong:'较强'} as Record<string,string>)[value] || value
}
