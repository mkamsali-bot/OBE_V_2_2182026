from io import BytesIO

from fastapi import (
    APIRouter,
    Request,
    UploadFile,
    File,
    Form
)

from fastapi.responses import (
    RedirectResponse,
    StreamingResponse
)

from fastapi.templating import Jinja2Templates


from services.course_service import get_all_courses

from services.co_weightage_service import get_course_type

from services.marks_excel_service import (
    get_assessment_components,
    generate_marks_template,
    read_marks_excel,
    validate_marks_data,
    prepare_marks_for_import,
    import_marks
)


router = APIRouter()

templates = Jinja2Templates(
    directory="templates"
)


# ==========================================================
# MARKS UPLOAD HOME
# ==========================================================

@router.get("/marks")
def marks_upload(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="marks_upload.html",
        context={

            "title": "Marks Upload",

            "courses": get_all_courses(),

            "selected_course": None,

            "course_type": None,

            "components": [],

            "validation": None,

            "message": None

        }
    )
    # ==========================================================
# LOAD SELECTED COURSE
# ==========================================================

@router.get("/marks/course")
def load_course(
    request: Request,
    course_id: int
):

    courses = get_all_courses()

    # ------------------------------------------------------
    # Find selected course
    # ------------------------------------------------------

    selected_course = next(
        (
            course
            for course in courses
            if course["id"] == course_id
        ),
        None
    )

    # ------------------------------------------------------
    # Course not found
    # ------------------------------------------------------

    if selected_course is None:

        return templates.TemplateResponse(
            request=request,
            name="marks_upload.html",
            context={

                "title": "Marks Upload",

                "courses": courses,

                "selected_course": None,

                "course_type": None,

                "components": [],

                "validation": None,

                "message": "Course not found."

            }
        )

    # ------------------------------------------------------
    # Detect Course Type
    # ------------------------------------------------------

    course_type = get_course_type(
        course_id
    )

    # ------------------------------------------------------
    # Get Assessment Components
    # ------------------------------------------------------

    components = get_assessment_components(
        course_type
    )

    # ------------------------------------------------------
    # Display Marks Upload Page
    # ------------------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="marks_upload.html",
        context={

            "title": "Marks Upload",

            "courses": courses,

            "selected_course": selected_course,

            "course_type": course_type,

            "components": components,

            "validation": None,

            "message": None

        }
    )
    # ==========================================================
# DOWNLOAD MARKS EXCEL TEMPLATE
# ==========================================================

@router.get("/marks/template")
def download_marks_template(
    course_id: int
):

    courses = get_all_courses()

    # ------------------------------------------------------
    # Find selected course
    # ------------------------------------------------------

    selected_course = next(
        (
            course
            for course in courses
            if course["id"] == course_id
        ),
        None
    )

    if selected_course is None:

        return RedirectResponse(
            url="/marks",
            status_code=303
        )

    # ------------------------------------------------------
    # Detect Course Type
    # ------------------------------------------------------

    course_type = get_course_type(
        course_id
    )

    # ------------------------------------------------------
    # Generate Excel Template
    # ------------------------------------------------------

    excel_data = generate_marks_template(
        course_type
    )

    # ------------------------------------------------------
    # Course Code
    # ------------------------------------------------------

    course_code = str(
        selected_course.get(
            "course_code",
            "COURSE"
        )
    ).strip().replace(
        " ",
        "_"
    )

    filename = (
        f"{course_code}_Marks_Template.xlsx"
    )

    # ------------------------------------------------------
    # Return Excel File
    # ------------------------------------------------------

    return StreamingResponse(

        BytesIO(excel_data),

        media_type=(
            "application/vnd.openxmlformats-"
            "officedocument.spreadsheetml.sheet"
        ),

        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"'
        }

    )
    # ==========================================================
# UPLOAD AND VALIDATE MARKS EXCEL
# ==========================================================

@router.post("/marks/validate")
async def validate_marks_upload(
    request: Request,
    course_id: int = Form(...),
    file: UploadFile = File(...)
):

    courses = get_all_courses()

    # ------------------------------------------------------
    # Find selected course
    # ------------------------------------------------------

    selected_course = next(
        (
            course
            for course in courses
            if course["id"] == course_id
        ),
        None
    )

    if selected_course is None:

        return templates.TemplateResponse(
            request=request,
            name="marks_upload.html",
            context={
                "title": "Marks Upload",
                "courses": courses,
                "selected_course": None,
                "course_type": None,
                "components": [],
                "validation": None,
                "message": "Course not found."
            }
        )

    # ------------------------------------------------------
    # Validate file
    # ------------------------------------------------------

    if not file.filename:

        return templates.TemplateResponse(
            request=request,
            name="marks_upload.html",
            context={
                "title": "Marks Upload",
                "courses": courses,
                "selected_course": selected_course,
                "course_type": None,
                "components": [],
                "validation": None,
                "message": "Please select an Excel file."
            }
        )

    if not file.filename.lower().endswith(
        (".xlsx", ".xls")
    ):

        return templates.TemplateResponse(
            request=request,
            name="marks_upload.html",
            context={
                "title": "Marks Upload",
                "courses": courses,
                "selected_course": selected_course,
                "course_type": None,
                "components": [],
                "validation": None,
                "message": "Only Excel files are allowed."
            }
        )

    # ------------------------------------------------------
    # Detect Course Type
    # ------------------------------------------------------

    course_type = get_course_type(
        course_id
    )

    components = get_assessment_components(
        course_type
    )

    # ------------------------------------------------------
    # Read Excel
    # ------------------------------------------------------

    file_bytes = await file.read()

    excel_result = read_marks_excel(
        file_bytes=file_bytes,
        course_type=course_type
    )

    # ------------------------------------------------------
    # Excel structure error
    # ------------------------------------------------------

    if not excel_result["success"]:

        return templates.TemplateResponse(
            request=request,
            name="marks_upload.html",
            context={
                "title": "Marks Upload",
                "courses": courses,
                "selected_course": selected_course,
                "course_type": course_type,
                "components": components,
                "validation": None,
                "message": excel_result["error"]
            }
        )

    # ------------------------------------------------------
    # Validate marks
    # ------------------------------------------------------

    validation = validate_marks_data(
        df=excel_result["data"],
        course_type=course_type
    )

    # ------------------------------------------------------
    # Prepare valid rows
    # ------------------------------------------------------

    import_rows = prepare_marks_for_import(
        validation_result=validation,
        course_id=course_id,
        course_type=course_type
    )

    # ------------------------------------------------------
    # Display validation preview
    # ------------------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="marks_upload.html",
        context={
            "title": "Marks Upload",
            "courses": courses,
            "selected_course": selected_course,
            "course_type": course_type,
            "components": components,
            "validation": validation,
            "import_rows": import_rows,
            "filename": file.filename,
            "message": None
        }
    )
    # ==========================================================
# CONFIRM AND IMPORT MARKS
# ==========================================================

@router.post("/marks/import")
async def import_marks_upload(
    request: Request,
    course_id: int = Form(...),
    file: UploadFile = File(...)
):

    courses = get_all_courses()

    # ------------------------------------------------------
    # Find selected course
    # ------------------------------------------------------

    selected_course = next(
        (
            course
            for course in courses
            if course["id"] == course_id
        ),
        None
    )

    if selected_course is None:

        return templates.TemplateResponse(
            request=request,
            name="marks_upload.html",
            context={
                "title": "Marks Upload",
                "courses": courses,
                "selected_course": None,
                "course_type": None,
                "components": [],
                "validation": None,
                "message": "Course not found."
            }
        )

    # ------------------------------------------------------
    # Validate file
    # ------------------------------------------------------

    if not file.filename:

        return templates.TemplateResponse(
            request=request,
            name="marks_upload.html",
            context={
                "title": "Marks Upload",
                "courses": courses,
                "selected_course": selected_course,
                "course_type": None,
                "components": [],
                "validation": None,
                "message": "Please select the Excel file."
            }
        )

    if not file.filename.lower().endswith(
        (".xlsx", ".xls")
    ):

        return templates.TemplateResponse(
            request=request,
            name="marks_upload.html",
            context={
                "title": "Marks Upload",
                "courses": courses,
                "selected_course": selected_course,
                "course_type": None,
                "components": [],
                "validation": None,
                "message": "Only Excel files are allowed."
            }
        )

    # ------------------------------------------------------
    # Detect Course Type
    # ------------------------------------------------------

    course_type = get_course_type(
        course_id
    )

    components = get_assessment_components(
        course_type
    )

    # ------------------------------------------------------
    # Read Excel
    # ------------------------------------------------------

    file_bytes = await file.read()

    excel_result = read_marks_excel(
        file_bytes=file_bytes,
        course_type=course_type
    )

    if not excel_result["success"]:

        return templates.TemplateResponse(
            request=request,
            name="marks_upload.html",
            context={
                "title": "Marks Upload",
                "courses": courses,
                "selected_course": selected_course,
                "course_type": course_type,
                "components": components,
                "validation": None,
                "message": excel_result["error"]
            }
        )

    # ------------------------------------------------------
    # Validate Excel
    # ------------------------------------------------------

    validation = validate_marks_data(
        df=excel_result["data"],
        course_type=course_type
    )

    # ------------------------------------------------------
    # DO NOT IMPORT IF THERE ARE ERRORS
    # ------------------------------------------------------

    if not validation["valid"]:

        return templates.TemplateResponse(
            request=request,
            name="marks_upload.html",
            context={
                "title": "Marks Upload",
                "courses": courses,
                "selected_course": selected_course,
                "course_type": course_type,
                "components": components,
                "validation": validation,
                "filename": file.filename,
                "message": (
                    "Marks were not imported. "
                    "Please correct the Excel errors."
                )
            }
        )

    # ------------------------------------------------------
    # Prepare Import Rows
    # ------------------------------------------------------

    import_rows = prepare_marks_for_import(
        validation_result=validation,
        course_id=course_id,
        course_type=course_type
    )

    # ------------------------------------------------------
    # Import Complete Excel File
    # ------------------------------------------------------

    result = import_marks(
        import_rows=import_rows,
        course_id=course_id,
        course_type=course_type
    )

    # ------------------------------------------------------
    # Import Failed
    # ------------------------------------------------------

    if not result["success"]:

        return templates.TemplateResponse(
            request=request,
            name="marks_upload.html",
            context={
                "title": "Marks Upload",
                "courses": courses,
                "selected_course": selected_course,
                "course_type": course_type,
                "components": components,
                "validation": validation,
                "filename": file.filename,
                "message": result["message"]
            }
        )

    # ------------------------------------------------------
    # Import Successful
    # ------------------------------------------------------

    return templates.TemplateResponse(
        request=request,
        name="marks_upload.html",
        context={
            "title": "Marks Upload",
            "courses": courses,
            "selected_course": selected_course,
            "course_type": course_type,
            "components": components,
            "validation": validation,
            "filename": file.filename,
            "message": result["message"],
            "imported": True,
            "total_imported": result["imported"]
        }
    )