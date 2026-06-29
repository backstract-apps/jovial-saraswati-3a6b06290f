from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class AdminUsers(BaseModel):
    username: str
    password_hash: str
    role: str
    created_at_dt: Optional[Any]=None


class ReadAdminUsers(BaseModel):
    username: str
    password_hash: str
    role: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Bookings(BaseModel):
    reference_id: str
    customer_id: Optional[Union[int, float]]=None
    plan_id: Optional[Union[int, float]]=None
    preferred_date_dt: Optional[Any]=None
    preferred_time_slot: Optional[str]=None
    status: str
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadBookings(BaseModel):
    reference_id: str
    customer_id: Optional[Union[int, float]]=None
    plan_id: Optional[Union[int, float]]=None
    preferred_date_dt: Optional[Any]=None
    preferred_time_slot: Optional[str]=None
    status: str
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Customers(BaseModel):
    name: str
    mobile: str
    email: Optional[str]=None
    address: Optional[str]=None
    pincode: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadCustomers(BaseModel):
    name: str
    mobile: str
    email: Optional[str]=None
    address: Optional[str]=None
    pincode: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Plans(BaseModel):
    name: str
    price_per_month: float
    speed_mbps: int
    data_limit: Optional[str]=None
    validity_days: Optional[Union[int, float]]=None
    ott_benefits: Optional[str]=None
    installation_charge: Optional[float]=None
    is_active: int
    is_popular: int
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadPlans(BaseModel):
    name: str
    price_per_month: float
    speed_mbps: int
    data_limit: Optional[str]=None
    validity_days: Optional[Union[int, float]]=None
    ott_benefits: Optional[str]=None
    installation_charge: Optional[float]=None
    is_active: int
    is_popular: int
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class ServiceAreas(BaseModel):
    pincode: str
    city: Optional[str]=None
    state: Optional[str]=None
    is_serviceable: int
    created_at_dt: Optional[Any]=None


class ReadServiceAreas(BaseModel):
    pincode: str
    city: Optional[str]=None
    state: Optional[str]=None
    is_serviceable: int
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostCustomers(BaseModel):
    name: str = Field(..., max_length=100)
    mobile: str = Field(..., max_length=15)
    email: Optional[str]=None
    address: Optional[str]=None
    pincode: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutCustomersId(BaseModel):
    id: str = Field(..., max_length=100)
    name: str = Field(..., max_length=100)
    mobile: str = Field(..., max_length=15)
    email: Optional[str]=None
    address: Optional[str]=None
    pincode: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAdminUsers(BaseModel):
    username: str = Field(..., max_length=50)
    password_hash: str = Field(..., max_length=255)
    role: str = Field(..., max_length=20)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAdminUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    username: str = Field(..., max_length=50)
    password_hash: str = Field(..., max_length=255)
    role: str = Field(..., max_length=20)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostBookings(BaseModel):
    reference_id: str = Field(..., max_length=50)
    customer_id: Optional[int]=None
    plan_id: Optional[int]=None
    preferred_date_dt: Optional[str]=None
    preferred_time_slot: Optional[str]=None
    status: str = Field(..., max_length=20)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutBookingsId(BaseModel):
    id: str = Field(..., max_length=100)
    reference_id: str = Field(..., max_length=50)
    customer_id: Optional[int]=None
    plan_id: Optional[int]=None
    preferred_date_dt: Optional[str]=None
    preferred_time_slot: Optional[str]=None
    status: str = Field(..., max_length=20)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlans(BaseModel):
    name: str = Field(..., max_length=100)
    price_per_month: Any = Field(...)
    speed_mbps: int = Field(...)
    data_limit: Optional[str]=None
    validity_days: Optional[int]=None
    ott_benefits: Optional[str]=None
    installation_charge: Optional[Any]=None
    is_active: int = Field(...)
    is_popular: int = Field(...)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutPlansId(BaseModel):
    id: str = Field(..., max_length=100)
    name: str = Field(..., max_length=100)
    price_per_month: Any = Field(...)
    speed_mbps: Union[int, float] = Field(...)
    data_limit: Optional[str]=None
    validity_days: Optional[Union[int, float]]=None
    ott_benefits: Optional[str]=None
    installation_charge: Optional[Any]=None
    is_active: Union[int, float] = Field(...)
    is_popular: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostServiceAreas(BaseModel):
    pincode: str = Field(..., max_length=10)
    city: Optional[str]=None
    state: Optional[str]=None
    is_serviceable: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutServiceAreasId(BaseModel):
    id: str = Field(..., max_length=100)
    pincode: str = Field(..., max_length=10)
    city: Optional[str]=None
    state: Optional[str]=None
    is_serviceable: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAdminUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_admin_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetCustomersIdQueryParams(BaseModel):
    """Query parameter validation for get_customers_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteCustomersIdQueryParams(BaseModel):
    """Query parameter validation for delete_customers_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAdminUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_admin_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetBookingsIdQueryParams(BaseModel):
    """Query parameter validation for get_bookings_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteBookingsIdQueryParams(BaseModel):
    """Query parameter validation for delete_bookings_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetPlansIdQueryParams(BaseModel):
    """Query parameter validation for get_plans_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeletePlansIdQueryParams(BaseModel):
    """Query parameter validation for delete_plans_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetServiceAreasIdQueryParams(BaseModel):
    """Query parameter validation for get_service_areas_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteServiceAreasIdQueryParams(BaseModel):
    """Query parameter validation for delete_service_areas_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
