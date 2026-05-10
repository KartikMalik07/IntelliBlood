"""
backend/routes/admin.py

GET    /api/admin/stats    — aggregate stats (users, reports, avg score)
GET    /api/admin/users    — all users with report counts
DELETE /api/admin/users/{id} — delete user (reports kept, user_id nullified)
GET    /api/admin/reports  — all reports across all users
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from fastapi import APIRouter, HTTPException, Depends

import database as db
from backend.auth import require_admin

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/stats")
async def get_stats(admin=Depends(require_admin)):
    return db.get_admin_stats()


@router.get("/users")
async def list_users(admin=Depends(require_admin)):
    return {"users": db.get_all_users()}


@router.delete("/users/{user_id}")
async def delete_user(user_id: int, admin=Depends(require_admin)):
    if not db.get_user_by_id(user_id):
        raise HTTPException(status_code=404, detail="User not found")
    db.delete_user(user_id)
    return {"deleted": True}


@router.get("/reports")
async def all_reports(admin=Depends(require_admin)):
    return {"reports": db.get_all_reports(user_id=None)}
