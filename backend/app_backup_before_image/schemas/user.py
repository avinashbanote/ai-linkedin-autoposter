from pydantic import BaseModel, EmailStr, ConfigDict


# ==========================================================
# REGISTER
# ==========================================================

class UserRegister(BaseModel):

    name: str

    email: EmailStr

    password: str


# ==========================================================
# LOGIN
# ==========================================================

class UserLogin(BaseModel):

    email: EmailStr

    password: str


# ==========================================================
# USER RESPONSE
# ==========================================================

class UserResponse(BaseModel):

    id: int

    name: str

    email: EmailStr

    model_config = ConfigDict(
        from_attributes=True
    )


# ==========================================================
# TOKEN RESPONSE
# ==========================================================

class TokenResponse(BaseModel):

    access_token: str

    token_type: str = "bearer"

    user: UserResponse