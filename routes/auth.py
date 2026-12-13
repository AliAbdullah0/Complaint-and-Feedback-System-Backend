from fastapi import APIRouter, Header, HTTPException, Depends
from database import get_prisma
from auth import hash_password, verify_password, create_session, delete_session, get_user_by_token
from models import UserLogin, UserSignup, UserResponse

router = APIRouter()

async def get_current_user(authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header required")
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid token format")
    token = authorization[7:]
    user = await get_user_by_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user

@router.post("/signup")
async def signup(credentials: UserSignup):
    prisma = get_prisma()
    
    # Generate email if not provided
    email = credentials.email or f"{credentials.name.lower().replace(' ', '.')}@university.edu"
    
    # Generate student_id if not provided
    student_id = credentials.student_id or f"ST{1000}"
    
    # Check if user already exists
    existing_user = await prisma.user.find_unique(where={"email": email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create new student user
    password_hash = hash_password(credentials.password)
    user = await prisma.user.create({
        "email": email,
        "password_hash": password_hash,
        "role": "student",
        "student_id": student_id,
        "name": credentials.name,
    })
    
    # Create session and return token
    token = await create_session(user.id)
    
    return {
        "token": token,
        "user": {
            "id": user.id,
            "email": user.email,
            "role": user.role,
            "student_id": user.student_id,
            "name": user.name,
            "department_id": user.department_id
        }
    }

@router.post("/login")
async def login(credentials: UserLogin):
    prisma = get_prisma()
    user = await prisma.user.find_unique(where={"email": credentials.email})
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    if not verify_password(credentials.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    token = await create_session(user.id)
    
    return {
        "token": token,
        "user": {
            "id": user.id,
            "email": user.email,
            "role": user.role,
            "student_id": user.student_id,
            "name": user.name,
            "department_id": user.department_id
        }
    }

@router.post("/logout")
async def logout(authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header required")
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid token format")
    token = authorization[7:]
    await delete_session(token)
    return {"message": "Logged out successfully"}

@router.get("/me")
async def me(current_user = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "role": current_user.role,
        "student_id": current_user.student_id,
        "name": current_user.name,
        "department_id": current_user.department_id
    }
