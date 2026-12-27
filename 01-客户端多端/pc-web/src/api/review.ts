/** 登录会话内的审核 API。管理数据只驻留当前页面内存，不进入公开目录缓存。 */
import {get,post,put} from './http'
import {withQuery} from '@/services/nav'
import type {CatalogRow,GeoPoint} from '@/types'
const root='/api/admin/route-reviews'
export type Identity={role:'reviewer'|'admin';reviewer:string}
export type Part='basic'|'position'|'geometry'|'review'
export interface ReviewItem extends CatalogRow{
  state:string;batch:string;expiresAt:string;assignee:string;updated:string;warnings:string[]
}
export interface Queue{total:number;scopeTotal:number;examples:number;stats:Record<string,number>;batches:string[];sports:Record<string,string>;items:ReviewItem[]}
export type Log={id:number;record:string;batch:string;actor:string;version:number;action:string;part:string;created:string;reason:string;diff:Record<string,unknown[]>;seq?:number}
export interface Snapshot extends CatalogRow{batch:string;blocked:string[];segments:GeoPoint[][];planning:Record<string,unknown>}
export type Proof=Record<string,any>
export interface ReviewDetail{
  original:Snapshot;current:Snapshot;version:number;state:string;workflow:string;assignee:string;expiresAt:string
  drafts:Partial<Record<Part,Proof>>;effective:Partial<Record<Part,Proof>>
  history:Log[];historyTotal:number;fields:Record<string,string>;flags:string[];activity?:string
  changes:{seq:number;kind:string;active:number}[];sources:{label:string;url:string;recordId:string;collectedAt?:string}[]
}
export type Impact={previewId:string;after:Snapshot;diff:Log['diff'];metrics:Proof}
const url=(key:string)=>root+'/'+encodeURIComponent(key)
export const permissions=()=>get<Identity>(root+'/me')
export const queue=(params:Record<string,string|number>)=>get<Queue>(withQuery(root,params))
export const history=(params:Record<string,string|number>)=>get<{items:Log[];total:number}>(withQuery(root+'/history',params))
export const detail=(key:string,departure='')=>get<ReviewDetail>(withQuery(url(key),{departure}))
export const preview=(key:string,data:Proof)=>post<Impact>(url(key)+'/preview',data)
export async function write(key:string,data:Proof){
  const path=url(key)
  const result=data.action==='draft'?await put(path+'/draft',data):await post(path+(data.action==='undo'?'/undo':'/decision'),data)
  if(['approve','undo','pause','resume'].includes(data.action)){
    try{
      for(const k of uni.getStorageSync('catalog-pages')||[])if(/^catalog-[^:]+:\/api\/catalog/.test(k))uni.removeStorageSync(k)
      uni.removeStorageSync('catalog-pages')
    }catch{ /* 页面恢复时始终联网复核 */ }
  }
  return result
}
