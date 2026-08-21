from fastapi import (
    APIRouter,
    Request,
    Form,
    File,
    UploadFile
)

from fastapi.responses import (
    HTMLResponse,
    RedirectResponse,
    StreamingResponse
)

from fastapi.templating import Jinja2Templates

from database import get_connection

import io
import openpyxl

router = APIRouter()

templates = Jinja2Templates(directory="templates")


# ==========================================================
# Helper Functions
# ==========================================================

def render_marks_page(request, **context):
    context["request"] = request
    return templates.TemplateResponse(
        request=request,
        name="marks_upload.html",
        context=context
    )


def get_all_courses():

    conn = get_connection()

    courses = conn.execute("""
        SELECT *
        FROM course
        ORDER BY course_code
    """).fetchall()

    conn.close()

    return courses


def get_course(course_id):

    conn = get_connection()

    course = conn.execute("""
        SELECT *
        FROM course
        WHERE id=?
    """, (course_id,)).fetchone()

    conn.close()

    return course


def get_students(course_id):

    conn = get_connection()

    students = conn.execute("""
        SELECT
            reg_no,
            student_name
        FROM student
        WHERE course_id=?
        ORDER BY reg_no
    """, (course_id,)).fetchall()

    conn.close()

    return students


# ==========================================================
# Assessment Components
# ==========================================================

def get_components(course_type):

    course_type = course_type.lower()

    if course_type == "theory":

        return [
            "LE",
            "SE1",
            "SE2"
        ]

    elif course_type in (
        "theory + practical",
        "theory+practical",
        "theory practical"
    ):

        return [
            "LE",
            "SE1",
            "SE2",
            "MID1",
            "MID2",
            "Record"
        ]

    elif course_type == "capstone project":

        return [
            "Evaluation"
        ]

    elif course_type == "internship":

        return [
            "Evaluation"
        ]

    return []


# ==========================================================
# Step 1
# Marks Home
# ==========================================================

@router.get(
    "/marks",
    response_class=HTMLResponse
)

def marks_home(request: Request):

    return render_marks_page(
        request,
        courses=get_all_courses(),
        selected_course=None,
        components=[],
        validation_success=False
    )


# ==========================================================
# Step 2
# Select Course
# ==========================================================

@router.get(
    "/marks/course",
    response_class=HTMLResponse
)

def select_course(
    request: Request,
    course_id: int
):

    courses = get_all_courses()

    selected_course = get_course(course_id)

    if not selected_course:

        return render_marks_page(
            request,
            courses=courses,
            selected_course=None,
            components=[]
        )

    course_type = selected_course["course_type"]

    components = get_components(course_type)

    return render_marks_page(
        request,
        courses=courses,
        selected_course=selected_course,
        course_type=course_type,
        components=components,
        validation_success=False
    )
    # ==========================================================
# Step 3
# Download Excel Template
# ==========================================================

@router.get("/marks/template")
def download_excel_template(course_id: int):

    selected_course = get_course(course_id)

    if not selected_course:
        return RedirectResponse("/marks", status_code=303)

    course_type = selected_course["course_type"]

    components = get_components(course_type)

    students = get_students(course_id)

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Marks"

    # ------------------------------------------------------
    # Header Row
    # ------------------------------------------------------

    headers = [
        "Reg No",
        "Student Name"
    ]

    headers.extend(components)

    for col, header in enumerate(headers, start=1):

        cell = sheet.cell(row=1, column=col)

        cell.value = header

        cell.font = openpyxl.styles.Font(bold=True)

    # ------------------------------------------------------
    # Student Data
    # ------------------------------------------------------

    row = 2

    for student in students:

        sheet.cell(row=row, column=1).value = student["reg_no"]
        sheet.cell(row=row, column=2).value = student["student_name"]

        row += 1

    # ------------------------------------------------------
    # Auto Width
    # ------------------------------------------------------

    for column_cells in sheet.columns:

        length = max(
            len(str(cell.value)) if cell.value else 0
            for cell in column_cells
        )

        sheet.column_dimensions[
            column_cells[0].column_letter
        ].width = max(length + 3, 15)

    # ------------------------------------------------------
    # Return Excel
    # ------------------------------------------------------

    output = io.BytesIO()

    workbook.save(output)

    output.seek(0)

    filename = (
        f"{selected_course['course_code']}_Marks_Template.xlsx"
    )

    return StreamingResponse(
        output,
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition":
            f'attachment; filename="{filename}"'
        }
    )
    # ==========================================================
# Step 4
# Validate Uploaded Excel
# ==========================================================

@router.post("/marks/validate")
async def validate_marks_upload(
    request: Request,
    course_id: int = Form(...),
    marks_file: UploadFile = File(...)
):

    courses = get_all_courses()

    selected_course = get_course(course_id)

    if not selected_course:

        return render_marks_page(
            request,
            courses=courses,
            selected_course=None,
            components=[],
            errors=["Invalid course selected."]
        )

    course_type = selected_course["course_type"]

    components = get_components(course_type)

    # ------------------------------------------------------
    # Validate file
    # ------------------------------------------------------

    if not marks_file.filename:

        return render_marks_page(
            request,
            courses=courses,
            selected_course=selected_course,
            course_type=course_type,
            components=components,
            errors=["Please select an Excel file."]
        )

    if not marks_file.filename.lower().endswith(".xlsx"):

        return render_marks_page(
            request,
            courses=courses,
            selected_course=selected_course,
            course_type=course_type,
            components=components,
            errors=["Only .xlsx files are allowed."]
        )

    # ------------------------------------------------------
    # Read Workbook
    # ------------------------------------------------------

    try:

        file_bytes = await marks_file.read()

        workbook = openpyxl.load_workbook(
            io.BytesIO(file_bytes)
        )

        sheet = workbook.active

    except Exception:

        return render_marks_page(
            request,
            courses=courses,
            selected_course=selected_course,
            course_type=course_type,
            components=components,
            errors=["Unable to open Excel file."]
        )

    # ------------------------------------------------------
    # Validate Header
    # ------------------------------------------------------

    expected_headers = [
        "Reg No",
        "Student Name"
    ] + components

    uploaded_headers = []

    for cell in sheet[1]:

        uploaded_headers.append(
            str(cell.value).strip()
            if cell.value else ""
        )

    if uploaded_headers != expected_headers:

        return render_marks_page(
            request,
            courses=courses,
            selected_course=selected_course,
            course_type=course_type,
            components=components,
            errors=[
                "Excel format is invalid.",
                f"Expected : {expected_headers}",
                f"Found : {uploaded_headers}"
            ]
        )

    # ------------------------------------------------------
    # Validate Rows
    # ------------------------------------------------------

    validation_errors = []
    imported_rows = []

    row_number = 2

    while True:

        reg_no = sheet.cell(row=row_number, column=1).value

        if reg_no is None:
            break

        student_name = sheet.cell(
            row=row_number,
            column=2
        ).value

        row_data = {
            "reg_no": reg_no,
            "student_name": student_name
        }

        for index, component in enumerate(components):

            value = sheet.cell(
                row=row_number,
                column=index + 3
            ).value

            if value is None:
                value = 0

            try:
                value = float(value)
            except Exception:
                validation_errors.append(
                    f"Row {row_number}: Invalid value for {component}"
                )
                value = 0

            row_data[component] = value

        imported_rows.append(row_data)

        row_number += 1
            # ------------------------------------------------------
    # Validation Failed
    # ------------------------------------------------------

    if validation_errors:

        return render_marks_page(
            request,
            courses=courses,
            selected_course=selected_course,
            course_type=course_type,
            components=components,
            errors=validation_errors,
            validation_success=False
        )

    # ------------------------------------------------------
    # Store validated data in Session
    # ------------------------------------------------------

    request.session["marks_import"] = imported_rows

    request.session["course_id"] = course_id

    # ------------------------------------------------------
    # Validation Successful
    # ------------------------------------------------------

    return render_marks_page(
        request,
        courses=courses,
        selected_course=selected_course,
        course_type=course_type,
        components=components,
        validation_success=True,
        imported_rows=imported_rows,
        total_students=len(imported_rows),
        errors=[]
    )


# ==========================================================
# Step 5
# Confirm Import Page
# ==========================================================

@router.get("/marks/confirm")
def confirm_import(
    request: Request
):

    courses = get_all_courses()

    course_id = request.session.get("course_id")

    if not course_id:

        return RedirectResponse(
            "/marks",
            status_code=303
        )

    selected_course = get_course(course_id)

    course_type = selected_course["course_type"]

    components = get_components(course_type)

    imported_rows = request.session.get(
        "marks_import",
        []
    )

    return render_marks_page(
        request,
        courses=courses,
        selected_course=selected_course,
        course_type=course_type,
        components=components,
        validation_success=True,
        imported_rows=imported_rows,
        total_students=len(imported_rows),
        errors=[]
    )
    # ==========================================================
# Step 6
# Save Marks
# ==========================================================

@router.post("/marks/import")
def import_marks(request: Request):

    course_id = request.session.get("course_id")

    imported_rows = request.session.get("marks_import")

    if not course_id or not imported_rows:

        return RedirectResponse(
            "/marks",
            status_code=303
        )

    selected_course = get_course(course_id)

    course_type = selected_course["course_type"]

    components = get_components(course_type)

    conn = get_connection()

    cursor = conn.cursor()

    try:

        # --------------------------------------------
        # Remove old marks
        # --------------------------------------------

        cursor.execute(
            """
            DELETE FROM marks
            WHERE course_id=?
            """,
            (course_id,)
        )

        # --------------------------------------------
        # Insert new marks
        # --------------------------------------------

        cursor.execute(
    """
    INSERT INTO marks
    (
        course_id,
        reg_no,
        student_name,
        assessment_component,
        marks
    )
    VALUES
    (?, ?, ?, ?, ?)
    """,
    (
        course_id,
        reg_no,
        student["student_name"],
        component,
        student[component]
    )
)
        conn.commit()

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()

    # --------------------------------------------
    # Clear Session
    # --------------------------------------------

    request.session.pop("marks_import", None)

    request.session.pop("course_id", None)

    # --------------------------------------------
    # Success Message
    # --------------------------------------------

    courses = get_all_courses()

    return render_marks_page(
        request,
        courses=courses,
        selected_course=None,
        components=[],
        validation_success=False,
        success_message="Marks imported successfully."
    )