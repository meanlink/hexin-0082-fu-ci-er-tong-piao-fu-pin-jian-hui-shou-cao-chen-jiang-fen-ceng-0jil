from fastapi import APIRouter,Depends
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from core.access import allow
from core.db import transaction
from domain import depth_rounds,depth_store,trays
from domain.contracts import NetClaim,TrayInput

router=APIRouter(tags=["Retrieval maps and counted trays"])


@router.get("/depth-rounds/{key}")
def row(key:int,_user=Depends(allow())):
    with transaction() as conn:
        return depth_store.detail(conn,key)


@router.post("/depth-rounds/{key}/net-claims",status_code=201)
def claim(key:int,body:NetClaim,user=Depends(allow("operator","admin"))):
    with transaction() as conn:
        result=depth_rounds.claim_net(conn,key,body,user)
    if result["idempotent"]:
        return JSONResponse(status_code=200,content=jsonable_encoder(result))
    return result


@router.post("/depth-rounds/{key}/tallies",status_code=201)
def verify(key:int,body:TrayInput,user=Depends(allow("admin"))):
    with transaction() as conn:
        return trays.check(conn,key,body,user["id"])
