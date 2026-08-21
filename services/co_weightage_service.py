import sqlite3

DB_NAME = "obe.db"


# ==========================================================
# Database Connection
# ==========================================================

def get_connection():

    conn = sqlite3.connect(DB_NAME)

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")

    return conn


# ==========================================================
# Get All Active Courses
# ==========================================================

def get_all_courses():

    conn = get_connection()

    rows = conn.execute("""

        SELECT
            id,
            course_code,
            course_name,
            course_type

        FROM Course

        WHERE is_active = 1

        ORDER BY course_code

    """).fetchall()

    conn.close()

    return rows


# ==========================================================
# Get Course Details
# ==========================================================

def get_course(course_id):

    conn = get_connection()

    row = conn.execute("""

        SELECT *

        FROM Course

        WHERE id = ?

    """, (course_id,)).fetchone()

    conn.close()

    return row


# ==========================================================
# Get Course Type
# ==========================================================

def get_course_type(course_id):

    conn = get_connection()

    row = conn.execute("""

        SELECT course_type

        FROM Course

        WHERE id = ?

    """, (course_id,)).fetchone()

    conn.close()

    if row:

        return row["course_type"]

    return None


# ==========================================================
# Get COs of a Course
# ==========================================================

def get_all_cos(course_id):

    conn = get_connection()

    rows = conn.execute("""

        SELECT

            id,

            co_code,

            co_description

        FROM CourseOutcome

        WHERE course_id = ?

        ORDER BY co_code

    """, (course_id,)).fetchall()

    conn.close()

    return rows


# ==========================================================
# Get Existing Weightages
# ==========================================================

def get_weightages(course_id):

    conn = get_connection()

    rows = conn.execute("""

        SELECT *

        FROM COWeightage

        WHERE course_id = ?

        ORDER BY co_id

    """, (course_id,)).fetchall()

    conn.close()

    return rows
    # ==========================================================
# Delete Existing Weightages of a Course
# ==========================================================

def delete_weightages(course_id):

    conn = get_connection()

    conn.execute("""

        DELETE FROM COWeightage

        WHERE course_id = ?

    """, (course_id,))

    conn.commit()

    conn.close()


# ==========================================================
# Save Weightages
# ==========================================================

def save_weightage(
        course_id,
        co_id,
        weightage_mode,
        le,
        se1,
        se2,
        mid1,
        mid2,
        record,
        evaluation):

    conn = get_connection()

    conn.execute("""

        INSERT INTO COWeightage (

            course_id,
            co_id,

            weightage_mode,

            le_weightage,
            se1_weightage,
            se2_weightage,

            mid1_weightage,
            mid2_weightage,
            record_weightage,

            evaluation_weightage

        )

        VALUES (?,?,?,?,?,?,?,?,?,?)

    """,

    (

        course_id,
        co_id,

        weightage_mode,

        le,
        se1,
        se2,

        mid1,
        mid2,
        record,

        evaluation

    ))

    conn.commit()

    conn.close()


# ==========================================================
# Update Weightage
# ==========================================================

def update_weightage(

        course_id,
        co_id,
        weightage_mode,
        le,
        se1,
        se2,
        mid1,
        mid2,
        record,
        evaluation):

    conn = get_connection()

    conn.execute("""

        UPDATE COWeightage

        SET

            weightage_mode = ?,

            le_weightage = ?,
            se1_weightage = ?,
            se2_weightage = ?,

            mid1_weightage = ?,
            mid2_weightage = ?,
            record_weightage = ?,

            evaluation_weightage = ?,

            updated_at = CURRENT_TIMESTAMP

        WHERE

            course_id = ?

        AND

            co_id = ?

    """,

    (

        weightage_mode,

        le,
        se1,
        se2,

        mid1,
        mid2,
        record,

        evaluation,

        course_id,
        co_id

    ))

    conn.commit()

    conn.close()


# ==========================================================
# Check Whether Weightage Exists
# ==========================================================

def weightage_exists(course_id, co_id):

    conn = get_connection()

    row = conn.execute("""

        SELECT id

        FROM COWeightage

        WHERE

            course_id = ?

        AND

            co_id = ?

    """,

    (

        course_id,
        co_id

    )).fetchone()

    conn.close()

    return row is not None
    # ==========================================================
# Generate Default Equal Weightages
# ==========================================================

def generate_default_equal_weightages(course_id):
    """
    Generates default equal weightages for all COs of a course.

    Course Types Supported
    ----------------------
    Theory
    Theory + Practical
    Capstone Project
    Internship
    """

    course_type = get_course_type(course_id)

    cos = get_all_cos(course_id)

    if len(cos) == 0:
        return

    # Remove old default weightages
    delete_weightages(course_id)

    n = len(cos)

    # ------------------------------------------------------
    # Theory
    # ------------------------------------------------------

    if course_type == "Theory":

        le = round(25 / n, 2)
        se1 = round(30 / n, 2)
        se2 = round(45 / n, 2)

        for co in cos:

            save_weightage(
                course_id=course_id,
                co_id=co["id"],
                weightage_mode="DEFAULT",

                le=le,
                se1=se1,
                se2=se2,

                mid1=0,
                mid2=0,
                record=0,

                evaluation=0
            )

        return

    # ------------------------------------------------------
    # Theory + Practical
    # ------------------------------------------------------

    if course_type == "Theory + Practical":

        le = round(25 / n, 2)
        se1 = round(30 / n, 2)
        se2 = round(45 / n, 2)

        mid1 = round(20 / n, 2)
        mid2 = round(20 / n, 2)
        record = round(60 / n, 2)

        for co in cos:

            save_weightage(
                course_id=course_id,
                co_id=co["id"],
                weightage_mode="DEFAULT",

                le=le,
                se1=se1,
                se2=se2,

                mid1=mid1,
                mid2=mid2,
                record=record,

                evaluation=0
            )

        return

    # ------------------------------------------------------
    # Capstone Project
    # ------------------------------------------------------

    if course_type == "Capstone Project":

        evaluation = round(100 / n, 2)

        for co in cos:

            save_weightage(
                course_id=course_id,
                co_id=co["id"],
                weightage_mode="DEFAULT",

                le=0,
                se1=0,
                se2=0,

                mid1=0,
                mid2=0,
                record=0,

                evaluation=evaluation
            )

        return

    # ------------------------------------------------------
    # Internship
    # ------------------------------------------------------

    if course_type == "Internship":

        evaluation = round(100 / n, 2)

        for co in cos:

            save_weightage(
                course_id=course_id,
                co_id=co["id"],
                weightage_mode="DEFAULT",

                le=0,
                se1=0,
                se2=0,

                mid1=0,
                mid2=0,
                record=0,

                evaluation=evaluation
            )

        return
        # ==========================================================
# Validation - Theory
# ==========================================================

def validate_theory(weightages):

    le_total = 0
    se1_total = 0
    se2_total = 0

    for w in weightages:

        le_total += float(w["le"])
        se1_total += float(w["se1"])
        se2_total += float(w["se2"])

    return (

        round(le_total, 2) == 25 and
        round(se1_total, 2) == 30 and
        round(se2_total, 2) == 45

    )


# ==========================================================
# Validation - Theory + Practical
# ==========================================================

def validate_theory_practical(weightages):

    le_total = 0
    se1_total = 0
    se2_total = 0

    mid1_total = 0
    mid2_total = 0
    record_total = 0

    for w in weightages:

        le_total += float(w["le"])
        se1_total += float(w["se1"])
        se2_total += float(w["se2"])

        mid1_total += float(w["mid1"])
        mid2_total += float(w["mid2"])
        record_total += float(w["record"])

    return (

        round(le_total, 2) == 25 and
        round(se1_total, 2) == 30 and
        round(se2_total, 2) == 45 and

        round(mid1_total, 2) == 20 and
        round(mid2_total, 2) == 20 and
        round(record_total, 2) == 60

    )


# ==========================================================
# Validation - Capstone / Internship
# ==========================================================

def validate_evaluation(weightages):

    evaluation_total = 0

    for w in weightages:

        evaluation_total += float(w["evaluation"])

    return round(evaluation_total, 2) == 100


# ==========================================================
# Master Validation Function
# ==========================================================

def validate_weightages(course_type, weightages):

    if course_type == "Theory":
        return validate_theory(weightages)

    elif course_type == "Theory + Practical":
        return validate_theory_practical(weightages)

    elif course_type in ("Capstone", "Capstone Project"):
        return validate_evaluation(weightages)

    elif course_type == "Internship":
        return validate_evaluation(weightages)

    return False
    # ==========================================================
# Check Whether Weightages Exist for Course
# ==========================================================

def course_weightages_exist(course_id):

    conn = get_connection()

    row = conn.execute("""

        SELECT COUNT(*)

        FROM COWeightage

        WHERE course_id = ?

    """, (course_id,)).fetchone()

    conn.close()

    return row[0] > 0


# ==========================================================
# Generate Default Weightages if Not Available
# ==========================================================

def initialize_weightages(course_id):

    if not course_weightages_exist(course_id):

        generate_default_equal_weightages(course_id)


# ==========================================================
# Get Weightage Mode
# ==========================================================

def get_weightage_mode(course_id):

    conn = get_connection()

    row = conn.execute("""

        SELECT weightage_mode

        FROM COWeightage

        WHERE course_id = ?

        LIMIT 1

    """, (course_id,)).fetchone()

    conn.close()

    if row:

        return row["weightage_mode"]

    return "DEFAULT"


# ==========================================================
# Change Weightage Mode
# ==========================================================

def set_weightage_mode(course_id, mode):

    conn = get_connection()

    conn.execute("""

        UPDATE COWeightage

        SET

            weightage_mode = ?,

            updated_at = CURRENT_TIMESTAMP

        WHERE course_id = ?

    """,

    (

        mode,
        course_id

    ))

    conn.commit()

    conn.close()


# ==========================================================
# Get Assessment Pattern
# ==========================================================

def get_assessment_pattern(course_type):

    if course_type == "Theory":

        return {

            "LE": 25,
            "SE1": 30,
            "SE2": 45

        }

    elif course_type == "Theory + Practical":

        return {

            "LE": 25,
            "SE1": 30,
            "SE2": 45,

            "MID1": 20,
            "MID2": 20,
            "Record": 60

        }

    elif course_type in ("Capstone", "Capstone Project"):

        return {

            "Evaluation": 100

        }

    elif course_type == "Internship":

        return {

            "Evaluation": 100

        }

    return {}