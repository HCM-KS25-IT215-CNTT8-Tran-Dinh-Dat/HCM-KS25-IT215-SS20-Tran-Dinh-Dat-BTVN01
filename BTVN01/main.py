from datetime import datetime, timezone

from fastapi import FastAPI, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import Classroom, Student
from schemas import StudentCreate, StudentUpdate


app = FastAPI()


# Tạo bảng
Base.metadata.create_all(bind=engine)


# =====================================================
# HÀM TẠO TIMESTAMP
# =====================================================

def get_timestamp():
    return datetime.now(timezone.utc).isoformat()


# =====================================================
# HÀM TẠO RESPONSE
# =====================================================

def response_data(
    status_code,
    message,
    data,
    error,
    path
):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": get_timestamp(),
        "path": path
    }


# =====================================================
# HÀM CHUYỂN STUDENT THÀNH DICTIONARY
# =====================================================

def student_to_dict(student):

    return {
        "id": student.id,
        "student_code": student.student_code,
        "full_name": student.full_name,
        "email": student.email,
        "age": student.age,
        "gender": student.gender,

        "classroom": {
            "id": student.classroom.id,
            "class_code": student.classroom.class_code,
            "class_name": student.classroom.class_name,
            "max_students": student.classroom.max_students,
            "status": student.classroom.status
        }
    }


# =====================================================
# XỬ LÝ LỖI 422
# =====================================================

@app.exception_handler(RequestValidationError)
async def validation_error(
    request: Request,
    exc: RequestValidationError
):

    return JSONResponse(
        status_code=422,
        content=response_data(
            422,
            "Dữ liệu đầu vào không hợp lệ!",
            None,
            "ERR-VALIDATION",
            request.url.path
        )
    )


# =====================================================
# API 1
# GET /students
#
# Tìm kiếm:
# ?search=Nguyen
#
# Lọc:
# ?class_id=1
# =====================================================

@app.get("/students")
def get_students(
    search: str = None,
    class_id: int = None,
    db: Session = Depends(get_db)
):

    query = db.query(Student)

    # ---------------------------------
    # Tìm kiếm
    # ---------------------------------

    if search:

        search_text = f"%{search}%"

        query = query.filter(
            (Student.full_name.like(search_text)) |
            (Student.student_code.like(search_text)) |
            (Student.email.like(search_text))
        )

    # ---------------------------------
    # Lọc theo class_id
    # ---------------------------------

    if class_id is not None:

        query = query.filter(
            Student.class_id == class_id
        )

    # ---------------------------------
    # Lấy dữ liệu
    # ---------------------------------

    students = query.all()

    data = []

    for student in students:
        data.append(
            student_to_dict(student)
        )

    # Không có dữ liệu vẫn trả 200
    return response_data(
        200,
        "Lấy danh sách sinh viên thành công!",
        data,
        None,
        "/students"
    )


# =====================================================
# API 2
# GET /students/{student_id}
# =====================================================

@app.get("/students/{student_id}")
def get_student(
    student_id: int,
    db: Session = Depends(get_db)
):

    # Tìm sinh viên
    student = db.query(Student).filter(
        Student.id == student_id
    ).first()

    # Không tìm thấy
    if student is None:

        return JSONResponse(
            status_code=404,
            content=response_data(
                404,
                "Không tìm thấy sinh viên!",
                None,
                "ERR-STUDENT-01",
                f"/students/{student_id}"
            )
        )

    # Tìm thấy
    return response_data(
        200,
        "Lấy thông tin sinh viên thành công!",
        student_to_dict(student),
        None,
        f"/students/{student_id}"
    )


# =====================================================
# API 3
# POST /students
# =====================================================

@app.post("/students", status_code=201)
def create_student(
    student_data: StudentCreate,
    db: Session = Depends(get_db)
):

    # ---------------------------------
    # 1. Kiểm tra lớp tồn tại
    # ---------------------------------

    classroom = db.query(Classroom).filter(
        Classroom.id == student_data.class_id
    ).first()

    if classroom is None:

        return JSONResponse(
            status_code=404,
            content=response_data(
                404,
                "Không tìm thấy lớp học!",
                None,
                "ERR-CLASS-01",
                "/students"
            )
        )

    # ---------------------------------
    # 2. Kiểm tra lớp active
    # ---------------------------------

    if classroom.status != "active":

        return JSONResponse(
            status_code=400,
            content=response_data(
                400,
                "Lớp học không hoạt động!",
                None,
                "ERR-CLASS-02",
                "/students"
            )
        )

    # ---------------------------------
    # 3. Kiểm tra sĩ số lớp
    # ---------------------------------

    student_count = db.query(Student).filter(
        Student.class_id == classroom.id
    ).count()

    if student_count >= classroom.max_students:

        return JSONResponse(
            status_code=400,
            content=response_data(
                400,
                "Lớp học đã đủ số lượng sinh viên!",
                None,
                "ERR-CLASS-03",
                "/students"
            )
        )

    # ---------------------------------
    # 4. Kiểm tra trùng student_code
    # ---------------------------------

    old_student = db.query(Student).filter(
        Student.student_code == student_data.student_code
    ).first()

    if old_student is not None:

        return JSONResponse(
            status_code=400,
            content=response_data(
                400,
                "Mã sinh viên đã tồn tại!",
                None,
                "ERR-STUDENT-02",
                "/students"
            )
        )

    # ---------------------------------
    # 5. Kiểm tra trùng email
    # ---------------------------------

    old_email = db.query(Student).filter(
        Student.email == student_data.email
    ).first()

    if old_email is not None:

        return JSONResponse(
            status_code=400,
            content=response_data(
                400,
                "Email đã tồn tại!",
                None,
                "ERR-STUDENT-03",
                "/students"
            )
        )

    # ---------------------------------
    # 6. Tạo sinh viên
    # ---------------------------------

    new_student = Student(
        student_code=student_data.student_code,
        full_name=student_data.full_name,
        email=student_data.email,
        age=student_data.age,
        gender=student_data.gender,
        class_id=student_data.class_id
    )

    # ---------------------------------
    # 7. ADD
    # ---------------------------------

    db.add(new_student)

    # ---------------------------------
    # 8. COMMIT
    # ---------------------------------

    db.commit()

    # ---------------------------------
    # 9. REFRESH
    # ---------------------------------

    db.refresh(new_student)

    # ---------------------------------
    # 10. Trả kết quả
    # ---------------------------------

    return response_data(
        201,
        "Thêm sinh viên thành công!",
        student_to_dict(new_student),
        None,
        "/students"
    )


# =====================================================
# API 4
# PUT /students/{student_id}
# =====================================================

@app.put("/students/{student_id}")
def update_student(
    student_id: int,
    student_data: StudentUpdate,
    db: Session = Depends(get_db)
):

    # ---------------------------------
    # 1. Kiểm tra sinh viên
    # ---------------------------------

    student = db.query(Student).filter(
        Student.id == student_id
    ).first()

    if student is None:

        return JSONResponse(
            status_code=404,
            content=response_data(
                404,
                "Không tìm thấy sinh viên!",
                None,
                "ERR-STUDENT-01",
                f"/students/{student_id}"
            )
        )

    # ---------------------------------
    # 2. Kiểm tra student_code
    # ---------------------------------

    old_student = db.query(Student).filter(
        Student.student_code == student_data.student_code,
        Student.id != student_id
    ).first()

    if old_student is not None:

        return JSONResponse(
            status_code=400,
            content=response_data(
                400,
                "Mã sinh viên đã tồn tại!",
                None,
                "ERR-STUDENT-02",
                f"/students/{student_id}"
            )
        )

    # ---------------------------------
    # 3. Kiểm tra email
    # ---------------------------------

    old_email = db.query(Student).filter(
        Student.email == student_data.email,
        Student.id != student_id
    ).first()

    if old_email is not None:

        return JSONResponse(
            status_code=400,
            content=response_data(
                400,
                "Email đã tồn tại!",
                None,
                "ERR-STUDENT-03",
                f"/students/{student_id}"
            )
        )

    # ---------------------------------
    # 4. Kiểm tra lớp mới
    # ---------------------------------

    new_classroom = db.query(Classroom).filter(
        Classroom.id == student_data.class_id
    ).first()

    if new_classroom is None:

        return JSONResponse(
            status_code=404,
            content=response_data(
                404,
                "Không tìm thấy lớp học!",
                None,
                "ERR-CLASS-01",
                f"/students/{student_id}"
            )
        )

    # ---------------------------------
    # 5. Kiểm tra lớp active
    # ---------------------------------

    if new_classroom.status != "active":

        return JSONResponse(
            status_code=400,
            content=response_data(
                400,
                "Lớp học không hoạt động!",
                None,
                "ERR-CLASS-02",
                f"/students/{student_id}"
            )
        )

    # ---------------------------------
    # 6. Kiểm tra chuyển lớp
    # ---------------------------------

    if student.class_id != student_data.class_id:

        student_count = db.query(Student).filter(
            Student.class_id == new_classroom.id
        ).count()

        if student_count >= new_classroom.max_students:

            return JSONResponse(
                status_code=400,
                content=response_data(
                    400,
                    "Lớp học mới đã đủ số lượng sinh viên!",
                    None,
                    "ERR-CLASS-03",
                    f"/students/{student_id}"
                )
            )

    # ---------------------------------
    # 7. Cập nhật dữ liệu
    # ---------------------------------

    student.student_code = student_data.student_code
    student.full_name = student_data.full_name
    student.email = student_data.email
    student.age = student_data.age
    student.gender = student_data.gender
    student.class_id = student_data.class_id

    # ---------------------------------
    # 8. Lưu database
    # ---------------------------------

    db.commit()

    db.refresh(student)

    # ---------------------------------
    # 9. Trả kết quả
    # ---------------------------------

    return response_data(
        200,
        "Cập nhật sinh viên thành công!",
        student_to_dict(student),
        None,
        f"/students/{student_id}"
    )