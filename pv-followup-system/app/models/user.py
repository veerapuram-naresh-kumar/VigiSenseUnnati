from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum
from datetime import datetime

class RoleEnum(str, Enum):
    doctor          = "doctor"
    analyst         = "analyst"
    safety_analyst  = "safety_analyst"   # monitors all signals + reports
    admin           = "admin"

class UserCreate(BaseModel):
    name:        str         = Field(...)
    email:       str         = Field(...)
    password:    str         = Field(...)
    role:        RoleEnum    = Field(...)
    hospital_id: Optional[str] = None
    department:  Optional[str] = None
    phone:       Optional[str] = None

class UserInDB(BaseModel):
    id:              Optional[str]  = None
    name:            str
    email:           str
    hashed_password: str
    role:            RoleEnum
    hospital_id:     Optional[str]  = None
    department:      Optional[str]  = None
    phone:           Optional[str]  = None
    is_active:       bool           = True
    created_at:      Optional[datetime] = None

class User(BaseModel):
    id:          str
    name:        str
    email:       str
    role:        RoleEnum
    hospital_id: Optional[str] = None
    department:  Optional[str] = None
    phone:       Optional[str] = None

class Token(BaseModel):
    access_token: str
    token_type:   str

class TokenData(BaseModel):
    email: Optional[str]     = None
    role:  Optional[RoleEnum] = None
