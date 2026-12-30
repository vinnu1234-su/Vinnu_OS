from datetime import datetime
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email_or_phone: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=256)


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=12, max_length=128)


class PasswordResetOtpRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=5, max_length=320)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        email = value.strip().casefold()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValueError("Enter a valid email address")
        return email


class PasswordResetCompleteRequest(PasswordResetOtpRequest):
    otp: str = Field(min_length=6, max_length=6)
    new_password: str = Field(min_length=12, max_length=128)

    @field_validator("otp")
    @classmethod
    def validate_otp(cls, value: str) -> str:
        if not value.isdigit():
            raise ValueError("OTP must contain exactly six digits")
        return value


class UserSummary(BaseModel):
    user_id: str
    full_name: str
    email: str | None
    phone_number: str | None


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    must_change_password: bool
    user: UserSummary
    roles: list[str]
    permissions: list[str]


class CurrentUserResponse(BaseModel):
    user: UserSummary
    roles: list[str]
    permissions: list[str]
    must_change_password: bool


class MessageResponse(BaseModel):
    message: str


class EmployeeCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=1, max_length=150)
    email: str | None = Field(default=None, max_length=320)
    phone_number: str | None = Field(default=None, max_length=32)
    initial_password: str = Field(min_length=12, max_length=128)
    role_names: list[str] = Field(min_length=1, max_length=30)

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str) -> str:
        return value.strip()

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        email = value.strip().casefold()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValueError("Enter a valid email address")
        return email

    @field_validator("phone_number")
    @classmethod
    def clean_phone_number(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        digits = re.sub(r"\D", "", value)
        if not 7 <= len(digits) <= 15:
            raise ValueError("Phone number must contain 7 to 15 digits")
        return digits

    @field_validator("role_names")
    @classmethod
    def clean_role_names(cls, values: list[str]) -> list[str]:
        cleaned = list(dict.fromkeys(value.strip() for value in values if value.strip()))
        if not cleaned:
            raise ValueError("At least one role is required")
        return cleaned

    @model_validator(mode="after")
    def require_login_contact(self):
        if not self.email and not self.phone_number:
            raise ValueError("Provide an email address, phone number, or both")
        if not self.full_name.strip():
            raise ValueError("Full name cannot be blank")
        return self


class EmployeeUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=1, max_length=150)
    email: str | None = Field(default=None, max_length=320)
    phone_number: str | None = Field(default=None, max_length=32)
    is_active: bool | None = None

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Full name cannot be blank")
        return cleaned

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        email = value.strip().casefold()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValueError("Enter a valid email address")
        return email

    @field_validator("phone_number")
    @classmethod
    def clean_phone_number(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        digits = re.sub(r"\D", "", value)
        if not 7 <= len(digits) <= 15:
            raise ValueError("Phone number must contain 7 to 15 digits")
        return digits

    @model_validator(mode="after")
    def require_at_least_one_change(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        return self


class EmployeeRolesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role_names: list[str] = Field(min_length=1, max_length=30)

    @field_validator("role_names")
    @classmethod
    def clean_role_names(cls, values: list[str]) -> list[str]:
        cleaned = list(dict.fromkeys(value.strip() for value in values if value.strip()))
        if not cleaned:
            raise ValueError("At least one role is required")
        return cleaned


class EmployeeResponse(BaseModel):
    user_id: str
    full_name: str
    email: str | None
    phone_number: str | None
    is_active: bool
    must_change_password: bool
    role_names: list[str]
    created_at_utc: datetime
    last_login_at_utc: datetime | None


class EmployeeListResponse(BaseModel):
    items: list[EmployeeResponse]
    offset: int
    limit: int


class RoleCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role_name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    permission_codes: list[str] = Field(default_factory=list, max_length=100)

    @field_validator("role_name")
    @classmethod
    def clean_role_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Role name cannot be blank")
        return cleaned

    @field_validator("permission_codes")
    @classmethod
    def clean_permission_codes(cls, values: list[str]) -> list[str]:
        return list(dict.fromkeys(value.strip() for value in values if value.strip()))


class RolePermissionsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    permission_codes: list[str] = Field(max_length=100)

    @field_validator("permission_codes")
    @classmethod
    def clean_permission_codes(cls, values: list[str]) -> list[str]:
        return list(dict.fromkeys(value.strip() for value in values if value.strip()))


class RoleResponse(BaseModel):
    role_id: int
    role_name: str
    description: str | None
    is_system_role: bool
    is_active: bool
    deleted_at_utc: datetime | None = None
    permission_codes: list[str]


class RoleStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: bool


class PermissionCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    permission_code: str = Field(min_length=3, max_length=150)
    description: str | None = Field(default=None, max_length=500)

    @field_validator("permission_code")
    @classmethod
    def clean_permission_code(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not cleaned:
            raise ValueError("Permission code cannot be blank")
        return cleaned


class PermissionResponse(BaseModel):
    permission_id: int
    permission_code: str
    description: str | None
    is_active: bool
