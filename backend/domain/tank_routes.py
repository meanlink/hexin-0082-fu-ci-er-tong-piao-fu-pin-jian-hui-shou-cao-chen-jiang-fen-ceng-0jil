from fastapi import APIRouter,Depends

from core.access import allow
from core.db import transaction
from domain import depth_rounds,groups
from domain.contracts import DepthInput

router=APIRouter(tags=["Puzzle assets and tank sightings"])


@router.get("/float-groups")
def list_groups(_user=Depends(allow())):
    with transaction() as conn:
        return conn.execute("SELECT * FROM float_groups ORDER BY code").fetchall()


@router.get("/float-groups/{key}")
def group(key:int,_user=Depends(allow())):
    with transaction() as conn:
        return {**groups.get(conn,key),"pieces":groups.members(conn,key),"receipt":groups.receipt(conn,key)}


@router.post("/float-groups/{key}/rounds",status_code=202)
def scan(key:int,body:DepthInput,user=Depends(allow("operator"))):
    with transaction() as conn:
        return depth_rounds.request(conn,key,body,user["id"])
