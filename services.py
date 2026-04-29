from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from models import (
    Clothing, Customer, Appointment, RentalOrder, 
    CleaningRecord, DamageRecord, LateFee, Payment
)
from config import SessionLocal, init_db
import random
import string

def generate_order_number():
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"REN{timestamp}{random_suffix}"

class ClothingService:
    @staticmethod
    def add_clothing(db: Session, name: str, category: str, size: str, color: str, 
                     price_per_day: float, deposit: float, description: str = ""):
        clothing = Clothing(
            name=name,
            category=category,
            size=size,
            color=color,
            price_per_day=price_per_day,
            deposit=deposit,
            description=description,
            status="available"
        )
        db.add(clothing)
        db.commit()
        db.refresh(clothing)
        return clothing
    
    @staticmethod
    def get_all_clothing(db: Session, status: str = None):
        query = db.query(Clothing)
        if status:
            query = query.filter(Clothing.status == status)
        return query.all()
    
    @staticmethod
    def search_clothing(db: Session, keyword: str = None, category: str = None, 
                       size: str = None, status: str = None):
        query = db.query(Clothing)
        if keyword:
            query = query.filter(
                or_(
                    Clothing.name.contains(keyword),
                    Clothing.description.contains(keyword)
                )
            )
        if category:
            query = query.filter(Clothing.category == category)
        if size:
            query = query.filter(Clothing.size == size)
        if status:
            query = query.filter(Clothing.status == status)
        return query.all()
    
    @staticmethod
    def update_clothing_status(db: Session, clothing_id: int, status: str):
        clothing = db.query(Clothing).filter(Clothing.id == clothing_id).first()
        if clothing:
            clothing.status = status
            db.commit()
            return True
        return False
    
    @staticmethod
    def update_clothing(db: Session, clothing_id: int, **kwargs):
        clothing = db.query(Clothing).filter(Clothing.id == clothing_id).first()
        if clothing:
            for key, value in kwargs.items():
                if hasattr(clothing, key):
                    setattr(clothing, key, value)
            db.commit()
            return True
        return False

class CustomerService:
    @staticmethod
    def add_customer(db: Session, name: str, phone: str, id_card: str = None, address: str = None):
        existing = db.query(Customer).filter(Customer.phone == phone).first()
        if existing:
            return existing
        
        customer = Customer(
            name=name,
            phone=phone,
            id_card=id_card,
            address=address
        )
        db.add(customer)
        db.commit()
        db.refresh(customer)
        return customer
    
    @staticmethod
    def get_customer_by_phone(db: Session, phone: str):
        return db.query(Customer).filter(Customer.phone == phone).first()
    
    @staticmethod
    def search_customers(db: Session, keyword: str = None):
        query = db.query(Customer)
        if keyword:
            query = query.filter(
                or_(
                    Customer.name.contains(keyword),
                    Customer.phone.contains(keyword)
                )
            )
        return query.all()

class AppointmentService:
    @staticmethod
    def create_appointment(db: Session, customer_id: int, clothing_id: int, 
                          appointment_date: datetime, notes: str = ""):
        clothing = db.query(Clothing).filter(Clothing.id == clothing_id).first()
        if not clothing or clothing.status != "available":
            return None, "该服装当前不可预约"
        
        appointment = Appointment(
            customer_id=customer_id,
            clothing_id=clothing_id,
            appointment_date=appointment_date,
            status="scheduled",
            notes=notes
        )
        db.add(appointment)
        db.commit()
        db.refresh(appointment)
        return appointment, "预约成功"
    
    @staticmethod
    def cancel_appointment(db: Session, appointment_id: int):
        appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
        if appointment:
            appointment.status = "cancelled"
            db.commit()
            return True
        return False
    
    @staticmethod
    def complete_appointment(db: Session, appointment_id: int):
        appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
        if appointment:
            appointment.status = "completed"
            appointment.end_time = datetime.now()
            db.commit()
            return True
        return False
    
    @staticmethod
    def get_appointments_by_date(db: Session, appointment_date: date):
        start_of_day = datetime.combine(appointment_date, datetime.min.time())
        end_of_day = datetime.combine(appointment_date, datetime.max.time())
        return db.query(Appointment).filter(
            Appointment.appointment_date >= start_of_day,
            Appointment.appointment_date <= end_of_day
        ).all()

class RentalService:
    @staticmethod
    def create_rental(db: Session, customer_id: int, clothing_id: int, 
                      rental_date: date, expected_return_date: date, 
                      paid_amount: float = 0, payment_method: str = None):
        clothing = db.query(Clothing).filter(Clothing.id == clothing_id).first()
        if not clothing:
            return None, "服装不存在"
        
        if clothing.status not in ["available", "reserved"]:
            return None, f"该服装当前状态为{clothing.status}，无法租赁"
        
        rental_days = (expected_return_date - rental_date).days
        if rental_days <= 0:
            return None, "归还日期必须晚于租赁日期"
        
        total_amount = rental_days * clothing.price_per_day
        deposit = clothing.deposit
        
        order_number = generate_order_number()
        
        order = RentalOrder(
            order_number=order_number,
            customer_id=customer_id,
            clothing_id=clothing_id,
            rental_date=rental_date,
            expected_return_date=expected_return_date,
            daily_price=clothing.price_per_day,
            deposit=deposit,
            total_amount=total_amount,
            paid_amount=paid_amount,
            status="confirmed"
        )
        db.add(order)
        
        ClothingService.update_clothing_status(db, clothing_id, "rented")
        
        if paid_amount > 0:
            payment = Payment(
                order=order,
                payment_type="rental",
                amount=paid_amount,
                payment_method=payment_method
            )
            db.add(payment)
        
        db.commit()
        db.refresh(order)
        return order, "租赁订单创建成功"
    
    @staticmethod
    def return_clothing(db: Session, order_id: int, actual_return_date: date = None, 
                       check_damage: bool = False):
        order = db.query(RentalOrder).filter(RentalOrder.id == order_id).first()
        if not order:
            return None, "订单不存在"
        
        if order.status in ["returned", "cancelled"]:
            return None, f"订单当前状态为{order.status}，无法归还"
        
        if actual_return_date is None:
            actual_return_date = date.today()
        
        order.actual_return_date = actual_return_date
        order.status = "returned"
        
        late_days = (actual_return_date - order.expected_return_date).days
        if late_days > 0:
            daily_rate = order.daily_price
            total_late_fee = late_days * daily_rate
            
            late_fee = LateFee(
                order=order,
                late_days=late_days,
                daily_rate=daily_rate,
                total_late_fee=total_late_fee,
                is_paid=False
            )
            db.add(late_fee)
        
        clothing_status = "cleaning" if not check_damage else "available"
        ClothingService.update_clothing_status(db, order.clothing_id, clothing_status)
        
        if clothing_status == "cleaning":
            cleaning_record = CleaningRecord(
                clothing_id=order.clothing_id,
                cleaned_date=actual_return_date
            )
            db.add(cleaning_record)
        
        db.commit()
        db.refresh(order)
        
        message = "归还成功"
        if late_days > 0:
            message += f"，逾期{late_days}天，产生逾期费用{total_late_fee}元"
        
        return order, message
    
    @staticmethod
    def cancel_order(db: Session, order_id: int):
        order = db.query(RentalOrder).filter(RentalOrder.id == order_id).first()
        if not order:
            return False, "订单不存在"
        
        if order.status != "confirmed":
            return False, f"订单当前状态为{order.status}，无法取消"
        
        order.status = "cancelled"
        ClothingService.update_clothing_status(db, order.clothing_id, "available")
        db.commit()
        return True, "订单已取消"
    
    @staticmethod
    def get_orders_by_status(db: Session, status: str):
        return db.query(RentalOrder).filter(RentalOrder.status == status).all()
    
    @staticmethod
    def get_overdue_orders(db: Session):
        today = date.today()
        return db.query(RentalOrder).filter(
            RentalOrder.status == "picked_up",
            RentalOrder.expected_return_date < today
        ).all()

class CleaningService:
    @staticmethod
    def add_cleaning_record(db: Session, clothing_id: int, cleaned_by: str = None,
                           cleaning_method: str = None, cost: float = 0, notes: str = None):
        clothing = db.query(Clothing).filter(Clothing.id == clothing_id).first()
        if not clothing:
            return None, "服装不存在"
        
        record = CleaningRecord(
            clothing_id=clothing_id,
            cleaned_date=date.today(),
            cleaned_by=cleaned_by,
            cleaning_method=cleaning_method,
            cost=cost,
            notes=notes
        )
        db.add(record)
        
        if clothing.status == "cleaning":
            ClothingService.update_clothing_status(db, clothing_id, "available")
        
        db.commit()
        db.refresh(record)
        return record, "清洗记录添加成功"
    
    @staticmethod
    def get_cleaning_records(db: Session, clothing_id: int = None):
        query = db.query(CleaningRecord)
        if clothing_id:
            query = query.filter(CleaningRecord.clothing_id == clothing_id)
        return query.all()

class DamageService:
    @staticmethod
    def report_damage(db: Session, order_id: int, clothing_id: int, 
                      damage_description: str, repair_cost: float = 0,
                      compensation_amount: float = 0, notes: str = None):
        clothing = db.query(Clothing).filter(Clothing.id == clothing_id).first()
        if not clothing:
            return None, "服装不存在"
        
        damage_record = DamageRecord(
            order_id=order_id,
            clothing_id=clothing_id,
            damage_date=date.today(),
            damage_description=damage_description,
            repair_cost=repair_cost,
            compensation_amount=compensation_amount,
            status="reported",
            notes=notes
        )
        db.add(damage_record)
        
        ClothingService.update_clothing_status(db, clothing_id, "damaged")
        
        db.commit()
        db.refresh(damage_record)
        return damage_record, "损坏记录添加成功"
    
    @staticmethod
    def resolve_damage(db: Session, damage_id: int, status: str, 
                      actual_compensation: float = None):
        damage = db.query(DamageRecord).filter(DamageRecord.id == damage_id).first()
        if not damage:
            return None, "损坏记录不存在"
        
        damage.status = status
        if actual_compensation is not None:
            damage.compensation_amount = actual_compensation
        
        if status in ["repaired", "compensated"]:
            ClothingService.update_clothing_status(db, damage.clothing_id, "cleaning")
        
        db.commit()
        return damage, "损坏记录已更新"
    
    @staticmethod
    def get_damage_records(db: Session, status: str = None):
        query = db.query(DamageRecord)
        if status:
            query = query.filter(DamageRecord.status == status)
        return query.all()

class StatisticsService:
    @staticmethod
    def get_daily_statistics(db: Session, target_date: date):
        start_of_day = datetime.combine(target_date, datetime.min.time())
        end_of_day = datetime.combine(target_date, datetime.max.time())
        
        daily_orders = db.query(RentalOrder).filter(
            RentalOrder.created_at >= start_of_day,
            RentalOrder.created_at <= end_of_day
        ).all()
        
        daily_revenue = sum(order.total_amount for order in daily_orders if order.status != "cancelled")
        daily_deposits = sum(order.deposit for order in daily_orders if order.status != "cancelled")
        
        return {
            "date": target_date,
            "total_orders": len(daily_orders),
            "total_revenue": daily_revenue,
            "total_deposits": daily_deposits
        }
    
    @staticmethod
    def get_monthly_statistics(db: Session, year: int, month: int):
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month + 1, 1)
        
        monthly_orders = db.query(RentalOrder).filter(
            RentalOrder.rental_date >= start_date,
            RentalOrder.rental_date < end_date
        ).all()
        
        total_revenue = sum(order.total_amount for order in monthly_orders if order.status != "cancelled")
        total_deposits = sum(order.deposit for order in monthly_orders if order.status != "cancelled")
        completed_orders = sum(1 for order in monthly_orders if order.status == "returned")
        cancelled_orders = sum(1 for order in monthly_orders if order.status == "cancelled")
        
        return {
            "year": year,
            "month": month,
            "total_orders": len(monthly_orders),
            "completed_orders": completed_orders,
            "cancelled_orders": cancelled_orders,
            "total_revenue": total_revenue,
            "total_deposits": total_deposits
        }
    
    @staticmethod
    def get_clothing_utilization(db: Session, days: int = 30):
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        
        clothing_list = db.query(Clothing).all()
        utilization_report = []
        
        for clothing in clothing_list:
            rental_count = db.query(RentalOrder).filter(
                RentalOrder.clothing_id == clothing.id,
                RentalOrder.rental_date >= start_date,
                RentalOrder.rental_date <= end_date,
                RentalOrder.status != "cancelled"
            ).count()
            
            utilization_report.append({
                "clothing_id": clothing.id,
                "name": clothing.name,
                "category": clothing.category,
                "status": clothing.status,
                "rental_count": rental_count,
                "price_per_day": clothing.price_per_day
            })
        
        return utilization_report
    
    @staticmethod
    def get_overdue_statistics(db: Session):
        overdue_orders = db.query(RentalOrder).filter(
            RentalOrder.status == "picked_up",
            RentalOrder.expected_return_date < date.today()
        ).all()
        
        total_overdue = len(overdue_orders)
        total_late_days = 0
        estimated_late_fees = 0
        
        for order in overdue_orders:
            late_days = (date.today() - order.expected_return_date).days
            total_late_days += late_days
            estimated_late_fees += late_days * order.daily_price
        
        return {
            "total_overdue_orders": total_overdue,
            "total_late_days": total_late_days,
            "estimated_late_fees": estimated_late_fees
        }
    
    @staticmethod
    def get_damage_statistics(db: Session):
        pending_damages = db.query(DamageRecord).filter(DamageRecord.status == "reported").count()
        total_compensation = db.query(func.sum(DamageRecord.compensation_amount)).filter(
            DamageRecord.status.in_(["compensated", "repaired"])
        ).scalar() or 0
        
        return {
            "pending_damages": pending_damages,
            "total_compensation": total_compensation
        }
