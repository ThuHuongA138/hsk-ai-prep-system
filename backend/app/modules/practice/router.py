from fastapi import APIRouter

from app.modules.practice.endpoints.student_practice import router as student_practice_router

router = APIRouter()
router.include_router(student_practice_router)

