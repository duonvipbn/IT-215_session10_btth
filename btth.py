'''
Phần 1: Báo cáo phân tích bài toán
1. Phân tích Input và Output
Để tối ưu bảo mật và tách biệt luồng dữ liệu, hệ thống sử dụng các mô hình Pydantic riêng biệt:

Chức năng POST /shipments (Tạo vận đơn):

Đầu vào (ShipmentCreate): Chỉ nhận tracking_number (từ 3 đến 50 ký tự). Ẩn id và status để tránh can thiệp ngoài hệ thống.

Đầu ra (ShipmentResponse): Trả về thông tin đầy đủ gồm id tự tăng, tracking_number và status (mặc định "PREPARING") kèm mã 201 Created.

Chức năng GET /shipments (Lấy danh sách):

Đầu vào: Không yêu cầu tham số.

Đầu ra: Trả về danh sách chứa toàn bộ thông tin các mã vận đơn hiện có kèm mã 200 OK.

2. Thuật toán xử lý tuần tự
Quy trình nghiệp vụ của hai API được thực hiện qua các bước cụ thể:

API đăng ký vận đơn mới (POST):
Xác thực đầu vào bằng Pydantic. Mở kết nối Database. Chạy SELECT kiểm tra trùng bằng .filter().first(). Nếu đã tồn tại, lập tức trả lỗi 400 Bad Request. Nếu chưa tồn tại, chạy INSERT bằng .add() và .commit(), nạp lại dữ liệu bằng .refresh(). Cuối cùng đóng kết nối và trả về kết quả.

API lấy danh sách vận đơn (GET):
Mở kết nối Database. Gọi câu lệnh SELECT .all() để lấy toàn bộ danh sách. Đóng kết nối và trả về dữ liệu cho Client.

Phần 2:

'''
from typing import List
from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

DATABASE_URL = "mysql+pymysql://root:19112006@localhost:3306/connect_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class ShipmentModel(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    tracking_number = Column(String(50), unique=True, nullable=False)
    status = Column(String(50), default="PREPARING")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class ShipmentCreate(BaseModel):
    tracking_number: str = Field(..., min_length=3, max_length=50)


class ShipmentResponse(BaseModel):

    id: int
    tracking_number: str
    status: str

    class Config:
        from_attributes = True

app = FastAPI()

@app.post("/shipments", response_model=ShipmentResponse, status_code=status.HTTP_201_CREATED)

def create_shipment(payload: ShipmentCreate, db: Session = Depends(get_db)):

    existing_shipment = db.query(ShipmentModel).filter(
        ShipmentModel.tracking_number == payload.tracking_number
    ).first()

    if existing_shipment:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mã vận đơn này đã được khởi tạo trước đó"
        )

    new_shipment = ShipmentModel(
        tracking_number=payload.tracking_number
    )
    
    db.add(new_shipment)
    db.commit()
    db.refresh(new_shipment)


    return new_shipment

@app.get("/shipments", response_model=List[ShipmentResponse], status_code=status.HTTP_200_OK)

def get_all_shipments(db: Session = Depends(get_db)):
    shipments = db.query(ShipmentModel).all()
    return shipments