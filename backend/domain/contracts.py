from typing import Literal

from pydantic import BaseModel,ConfigDict,Field


class Body(BaseModel):
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True,allow_inf_nan=False)


class DepthSample(Body):
    piece_id:int=Field(ge=1)
    depth_cm:float=Field(gt=0,le=200)


class DepthInput(Body):
    round_code:str=Field(pattern=r"^[A-Z0-9-]{3,30}$")
    readings:list[DepthSample]=Field(min_length=2,max_length=40)
    window_count:int=Field(ge=0,le=40)
    urgent_piece_id:int|None=Field(default=None,ge=1)


class NetClaim(Body):
    claim_key:str=Field(min_length=1,max_length=64)


class Item(Body):
    piece_id:int=Field(ge=1)
    bin:Literal["shallow","deep","middle"]


class TrayInput(Body):
    found:list[Item]=Field(min_length=1,max_length=40)
