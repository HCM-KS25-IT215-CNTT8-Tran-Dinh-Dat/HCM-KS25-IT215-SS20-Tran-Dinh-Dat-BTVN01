from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base


# Sửa lại username, password nếu MySQL của bạn khác
DATABASE_URL = "mysql+pymysql://root:123456@localhost/student_db"


engine = create_engine(DATABASE_URL)


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


Base = declarative_base()


# Tạo kết nối database cho từng API
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()