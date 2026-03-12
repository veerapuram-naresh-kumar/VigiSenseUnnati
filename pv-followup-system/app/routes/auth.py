from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta, datetime
from app.models.user import UserCreate, User, Token
from app.services.auth_service import (
    get_password_hash, verify_password,
    create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES, get_current_user
)
from app.database.mongodb import get_database

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=User)
async def register(user_data: UserCreate):
    db = get_database()
    if await db["users"].find_one({"email": user_data.email}):
        raise HTTPException(status_code=400, detail="Email already registered")

    raw = user_data.model_dump()
    raw_password = raw.pop("password")
    raw["hashed_password"] = get_password_hash(raw_password)
    raw["is_active"]  = True
    raw["created_at"] = datetime.utcnow()

    result = await db["users"].insert_one(raw)
    return User(
        id          = str(result.inserted_id),
        name        = user_data.name,
        email       = user_data.email,
        role        = user_data.role,
        hospital_id = user_data.hospital_id,
        department  = user_data.department,
        phone       = user_data.phone,
    )

@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    db = get_database()
    
    user_doc = await db["users"].find_one({"email": form_data.username})
    if not user_doc or not verify_password(form_data.password, user_doc["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user_doc["email"], "role": user_doc["role"]}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

# Example protected route to demonstrate get_current_user functionality
@router.get("/me", response_model=User)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user
