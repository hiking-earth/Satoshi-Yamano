"""仅限有效账号会话的审查 API。服务端 ID 白名单默认关闭，客户端不能声明角色。"""
import os
from datetime import date
from typing import Literal
from fastapi import APIRouter, Depends, Request, Query
from ..deps import require_user,get_settings
from ..errors import ApiError
from ..services import route_review as service
from .catalog import filters, matches




def authorized(request:Request):
    user,_=require_user(request)
    uid=user["id"]
    for key,role in (("ROUTE_ADMIN_IDS","admin"),("ROUTE_REVIEWER_IDS","reviewer")):
        if uid and uid in {v.strip() for v in os.getenv(key,"").split(",")}:
            return {"id":uid,"role":role}
    raise ApiError(403,"REVIEW_FORBIDDEN","此账号没有路线审查权限")


router=APIRouter(prefix="/api/admin/route-reviews",tags=["route-review"],dependencies=[Depends(authorized)])


@router.get("/me")
def identity(user=Depends(authorized)):
    return {"role":user["role"],"reviewer":user["id"][-8:]}


@router.get("")
def queue(request:Request,section:Literal["routes","places"]="routes", batch:str="",
          state:Literal["","pending","working","submitted","returned","approved","rejected","expired","paused","expiring"]="",
          coordinate:Literal["","verified","reference","unavailable"]="",
          track:Literal["","none","gpsRecorded","mappedGeometry"]="",
          planning:Literal["","yes","no"]="",reviewer:str="",since:date|None=None,
          page:int=Query(1,ge=1),limit:int=20,f:dict=Depends(filters),user=Depends(authorized)):
    if limit not in (20,50):
        raise ApiError(400,"INVALID_LIMIT","每页仅支持 20 或 50 条")
    params=dict(section=section,batch=batch,state=state,coordinate=coordinate,track=track,
                planning=planning,reviewer=reviewer,since=str(since or ""),page=page,limit=limit)
    return service.queue(get_settings(request).data_dir,params,f,matches)


@router.get("/history")
def history(request:Request,record:str="",batch:str="",page:int=Query(1,ge=1),
            limit:int=Query(20,ge=1,le=50),user=Depends(authorized)):
    with service.transaction(get_settings(request).data_dir) as db:
        return service.history_rows(db,record,batch,page,limit)


@router.get("/{key}")
def detail(request:Request,key:str,departure:date|None=None,user=Depends(authorized)):
    return service.details(get_settings(request).data_dir,key,str(departure or ""))


def execute(request,key,body,user,endpoint):
    if endpoint!="preview" and {"draft":"draft","undo":"undo"}.get(body.action,"decision")!=endpoint:
        raise ApiError(400,"INVALID_ACTION","操作与接口不匹配")
    try:
        return service.process(get_settings(request).data_dir,key,body,user,endpoint=="preview")
    except (ValueError,TypeError,OverflowError,KeyError) as exc:
        raise ApiError(400,"INVALID_REVIEW",str(exc)[:350] if isinstance(exc,ValueError) else "请检查核验字段、格式及数值") from exc


@router.put("/{key}/draft")
def draft(request:Request,key:str,body:service.Decision,user=Depends(authorized)):
    return execute(request,key,body,user,"draft")


@router.post("/{key}/preview")
def preview(request:Request,key:str,body:service.Decision,user=Depends(authorized)):
    return execute(request,key,body,user,"preview")


@router.post("/{key}/decision")
def decision(request:Request,key:str,body:service.Decision,user=Depends(authorized)):
    return execute(request,key,body,user,"decision")


@router.post("/{key}/undo")
def undo(request:Request,key:str,body:service.Decision,user=Depends(authorized)):
    return execute(request,key,body,user,"undo")
