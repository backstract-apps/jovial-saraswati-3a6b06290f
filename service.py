from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """EoZ-oNzoJ68bmojXvArM5tQbUqOPC9rzMz7S9C-FkJE="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_plans(
    request: Request,
    db: Session,
):

    query = db.query(models.Plans)

    plans_all = query.all()
    plans_all = (
        [new_data.to_dict() for new_data in plans_all] if plans_all else plans_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"plans_all": plans_all},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJuYXppcmtpbmc1ODUzQGdtYWlsLmNvbSIsICJ1c2VyX2lkIjogIjJlOWFmMmJjMTYwNzQ0YjA4M2M5NTdiNDI4YmUxZTQ1IiwgIm9yZ19pZCI6ICJOQSIsICJzdGF0ZSI6ICJzaWdudXAiLCAicm9sZV9uYW1lIjogIk5BIiwgInJvbGVfaWQiOiAiTkEiLCAicGxhbl9pZCI6ICIxMDEiLCAiYWNjb3VudF92ZXJpZmllZCI6ICIxIiwgImFjY291bnRfc3RhdHVzIjogIjAiLCAidXNlcl9uYW1lIjogIk5hemlyS2luZyIsICJzaWdudXBfcXVlc3Rpb24iOiAzLCAidG9rZW5fbGltaXQiOiBudWxsLCAidG9rZW5fdHlwZSI6ICJhY2Nlc3MiLCAiZXhwIjogMTc4MzMzODkwNywgImV4cGlyeV90aW1lIjogMTc4MzMzODkwN3109lfqmPe_-gHljsPKIyAY6qX2kMabgkDTcwx90d26XTrf8lETOc9sy2IcKWVK6K4ZA_TaqYTFyyLgc36X_zMM",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_b92e816b5fcc49bf9ab43e8a4da748bd",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """EoZ-oNzoJ68bmojXvArM5tQbUqOPC9rzMz7S9C-FkJE="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_admin_users(
    request: Request,
    db: Session,
):

    query = db.query(models.AdminUsers)

    admin_users_all = query.all()
    admin_users_all = (
        [new_data.to_dict() for new_data in admin_users_all]
        if admin_users_all
        else admin_users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_users_all": admin_users_all},
    }
    return res


async def get_admin_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AdminUsers)
    query = query.filter(and_(models.AdminUsers.id == id))

    admin_users_one = query.first()

    admin_users_one = (
        (
            admin_users_one.to_dict()
            if hasattr(admin_users_one, "to_dict")
            else vars(admin_users_one)
        )
        if admin_users_one
        else admin_users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_users_one": admin_users_one},
    }
    return res


async def get_service_areas(
    request: Request,
    db: Session,
):

    query = db.query(models.ServiceAreas)

    service_areas_all = query.all()
    service_areas_all = (
        [new_data.to_dict() for new_data in service_areas_all]
        if service_areas_all
        else service_areas_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"service_areas_all": service_areas_all},
    }
    return res


async def get_customers(
    request: Request,
    db: Session,
):

    query = db.query(models.Customers)

    customers_all = query.all()
    customers_all = (
        [new_data.to_dict() for new_data in customers_all]
        if customers_all
        else customers_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"customers_all": customers_all},
    }
    return res


async def get_customers_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Customers)
    query = query.filter(and_(models.Customers.id == id))

    customers_one = query.first()

    customers_one = (
        (
            customers_one.to_dict()
            if hasattr(customers_one, "to_dict")
            else vars(customers_one)
        )
        if customers_one
        else customers_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"customers_one": customers_one},
    }
    return res


async def post_customers(
    request: Request,
    db: Session,
    raw_data: schemas.PostCustomers,
):
    name: str = raw_data.name
    mobile: str = raw_data.mobile
    email: str = raw_data.email
    address: str = raw_data.address
    pincode: str = raw_data.pincode
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "email": email,
        "mobile": mobile,
        "address": address,
        "pincode": pincode,
        "created_at_dt": created_at_dt,
    }
    new_customers = models.Customers(**record_to_be_added)
    db.add(new_customers)
    db.commit()
    db.refresh(new_customers)
    customers_inserted_record = new_customers.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"customers_inserted_record": customers_inserted_record},
    }
    return res


async def put_customers_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutCustomersId,
):
    id: str = raw_data.id
    name: str = raw_data.name
    mobile: str = raw_data.mobile
    email: str = raw_data.email
    address: str = raw_data.address
    pincode: str = raw_data.pincode
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Customers)
    query = query.filter(and_(models.Customers.id == id))
    customers_edited_record = query.first()

    if customers_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "email": email,
            "mobile": mobile,
            "address": address,
            "pincode": pincode,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(customers_edited_record, key, value)

        db.commit()

        db.refresh(customers_edited_record)

        customers_edited_record = (
            customers_edited_record.to_dict()
            if hasattr(customers_edited_record, "to_dict")
            else vars(customers_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"customers_edited_record": customers_edited_record},
    }
    return res


async def delete_customers_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Customers)
    query = query.filter(and_(models.Customers.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        customers_deleted = record_to_delete.to_dict()
    else:
        customers_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"customers_deleted": customers_deleted},
    }
    return res


async def post_admin_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostAdminUsers,
):
    username: str = raw_data.username
    password_hash: str = raw_data.password_hash
    role: str = raw_data.role
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "role": role,
        "username": username,
        "created_at_dt": created_at_dt,
        "password_hash": password_hash,
    }
    new_admin_users = models.AdminUsers(**record_to_be_added)
    db.add(new_admin_users)
    db.commit()
    db.refresh(new_admin_users)
    admin_users_inserted_record = new_admin_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_users_inserted_record": admin_users_inserted_record},
    }
    return res


async def put_admin_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAdminUsersId,
):
    id: str = raw_data.id
    username: str = raw_data.username
    password_hash: str = raw_data.password_hash
    role: str = raw_data.role
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.AdminUsers)
    query = query.filter(and_(models.AdminUsers.id == id))
    admin_users_edited_record = query.first()

    if admin_users_edited_record:
        for key, value in {
            "id": id,
            "role": role,
            "username": username,
            "created_at_dt": created_at_dt,
            "password_hash": password_hash,
        }.items():
            setattr(admin_users_edited_record, key, value)

        db.commit()

        db.refresh(admin_users_edited_record)

        admin_users_edited_record = (
            admin_users_edited_record.to_dict()
            if hasattr(admin_users_edited_record, "to_dict")
            else vars(admin_users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_users_edited_record": admin_users_edited_record},
    }
    return res


async def delete_admin_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AdminUsers)
    query = query.filter(and_(models.AdminUsers.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        admin_users_deleted = record_to_delete.to_dict()
    else:
        admin_users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_users_deleted": admin_users_deleted},
    }
    return res


async def get_bookings(
    request: Request,
    db: Session,
):

    query = db.query(models.Bookings)

    bookings_all = query.all()
    bookings_all = (
        [new_data.to_dict() for new_data in bookings_all]
        if bookings_all
        else bookings_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bookings_all": bookings_all},
    }
    return res


async def get_bookings_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Bookings)
    query = query.filter(and_(models.Bookings.id == id))

    bookings_one = query.first()

    bookings_one = (
        (
            bookings_one.to_dict()
            if hasattr(bookings_one, "to_dict")
            else vars(bookings_one)
        )
        if bookings_one
        else bookings_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bookings_one": bookings_one},
    }
    return res


async def post_bookings(
    request: Request,
    db: Session,
    raw_data: schemas.PostBookings,
):
    reference_id: str = raw_data.reference_id
    customer_id: Union[int, float] = raw_data.customer_id
    plan_id: Union[int, float] = raw_data.plan_id
    preferred_date_dt: str = convert_to_datetime(raw_data.preferred_date_dt)
    preferred_time_slot: str = convert_to_datetime(raw_data.preferred_time_slot)
    status: str = raw_data.status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "status": status,
        "plan_id": plan_id,
        "customer_id": customer_id,
        "reference_id": reference_id,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "preferred_date_dt": preferred_date_dt,
        "preferred_time_slot": preferred_time_slot,
    }
    new_bookings = models.Bookings(**record_to_be_added)
    db.add(new_bookings)
    db.commit()
    db.refresh(new_bookings)
    bookings_inserted_record = new_bookings.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bookings_inserted_record": bookings_inserted_record},
    }
    return res


async def put_bookings_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutBookingsId,
):
    id: str = raw_data.id
    reference_id: str = raw_data.reference_id
    customer_id: Union[int, float] = raw_data.customer_id
    plan_id: Union[int, float] = raw_data.plan_id
    preferred_date_dt: str = convert_to_datetime(raw_data.preferred_date_dt)
    preferred_time_slot: str = convert_to_datetime(raw_data.preferred_time_slot)
    status: str = raw_data.status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Bookings)
    query = query.filter(and_(models.Bookings.id == id))
    bookings_edited_record = query.first()

    if bookings_edited_record:
        for key, value in {
            "id": id,
            "status": status,
            "plan_id": plan_id,
            "customer_id": customer_id,
            "reference_id": reference_id,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "preferred_date_dt": preferred_date_dt,
            "preferred_time_slot": preferred_time_slot,
        }.items():
            setattr(bookings_edited_record, key, value)

        db.commit()

        db.refresh(bookings_edited_record)

        bookings_edited_record = (
            bookings_edited_record.to_dict()
            if hasattr(bookings_edited_record, "to_dict")
            else vars(bookings_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bookings_edited_record": bookings_edited_record},
    }
    return res


async def delete_bookings_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Bookings)
    query = query.filter(and_(models.Bookings.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        bookings_deleted = record_to_delete.to_dict()
    else:
        bookings_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bookings_deleted": bookings_deleted},
    }
    return res


async def get_plans_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Plans)
    query = query.filter(and_(models.Plans.id == id))

    plans_one = query.first()

    plans_one = (
        (plans_one.to_dict() if hasattr(plans_one, "to_dict") else vars(plans_one))
        if plans_one
        else plans_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"plans_one": plans_one},
    }
    return res


async def post_plans(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlans,
):
    name: str = raw_data.name
    price_per_month: float = raw_data.price_per_month
    speed_mbps: Union[int, float] = raw_data.speed_mbps
    data_limit: str = raw_data.data_limit
    validity_days: Union[int, float] = raw_data.validity_days
    ott_benefits: str = raw_data.ott_benefits
    installation_charge: float = raw_data.installation_charge
    is_active: Union[int, float] = raw_data.is_active
    is_popular: Union[int, float] = raw_data.is_popular
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "name": name,
        "is_active": is_active,
        "data_limit": data_limit,
        "is_popular": is_popular,
        "speed_mbps": speed_mbps,
        "ott_benefits": ott_benefits,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "validity_days": validity_days,
        "price_per_month": price_per_month,
        "installation_charge": installation_charge,
    }
    new_plans = models.Plans(**record_to_be_added)
    db.add(new_plans)
    db.commit()
    db.refresh(new_plans)
    plans_inserted_record = new_plans.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"plans_inserted_record": plans_inserted_record},
    }
    return res


async def put_plans_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutPlansId,
):
    id: str = raw_data.id
    name: str = raw_data.name
    price_per_month: float = raw_data.price_per_month
    speed_mbps: Union[int, float] = raw_data.speed_mbps
    data_limit: str = raw_data.data_limit
    validity_days: Union[int, float] = raw_data.validity_days
    ott_benefits: str = raw_data.ott_benefits
    installation_charge: float = raw_data.installation_charge
    is_active: Union[int, float] = raw_data.is_active
    is_popular: Union[int, float] = raw_data.is_popular
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Plans)
    query = query.filter(and_(models.Plans.id == id))
    plans_edited_record = query.first()

    if plans_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "is_active": is_active,
            "data_limit": data_limit,
            "is_popular": is_popular,
            "speed_mbps": speed_mbps,
            "ott_benefits": ott_benefits,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "validity_days": validity_days,
            "price_per_month": price_per_month,
            "installation_charge": installation_charge,
        }.items():
            setattr(plans_edited_record, key, value)

        db.commit()

        db.refresh(plans_edited_record)

        plans_edited_record = (
            plans_edited_record.to_dict()
            if hasattr(plans_edited_record, "to_dict")
            else vars(plans_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"plans_edited_record": plans_edited_record},
    }
    return res


async def delete_plans_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Plans)
    query = query.filter(and_(models.Plans.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        plans_deleted = record_to_delete.to_dict()
    else:
        plans_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"plans_deleted": plans_deleted},
    }
    return res


async def get_service_areas_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ServiceAreas)
    query = query.filter(and_(models.ServiceAreas.id == id))

    service_areas_one = query.first()

    service_areas_one = (
        (
            service_areas_one.to_dict()
            if hasattr(service_areas_one, "to_dict")
            else vars(service_areas_one)
        )
        if service_areas_one
        else service_areas_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"service_areas_one": service_areas_one},
    }
    return res


async def post_service_areas(
    request: Request,
    db: Session,
    raw_data: schemas.PostServiceAreas,
):
    pincode: str = raw_data.pincode
    city: str = raw_data.city
    state: str = raw_data.state
    is_serviceable: Union[int, float] = raw_data.is_serviceable
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "city": city,
        "state": state,
        "pincode": pincode,
        "created_at_dt": created_at_dt,
        "is_serviceable": is_serviceable,
    }
    new_service_areas = models.ServiceAreas(**record_to_be_added)
    db.add(new_service_areas)
    db.commit()
    db.refresh(new_service_areas)
    service_areas_inserted_record = new_service_areas.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"service_areas_inserted_record": service_areas_inserted_record},
    }
    return res


async def put_service_areas_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutServiceAreasId,
):
    id: str = raw_data.id
    pincode: str = raw_data.pincode
    city: str = raw_data.city
    state: str = raw_data.state
    is_serviceable: Union[int, float] = raw_data.is_serviceable
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.ServiceAreas)
    query = query.filter(and_(models.ServiceAreas.id == id))
    service_areas_edited_record = query.first()

    if service_areas_edited_record:
        for key, value in {
            "id": id,
            "city": city,
            "state": state,
            "pincode": pincode,
            "created_at_dt": created_at_dt,
            "is_serviceable": is_serviceable,
        }.items():
            setattr(service_areas_edited_record, key, value)

        db.commit()

        db.refresh(service_areas_edited_record)

        service_areas_edited_record = (
            service_areas_edited_record.to_dict()
            if hasattr(service_areas_edited_record, "to_dict")
            else vars(service_areas_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"service_areas_edited_record": service_areas_edited_record},
    }
    return res


async def delete_service_areas_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ServiceAreas)
    query = query.filter(and_(models.ServiceAreas.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        service_areas_deleted = record_to_delete.to_dict()
    else:
        service_areas_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"service_areas_deleted": service_areas_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """EoZ-oNzoJ68bmojXvArM5tQbUqOPC9rzMz7S9C-FkJE=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
