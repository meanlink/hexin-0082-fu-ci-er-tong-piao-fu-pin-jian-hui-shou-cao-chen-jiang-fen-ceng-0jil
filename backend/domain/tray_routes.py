from fastapi import APIRouter,Depends

from core.access import allow
from core.db import transaction
from domain import depth_store,trays
from domain.contracts import TrayInput

router=APIRouter(tags=["Retrieval maps and counted trays"])


@router.get("/depth-rounds/{key}")
def row(key:int,_user=Depends(allow())):
    with transaction() as conn:
        return depth_store.detail(conn,key)


@router.post("/depth-rounds/{key}/tallies",status_code=201)
def verify(key:int,body:TrayInput,user=Depends(allow("admin"))):
    with transaction() as conn:
        return trays.check(conn,key,body,user["id"])
