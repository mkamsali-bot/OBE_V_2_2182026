from typing import Optional

from fastapi import APIRouter, Request, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from services.co_weightage_service import (

    get_all_courses,
    get_all_cos,

    get_course,
    get_course_type,

    get_weightages,

    initialize_weightages,

    save_weightage,
    update_weightage,
    delete_weightages,

    weightage_exists,
    validate_weightages,

    get_weightage_mode

)

router = APIRouter()

templates = Jinja2Templates(directory="templates")


# ==========================================================
# CO Weightage Home
# ==========================================================

@router.get("/co-weightage")
def co_weightage(

    request: Request,

    course_id: Optional[int] = None

):

    courses = get_all_courses()

    selected_course = None

    course_type = None

    cos = []

    weightages = []

    weightage_mode = "DEFAULT"

    if course_id:

        selected_course = get_course(course_id)

        course_type = get_course_type(course_id)

        initialize_weightages(course_id)

        cos = get_all_cos(course_id)

        weightages = get_weightages(course_id)

        weightage_mode = get_weightage_mode(course_id)

    return templates.TemplateResponse(

        request=request,

        name="co_weightage.html",

        context={

            "title": "CO Weightage",

            "courses": courses,

            "selected_course": selected_course,

            "course_type": course_type,

            "cos": cos,

            "weightages": weightages,

            "weightage_mode": weightage_mode

        }

    )
    # ==========================================================
# Save CO Weightages
# ==========================================================

@router.post("/co-weightage/save")
def save_co_weightages(

    course_id: int = Form(...),

    weightage_mode: str = Form(...),

    co_id: list[int] = Form(...),

    le_weightage: list[float] = Form([]),

    se1_weightage: list[float] = Form([]),

    se2_weightage: list[float] = Form([]),

    mid1_weightage: list[float] = Form([]),

    mid2_weightage: list[float] = Form([]),

    record_weightage: list[float] = Form([]),

    evaluation_weightage: list[float] = Form([])

):

    course_type = get_course_type(course_id)

    weightages = []

    for i in range(len(co_id)):

        row = {

            "le": le_weightage[i] if i < len(le_weightage) else 0,

            "se1": se1_weightage[i] if i < len(se1_weightage) else 0,

            "se2": se2_weightage[i] if i < len(se2_weightage) else 0,

            "mid1": mid1_weightage[i] if i < len(mid1_weightage) else 0,

            "mid2": mid2_weightage[i] if i < len(mid2_weightage) else 0,

            "record": record_weightage[i] if i < len(record_weightage) else 0,

            "evaluation": evaluation_weightage[i] if i < len(evaluation_weightage) else 0

        }

        weightages.append(row)

    # Validate assessment totals

    if not validate_weightages(course_type, weightages):

        return RedirectResponse(

            url=f"/co-weightage?course_id={course_id}",

            status_code=303

        )

    # Remove previous weightages

    delete_weightages(course_id)

    # Save new weightages

    for i in range(len(co_id)):

        save_weightage(

            course_id=course_id,

            co_id=co_id[i],

            weightage_mode=weightage_mode,

            le=le_weightage[i] if i < len(le_weightage) else 0,

            se1=se1_weightage[i] if i < len(se1_weightage) else 0,

            se2=se2_weightage[i] if i < len(se2_weightage) else 0,

            mid1=mid1_weightage[i] if i < len(mid1_weightage) else 0,

            mid2=mid2_weightage[i] if i < len(mid2_weightage) else 0,

            record=record_weightage[i] if i < len(record_weightage) else 0,

            evaluation=evaluation_weightage[i] if i < len(evaluation_weightage) else 0

        )

    return RedirectResponse(

        url=f"/co-weightage?course_id={course_id}",

        status_code=303

    )
    # ==========================================================
# Load Selected Course
# ==========================================================

@router.get("/co-weightage/course")
def load_course(

    request: Request,

    course_id: int

):

    initialize_weightages(course_id)

    return RedirectResponse(

        url=f"/co-weightage?course_id={course_id}",

        status_code=303

    )


# ==========================================================
# Generate Default Equal Weightages
# ==========================================================

@router.post("/co-weightage/default")
def generate_default(

    course_id: int = Form(...)

):

    from services.co_weightage_service import (
        generate_default_equal_weightages
    )

    generate_default_equal_weightages(course_id)

    return RedirectResponse(

        url=f"/co-weightage?course_id={course_id}",

        status_code=303

    )


# ==========================================================
# Change Weightage Mode
# ==========================================================

@router.post("/co-weightage/mode")
def change_weightage_mode(

    course_id: int = Form(...),

    weightage_mode: str = Form(...)

):

    from services.co_weightage_service import (
        set_weightage_mode
    )

    set_weightage_mode(

        course_id,

        weightage_mode

    )

    return RedirectResponse(

        url=f"/co-weightage?course_id={course_id}",

        status_code=303

    )
    # ==========================================================
# Delete All Weightages of Selected Course
# ==========================================================

@router.get("/co-weightage/delete/{course_id}")
def delete_course_weightages(course_id: int):

    delete_weightages(course_id)

    return RedirectResponse(

        url=f"/co-weightage?course_id={course_id}",

        status_code=303

    )


# ==========================================================
# Refresh Selected Course
# ==========================================================

@router.get("/co-weightage/refresh/{course_id}")
def refresh_course(course_id: int):

    return RedirectResponse(

        url=f"/co-weightage?course_id={course_id}",

        status_code=303

    )


# ==========================================================
# Reload Default Weightages
# ==========================================================

@router.get("/co-weightage/reset/{course_id}")
def reset_default_weightages(course_id: int):

    from services.co_weightage_service import (
        generate_default_equal_weightages
    )

    delete_weightages(course_id)

    generate_default_equal_weightages(course_id)

    return RedirectResponse(

        url=f"/co-weightage?course_id={course_id}",

        status_code=303

    )


# ==========================================================
# Get Course Type (AJAX)
# ==========================================================

@router.get("/co-weightage/course-type/{course_id}")
def course_type(course_id: int):

    return {

        "course_type": get_course_type(course_id)

    }
    # ==========================================================
# Assessment Pattern (AJAX)
# ==========================================================

@router.get("/co-weightage/pattern/{course_id}")
def assessment_pattern(course_id: int):

    from services.co_weightage_service import get_assessment_pattern

    course_type = get_course_type(course_id)

    pattern = get_assessment_pattern(course_type)

    return {

        "course_type": course_type,

        "pattern": pattern

    }


# ==========================================================
# Check Whether Weightages Exist
# ==========================================================

@router.get("/co-weightage/status/{course_id}")
def weightage_status(course_id: int):

    from services.co_weightage_service import (
        course_weightages_exist,
        get_weightage_mode
    )

    return {

        "exists": course_weightages_exist(course_id),

        "mode": get_weightage_mode(course_id)

    }


# ==========================================================
# Module Completed
# ==========================================================