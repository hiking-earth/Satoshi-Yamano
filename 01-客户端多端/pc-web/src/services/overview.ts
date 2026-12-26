/** 总览路线身份、异步详情与坐标校验。只接收公共路线或明确的旧记录坐标。 */
import type { AgentRecommendationRoute, GeoPoint, Route, WeatherWindow } from '../types'

export function validPoint(p?: GeoPoint | null): p is GeoPoint {
  return !!p && Number.isFinite(p.lat) && Math.abs(p.lat)<=90 && Number.isFinite(p.lon) && Math.abs(p.lon)<=180
}
export function trackOf(r: Route){
  return r.track && r.track.length >= 3 && r.track.every(validPoint) ? r.track : []
}
export function weatherFor(w?: WeatherWindow, id?:string){
  return id && w?.targetRouteId === id ? w : undefined
}
export function firstCandidate(items:AgentRecommendationRoute[], id?:string){
  const valid = items.filter(i => i.inLibrary && i.routeId)
  return valid.find(i => i.routeId === id) || valid[0]
}
export function routeReader(fetchRoute:(id:string)=>Promise<{route:Route}>){
  const cache=new Map<string,Promise<Route>>()
  let sequence=0
  function read(id:string, supplied?:Route){
    if(supplied?.id===id && trackOf(supplied).length) cache.set(id,Promise.resolve(supplied))
    if(!cache.has(id)){
      const pending=fetchRoute(id).then(({route})=>{
        if(!route || route.id!==id) throw Error('路线不存在或已下线')
        return route
      }).catch(err=>{
        if(cache.get(id)===pending) cache.delete(id)
        throw err
      })
      cache.set(id,pending)
    }
    return cache.get(id)!
  }
  return {
    read,
    cancel(){sequence++},
    async select(id:string, supplied?:Route){
      const ticket=++sequence
      try{
        const route=await read(id,supplied)
        if(ticket===sequence) return route
      } catch(error){ if(ticket===sequence) throw error }
    }
  }
}
