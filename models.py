from datetime import datetime, date
from sqlalchemy import Column, Integer, String, Float, Date, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from config import Base

class Clothing(Base):
    __tablename__ = "clothing"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    category = Column(String(50), nullable=False)
    size = Column(String(20), nullable=False)
    color = Column(String(50))
    price_per_day = Column(Float, nullable=False)
    deposit = Column(Float, nullable=False)
    status = Column(String(20), default="available")  # available, rented, cleaning, damaged, reserved
    description = Column(Text)
    added_date = Column(Date, default=date.today)
    
    rentals = relationship("RentalOrder", back_populates="clothing")
    appointments = relationship("Appointment", back_populates="clothing")
    cleaning_records = relationship("CleaningRecord", back_populates="clothing")
    damage_records = relationship("DamageRecord", back_populates="clothing")

class Customer(Base):
    __tablename__ = "customer"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    phone = Column(String(20), unique=True, nullable=False)
    id_card = Column(String(50), unique=True)
    address = Column(Text)
    registration_date = Column(DateTime, default=datetime.now)
    
    rentals = relationship("RentalOrder", back_populates="customer")
    appointments = relationship("Appointment", back_populates="customer")

class Appointment(Base):
    __tablename__ = "appointment"
    
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customer.id"), nullable=False)
    clothing_id = Column(Integer, ForeignKey("clothing.id"), nullable=False)
    appointment_date = Column(DateTime, nullable=False)
    end_time = Column(DateTime)
    status = Column(String(20), default="scheduled")  # scheduled, completed, cancelled, no_show
    notes = Column(Text)
    
    customer = relationship("Customer", back_populates="appointments")
    clothing = relationship("Clothing", back_populates="appointments")

class RentalOrder(Base):
    __tablename__ = "rental_order"
    
    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(50), unique=True, nullable=False)
    customer_id = Column(Integer, ForeignKey("customer.id"), nullable=False)
    clothing_id = Column(Integer, ForeignKey("clothing.id"), nullable=False)
    rental_date = Column(Date, nullable=False)
    expected_return_date = Column(Date, nullable=False)
    actual_return_date = Column(Date)
    daily_price = Column(Float, nullable=False)
    deposit = Column(Float, nullable=False)
    total_amount = Column(Float, nullable=False)
    paid_amount = Column(Float, default=0)
    status = Column(String(20), default="pending")  # pending, confirmed, picked_up, returned, cancelled, overdue
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    customer = relationship("Customer", back_populates="rentals")
    clothing = relationship("Clothing", back_populates="rentals")
    late_fees = relationship("LateFee", back_populates="order")
    damage_records = relationship("DamageRecord", back_populates="order")
    payments = relationship("Payment", back_populates="order")

class CleaningRecord(Base):
    __tablename__ = "cleaning_record"
    
    id = Column(Integer, primary_key=True, index=True)
    clothing_id = Column(Integer, ForeignKey("clothing.id"), nullable=False)
    cleaned_date = Column(Date, nullable=False)
    cleaned_by = Column(String(100))
    cleaning_method = Column(String(100))
    cost = Column(Float, default=0)
    notes = Column(Text)
    
    clothing = relationship("Clothing", back_populates="cleaning_records")

class DamageRecord(Base):
    __tablename__ = "damage_record"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("rental_order.id"))
    clothing_id = Column(Integer, ForeignKey("clothing.id"), nullable=False)
    damage_date = Column(Date, default=date.today)
    damage_description = Column(Text, nullable=False)
    repair_cost = Column(Float, default=0)
    compensation_amount = Column(Float, default=0)
    status = Column(String(20), default="reported")  # reported, repaired, compensated, written_off
    notes = Column(Text)
    
    order = relationship("RentalOrder", back_populates="damage_records")
    clothing = relationship("Clothing", back_populates="damage_records")

class LateFee(Base):
    __tablename__ = "late_fee"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("rental_order.id"), nullable=False)
    late_days = Column(Integer, nullable=False)
    daily_rate = Column(Float, nullable=False)
    total_late_fee = Column(Float, nullable=False)
    is_paid = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    
    order = relationship("RentalOrder", back_populates="late_fees")

class Payment(Base):
    __tablename__ = "payment"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("rental_order.id"), nullable=False)
    payment_type = Column(String(50), nullable=False)  # deposit, rental, late_fee, compensation
    amount = Column(Float, nullable=False)
    payment_method = Column(String(50))  # cash, card, wechat, alipay
    payment_date = Column(DateTime, default=datetime.now)
    transaction_id = Column(String(100))
    notes = Column(Text)
    
    order = relationship("RentalOrder", back_populates="payments")
