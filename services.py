from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, or_, and_
from sqlalchemy.exc import SQLAlchemyError
from models import (
    Clothing, Customer, Appointment, RentalOrder, 
    CleaningRecord, DamageRecord, LateFee, Payment
)
from config import SessionLocal, init_db
from utils import (
    validate_phone, validate_id_card, validate_positive_number, 
    validate_date_range, validate_clothing_status, validate_order_status,
    sanitize_string, ValidationError, validate_and_sanitize_clothing_data,
    validate_and_sanitize_customer_data, validate_and_sanitize_rental_data
)
import random
import string

def generate_order_number():
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"REN{timestamp}{random_suffix}"

class TransactionError(Exception):
    def __init__(self, message: str, original_error: Exception = None):
        self.message = message
        self.original_error = original_error
        super().__init__(self.message)

def handle_transaction_error(db: Session, error: Exception, operation: str) -> TransactionError:
    try:
        db.rollback()
    except:
        pass
    return TransactionError(f"{operation}失败: {str(error)}", error)

class PaymentService:
    @staticmethod
    def add_payment(db: Session, order_id: int, payment_type: str, amount: float, 
                   payment_method: str = None, transaction_id: str = None, notes: str = None):
        if not validate_positive_number(amount) or amount <= 0:
            return None, "支付金额必须大于0"
        
        valid_types = ["deposit", "rental", "late_fee", "compensation", "deposit_refund"]
        if payment_type not in valid_types:
            return None, f"无效的支付类型，有效类型: {valid_types}"
        
        try:
            order = db.query(RentalOrder).filter(RentalOrder.id == order_id).first()
            if not order:
                return None, "订单不存在"
            
            payment = Payment(
                order_id=order_id,
                payment_type=payment_type,
                amount=amount,
                payment_method=payment_method,
                transaction_id=transaction_id,
                notes=notes
            )
            db.add(payment)
            
            if payment_type != "deposit_refund":
                order.paid_amount += amount
            
            db.flush()
            return payment, "支付记录添加成功"
        except SQLAlchemyError as e:
            return None, f"数据库错误: {str(e)}"
    
    @staticmethod
    def get_payments_by_order(db: Session, order_id: int):
        return db.query(Payment).filter(Payment.order_id == order_id).order_by(Payment.payment_date).all()
    
    @staticmethod
    def get_payments_by_type(db: Session, payment_type: str):
        return db.query(Payment).filter(Payment.payment_type == payment_type).order_by(Payment.payment_date.desc()).all()
    
    @staticmethod
    def get_payment_summary(db: Session, order_id: int):
        payments = db.query(Payment).filter(Payment.order_id == order_id).all()
        
        total_paid = sum(p.amount for p in payments if p.payment_type != "deposit_refund")
        total_refunded = sum(p.amount for p in payments if p.payment_type == "deposit_refund")
        
        deposit_paid = sum(p.amount for p in payments if p.payment_type == "deposit")
        deposit_refunded = sum(p.amount for p in payments if p.payment_type == "deposit_refund")
        
        return {
            "total_paid": total_paid,
            "total_refunded": total_refunded,
            "net_paid": total_paid - total_refunded,
            "deposit_paid": deposit_paid,
            "deposit_refunded": deposit_refunded,
            "deposit_balance": deposit_paid - deposit_refunded
        }
    
    @staticmethod
    def refund_deposit(db: Session, order_id: int, amount: float = None, payment_method: str = None):
        order = db.query(RentalOrder).filter(RentalOrder.id == order_id).first()
        if not order:
            return None, "订单不存在"
        
        if order.status != "returned":
            return None, "只有已归还的订单才能退还押金"
        
        summary = PaymentService.get_payment_summary(db, order_id)
        max_refund = min(order.deposit, summary['deposit_balance'])
        
        if amount is None:
            amount = max_refund
        elif amount > max_refund:
            return None, f"退还金额不能超过可退还金额 ¥{max_refund:.2f}"
        
        if amount <= 0:
            return None, "退还金额必须大于0"
        
        try:
            payment, message = PaymentService.add_payment(
                db, order_id, "deposit_refund", amount, payment_method,
                notes=f"押金退还，原押金: ¥{order.deposit:.2f}"
            )
            
            if payment:
                db.commit()
                return payment, f"押金退还成功: ¥{amount:.2f}"
            return None, message
        except SQLAlchemyError as e:
            db.rollback()
            return None, f"押金退还失败: {str(e)}"

class ClothingService:
    @staticmethod
    def add_clothing(db: Session, name: str, category: str, size: str, color: str, 
                     price_per_day: float, deposit: float, description: str = ""):
        try:
            data = validate_and_sanitize_clothing_data({
                'name': name,
                'category': category,
                'size': size,
                'color': color,
                'price_per_day': price_per_day,
                'deposit': deposit,
                'description': description
            })
        except ValidationError as e:
            return None, str(e)
        
        try:
            clothing = Clothing(
                name=data['name'],
                category=data['category'],
                size=data['size'],
                color=data['color'],
                price_per_day=data['price_per_day'],
                deposit=data['deposit'],
                description=data['description'],
                status="available"
            )
            db.add(clothing)
            db.flush()
            return clothing, "服装添加成功"
        except SQLAlchemyError as e:
            db.rollback()
            return None, f"数据库错误: {str(e)}"
    
    @staticmethod
    def get_all_clothing(db: Session, status: str = None):
        query = db.query(Clothing)
        if status and validate_clothing_status(status):
            query = query.filter(Clothing.status == status)
        return query.order_by(Clothing.id).all()
    
    @staticmethod
    def get_clothing_by_id(db: Session, clothing_id: int):
        return db.query(Clothing).filter(Clothing.id == clothing_id).first()
    
    @staticmethod
    def search_clothing(db: Session, keyword: str = None, category: str = None, 
                       size: str = None, status: str = None, min_price: float = None,
                       max_price: float = None):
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
        if status and validate_clothing_status(status):
            query = query.filter(Clothing.status == status)
        if min_price is not None and validate_positive_number(min_price):
            query = query.filter(Clothing.price_per_day >= min_price)
        if max_price is not None and validate_positive_number(max_price):
            query = query.filter(Clothing.price_per_day <= max_price)
        
        return query.order_by(Clothing.id).all()
    
    @staticmethod
    def get_clothing_categories(db: Session):
        categories = db.query(Clothing.category).distinct().all()
        return [c[0] for c in categories if c[0]]
    
    @staticmethod
    def update_clothing_status(db: Session, clothing_id: int, status: str):
        if not validate_clothing_status(status):
            return False, f"无效的服装状态，有效状态: available, rented, cleaning, damaged, reserved"
        
        clothing = db.query(Clothing).filter(Clothing.id == clothing_id).first()
        if clothing:
            clothing.status = status
            db.flush()
            return True, "状态更新成功"
        return False, "服装不存在"
    
    @staticmethod
    def update_clothing(db: Session, clothing_id: int, **kwargs):
        clothing = db.query(Clothing).filter(Clothing.id == clothing_id).first()
        if not clothing:
            return False, "服装不存在"
        
        for key, value in kwargs.items():
            if hasattr(clothing, key):
                if key == 'price_per_day' and not validate_positive_number(value):
                    return False, "日租金必须为非负数"
                if key == 'deposit' and not validate_positive_number(value):
                    return False, "押金必须为非负数"
                if key == 'status' and not validate_clothing_status(value):
                    return False, f"无效的服装状态"
                
                setattr(clothing, key, value)
        
        db.flush()
        return True, "服装信息更新成功"
    
    @staticmethod
    def delete_clothing(db: Session, clothing_id: int):
        clothing = db.query(Clothing).filter(Clothing.id == clothing_id).first()
        if not clothing:
            return False, "服装不存在"
        
        if clothing.status == "rented":
            return False, "该服装正在租赁中，无法删除"
        
        try:
            db.query(Appointment).filter(Appointment.clothing_id == clothing_id).delete()
            db.query(CleaningRecord).filter(CleaningRecord.clothing_id == clothing_id).delete()
            db.query(DamageRecord).filter(DamageRecord.clothing_id == clothing_id).delete()
            db.query(RentalOrder).filter(RentalOrder.clothing_id == clothing_id).delete()
            
            db.delete(clothing)
            db.commit()
            return True, "服装删除成功"
        except SQLAlchemyError as e:
            db.rollback()
            return False, f"删除失败: {str(e)}"

class CustomerService:
    @staticmethod
    def add_customer(db: Session, name: str, phone: str, id_card: str = None, address: str = None):
        try:
            data = validate_and_sanitize_customer_data({
                'name': name,
                'phone': phone,
                'id_card': id_card,
                'address': address
            })
        except ValidationError as e:
            return None, str(e)
        
        try:
            existing = db.query(Customer).filter(Customer.phone == data['phone']).first()
            if existing:
                return existing, "客户已存在，返回现有客户信息"
            
            customer = Customer(
                name=data['name'],
                phone=data['phone'],
                id_card=data['id_card'],
                address=data['address']
            )
            db.add(customer)
            db.flush()
            return customer, "客户添加成功"
        except SQLAlchemyError as e:
            db.rollback()
            return None, f"数据库错误: {str(e)}"
    
    @staticmethod
    def get_customer_by_id(db: Session, customer_id: int):
        return db.query(Customer).filter(Customer.id == customer_id).first()
    
    @staticmethod
    def get_customer_by_phone(db: Session, phone: str):
        if not validate_phone(phone):
            return None
        return db.query(Customer).filter(Customer.phone == phone).first()
    
    @staticmethod
    def get_all_customers(db: Session):
        return db.query(Customer).order_by(Customer.id).all()
    
    @staticmethod
    def search_customers(db: Session, keyword: str = None, min_rentals: int = None):
        query = db.query(Customer)
        
        if keyword:
            query = query.filter(
                or_(
                    Customer.name.contains(keyword),
                    Customer.phone.contains(keyword)
                )
            )
        
        customers = query.order_by(Customer.id).all()
        
        if min_rentals is not None and min_rentals > 0:
            customers = [c for c in customers if len(c.rentals) >= min_rentals]
        
        return customers
    
    @staticmethod
    def update_customer(db: Session, customer_id: int, **kwargs):
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            return False, "客户不存在"
        
        for key, value in kwargs.items():
            if hasattr(customer, key):
                if key == 'phone' and not validate_phone(value):
                    return False, "手机号码格式不正确"
                if key == 'id_card' and value and not validate_id_card(value):
                    return False, "身份证号码格式不正确"
                
                setattr(customer, key, value)
        
        db.flush()
        return True, "客户信息更新成功"
    
    @staticmethod
    def get_customer_rental_history(db: Session, customer_id: int):
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            return None, "客户不存在"
        return customer.rentals, "获取成功"

class AppointmentService:
    @staticmethod
    def create_appointment(db: Session, customer_id: int, clothing_id: int, 
                          appointment_date: datetime, notes: str = ""):
        if not customer_id or not clothing_id:
            return None, "客户ID和服装ID不能为空"
        
        if not appointment_date:
            return None, "预约时间不能为空"
        
        try:
            clothing = db.query(Clothing).filter(Clothing.id == clothing_id).first()
            if not clothing:
                return None, "服装不存在"
            
            if clothing.status != "available":
                return None, f"该服装当前状态为{clothing.status}，无法预约"
            
            customer = db.query(Customer).filter(Customer.id == customer_id).first()
            if not customer:
                return None, "客户不存在"
            
            appointment = Appointment(
                customer_id=customer_id,
                clothing_id=clothing_id,
                appointment_date=appointment_date,
                status="scheduled",
                notes=sanitize_string(notes)
            )
            db.add(appointment)
            db.flush()
            return appointment, "预约成功"
        except SQLAlchemyError as e:
            db.rollback()
            return None, f"数据库错误: {str(e)}"
    
    @staticmethod
    def get_appointment_by_id(db: Session, appointment_id: int):
        return db.query(Appointment).filter(Appointment.id == appointment_id).first()
    
    @staticmethod
    def cancel_appointment(db: Session, appointment_id: int, reason: str = ""):
        appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
        if not appointment:
            return False, "预约不存在"
        
        if appointment.status in ["completed", "cancelled"]:
            return False, f"预约当前状态为{appointment.status}，无法取消"
        
        appointment.status = "cancelled"
        if reason:
            appointment.notes = (appointment.notes or "") + f"\n取消原因: {reason}"
        
        db.flush()
        return True, "预约已取消"
    
    @staticmethod
    def complete_appointment(db: Session, appointment_id: int, notes: str = ""):
        appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
        if not appointment:
            return False, "预约不存在"
        
        if appointment.status != "scheduled":
            return False, f"预约当前状态为{appointment.status}，无法完成"
        
        appointment.status = "completed"
        appointment.end_time = datetime.now()
        if notes:
            appointment.notes = (appointment.notes or "") + f"\n完成备注: {notes}"
        
        db.flush()
        return True, "预约已完成"
    
    @staticmethod
    def get_appointments_by_date(db: Session, appointment_date: date):
        start_of_day = datetime.combine(appointment_date, datetime.min.time())
        end_of_day = datetime.combine(appointment_date, datetime.max.time())
        return db.query(Appointment).filter(
            Appointment.appointment_date >= start_of_day,
            Appointment.appointment_date <= end_of_day
        ).order_by(Appointment.appointment_date).all()
    
    @staticmethod
    def get_appointments_by_customer(db: Session, customer_id: int):
        return db.query(Appointment).filter(Appointment.customer_id == customer_id).order_by(Appointment.appointment_date.desc()).all()
    
    @staticmethod
    def get_upcoming_appointments(db: Session, days: int = 7):
        now = datetime.now()
        end_date = now + timedelta(days=days)
        return db.query(Appointment).filter(
            Appointment.appointment_date >= now,
            Appointment.appointment_date <= end_date,
            Appointment.status == "scheduled"
        ).order_by(Appointment.appointment_date).all()

class RentalService:
    @staticmethod
    def create_rental(db: Session, customer_id: int, clothing_id: int, 
                      rental_date: date, expected_return_date: date, 
                      paid_amount: float = 0, payment_method: str = None,
                      notes: str = None):
        try:
            try:
                data = validate_and_sanitize_rental_data({
                    'customer_id': customer_id,
                    'clothing_id': clothing_id,
                    'rental_date': rental_date,
                    'expected_return_date': expected_return_date,
                    'paid_amount': paid_amount,
                    'payment_method': payment_method
                })
            except ValidationError as e:
                return None, str(e)
            
            clothing = db.query(Clothing).filter(
                Clothing.id == clothing_id
            ).with_for_update().first()
            
            if not clothing:
                return None, "服装不存在"
            
            if clothing.status not in ["available", "reserved"]:
                return None, f"该服装当前状态为{clothing.status}，无法租赁"
            
            customer = db.query(Customer).filter(Customer.id == customer_id).first()
            if not customer:
                return None, "客户不存在"
            
            rental_days = (expected_return_date - rental_date).days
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
                status="confirmed",
                notes=sanitize_string(notes)
            )
            db.add(order)
            db.flush()
            
            clothing.status = "rented"
            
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
            
        except SQLAlchemyError as e:
            db.rollback()
            return None, f"创建订单失败: {str(e)}"
    
    @staticmethod
    def get_order_by_id(db: Session, order_id: int):
        return db.query(RentalOrder).filter(RentalOrder.id == order_id).first()
    
    @staticmethod
    def get_order_by_number(db: Session, order_number: str):
        return db.query(RentalOrder).filter(RentalOrder.order_number == order_number).first()
    
    @staticmethod
    def return_clothing(db: Session, order_id: int, actual_return_date: date = None, 
                       check_damage: bool = False, damage_description: str = None):
        try:
            order = db.query(RentalOrder).filter(RentalOrder.id == order_id).with_for_update().first()
            if not order:
                return None, "订单不存在"
            
            if order.status in ["returned", "cancelled"]:
                return None, f"订单当前状态为{order.status}，无法归还"
            
            if actual_return_date is None:
                actual_return_date = date.today()
            
            order.actual_return_date = actual_return_date
            order.status = "returned"
            
            late_days = (actual_return_date - order.expected_return_date).days
            total_late_fee = 0
            
            if late_days > 0:
                daily_rate = order.daily_price
                total_late_fee = late_days * daily_rate
                
                late_fee_record = LateFee(
                    order=order,
                    late_days=late_days,
                    daily_rate=daily_rate,
                    total_late_fee=total_late_fee,
                    is_paid=False
                )
                db.add(late_fee_record)
            
            if damage_description and damage_description.strip():
                damage_record = DamageRecord(
                    order_id=order.id,
                    clothing_id=order.clothing_id,
                    damage_date=actual_return_date,
                    damage_description=damage_description,
                    status="reported"
                )
                db.add(damage_record)
                ClothingService.update_clothing_status(db, order.clothing_id, "damaged")
            else:
                if check_damage:
                    ClothingService.update_clothing_status(db, order.clothing_id, "available")
                else:
                    ClothingService.update_clothing_status(db, order.clothing_id, "cleaning")
                    cleaning_record = CleaningRecord(
                        clothing_id=order.clothing_id,
                        cleaned_date=actual_return_date
                    )
                    db.add(cleaning_record)
            
            db.commit()
            db.refresh(order)
            
            message = "归还成功"
            if late_days > 0:
                message += f"，逾期{late_days}天，产生逾期费用¥{total_late_fee:.2f}"
            
            return order, message
            
        except SQLAlchemyError as e:
            db.rollback()
            return None, f"归还失败: {str(e)}"
    
    @staticmethod
    def update_order(db: Session, order_id: int, **kwargs):
        order = db.query(RentalOrder).filter(RentalOrder.id == order_id).first()
        if not order:
            return False, "订单不存在"
        
        if order.status in ["returned", "cancelled"]:
            return False, f"订单当前状态为{order.status}，无法修改"
        
        for key, value in kwargs.items():
            if hasattr(order, key):
                if key == 'status' and not validate_order_status(value):
                    return False, f"无效的订单状态"
                if key == 'paid_amount' and not validate_positive_number(value):
                    return False, "支付金额必须为非负数"
                
                setattr(order, key, value)
        
        db.flush()
        return True, "订单信息更新成功"
    
    @staticmethod
    def extend_rental(db: Session, order_id: int, new_return_date: date):
        try:
            order = db.query(RentalOrder).filter(RentalOrder.id == order_id).with_for_update().first()
            if not order:
                return None, "订单不存在"
            
            if order.status != "confirmed":
                return None, f"订单当前状态为{order.status}，无法续租"
            
            if new_return_date <= order.expected_return_date:
                return None, "新的归还日期必须晚于当前预计归还日期"
            
            additional_days = (new_return_date - order.expected_return_date).days
            additional_amount = additional_days * order.daily_price
            
            order.expected_return_date = new_return_date
            order.total_amount += additional_amount
            
            db.commit()
            db.refresh(order)
            
            return order, f"续租成功，增加{additional_days}天，额外费用¥{additional_amount:.2f}"
            
        except SQLAlchemyError as e:
            db.rollback()
            return None, f"续租失败: {str(e)}"
    
    @staticmethod
    def cancel_order(db: Session, order_id: int, reason: str = ""):
        try:
            order = db.query(RentalOrder).filter(RentalOrder.id == order_id).with_for_update().first()
            if not order:
                return False, "订单不存在"
            
            if order.status != "confirmed":
                return False, f"订单当前状态为{order.status}，无法取消"
            
            order.status = "cancelled"
            if reason:
                order.notes = (order.notes or "") + f"\n取消原因: {reason}"
            
            ClothingService.update_clothing_status(db, order.clothing_id, "available")
            
            db.commit()
            return True, "订单已取消"
            
        except SQLAlchemyError as e:
            db.rollback()
            return False, f"取消订单失败: {str(e)}"
    
    @staticmethod
    def get_orders_by_status(db: Session, status: str):
        if status and not validate_order_status(status):
            return []
        return db.query(RentalOrder).filter(RentalOrder.status == status).order_by(RentalOrder.id).all()
    
    @staticmethod
    def get_orders_by_customer(db: Session, customer_id: int):
        return db.query(RentalOrder).filter(RentalOrder.customer_id == customer_id).order_by(RentalOrder.created_at.desc()).all()
    
    @staticmethod
    def get_orders_by_date_range(db: Session, start_date: date, end_date: date, date_type: str = "rental"):
        query = db.query(RentalOrder)
        
        if date_type == "rental":
            query = query.filter(
                RentalOrder.rental_date >= start_date,
                RentalOrder.rental_date <= end_date
            )
        elif date_type == "expected_return":
            query = query.filter(
                RentalOrder.expected_return_date >= start_date,
                RentalOrder.expected_return_date <= end_date
            )
        elif date_type == "actual_return":
            query = query.filter(
                RentalOrder.actual_return_date >= start_date,
                RentalOrder.actual_return_date <= end_date
            )
        
        return query.order_by(RentalOrder.id).all()
    
    @staticmethod
    def get_overdue_orders(db: Session):
        today = date.today()
        return db.query(RentalOrder).filter(
            RentalOrder.status == "confirmed",
            RentalOrder.expected_return_date < today
        ).order_by(RentalOrder.expected_return_date).all()
    
    @staticmethod
    def check_and_update_overdue_orders(db: Session):
        today = date.today()
        overdue_orders = db.query(RentalOrder).filter(
            RentalOrder.status == "confirmed",
            RentalOrder.expected_return_date < today
        ).all()
        
        count = 0
        for order in overdue_orders:
            order.status = "overdue"
            count += 1
        
        if count > 0:
            db.commit()
        
        return count

class CleaningService:
    @staticmethod
    def add_cleaning_record(db: Session, clothing_id: int, cleaned_by: str = None,
                           cleaning_method: str = None, cost: float = 0, notes: str = None):
        clothing = db.query(Clothing).filter(Clothing.id == clothing_id).first()
        if not clothing:
            return None, "服装不存在"
        
        if not validate_positive_number(cost):
            return None, "清洗费用必须为非负数"
        
        try:
            record = CleaningRecord(
                clothing_id=clothing_id,
                cleaned_date=date.today(),
                cleaned_by=sanitize_string(cleaned_by, 100),
                cleaning_method=sanitize_string(cleaning_method, 100),
                cost=cost,
                notes=sanitize_string(notes)
            )
            db.add(record)
            
            if clothing.status == "cleaning":
                clothing.status = "available"
            
            db.commit()
            db.refresh(record)
            return record, "清洗记录添加成功"
        except SQLAlchemyError as e:
            db.rollback()
            return None, f"添加清洗记录失败: {str(e)}"
    
    @staticmethod
    def get_cleaning_records(db: Session, clothing_id: int = None, 
                            start_date: date = None, end_date: date = None):
        query = db.query(CleaningRecord)
        
        if clothing_id:
            query = query.filter(CleaningRecord.clothing_id == clothing_id)
        if start_date:
            query = query.filter(CleaningRecord.cleaned_date >= start_date)
        if end_date:
            query = query.filter(CleaningRecord.cleaned_date <= end_date)
        
        return query.order_by(CleaningRecord.cleaned_date.desc()).all()
    
    @staticmethod
    def get_cleaning_statistics(db: Session, start_date: date = None, end_date: date = None):
        query = db.query(CleaningRecord)
        
        if start_date:
            query = query.filter(CleaningRecord.cleaned_date >= start_date)
        if end_date:
            query = query.filter(CleaningRecord.cleaned_date <= end_date)
        
        records = query.all()
        total_cost = sum(r.cost for r in records)
        
        return {
            "total_cleanings": len(records),
            "total_cost": total_cost,
            "average_cost": total_cost / len(records) if records else 0
        }

class DamageService:
    @staticmethod
    def report_damage(db: Session, order_id: int, clothing_id: int, 
                      damage_description: str, repair_cost: float = 0,
                      compensation_amount: float = 0, notes: str = None):
        if not damage_description or not damage_description.strip():
            return None, "损坏描述不能为空"
        
        if not validate_positive_number(repair_cost):
            return None, "维修费用必须为非负数"
        
        if not validate_positive_number(compensation_amount):
            return None, "赔偿金额必须为非负数"
        
        try:
            clothing = db.query(Clothing).filter(Clothing.id == clothing_id).first()
            if not clothing:
                return None, "服装不存在"
            
            damage_record = DamageRecord(
                order_id=order_id,
                clothing_id=clothing_id,
                damage_date=date.today(),
                damage_description=sanitize_string(damage_description),
                repair_cost=repair_cost,
                compensation_amount=compensation_amount,
                status="reported",
                notes=sanitize_string(notes)
            )
            db.add(damage_record)
            
            clothing.status = "damaged"
            
            db.commit()
            db.refresh(damage_record)
            return damage_record, "损坏记录添加成功"
        except SQLAlchemyError as e:
            db.rollback()
            return None, f"报告损坏失败: {str(e)}"
    
    @staticmethod
    def get_damage_by_id(db: Session, damage_id: int):
        return db.query(DamageRecord).filter(DamageRecord.id == damage_id).first()
    
    @staticmethod
    def resolve_damage(db: Session, damage_id: int, status: str, 
                      actual_compensation: float = None, notes: str = None):
        valid_statuses = ["repaired", "compensated", "written_off"]
        if status not in valid_statuses:
            return None, f"无效的处理状态，有效状态: {valid_statuses}"
        
        try:
            damage = db.query(DamageRecord).filter(DamageRecord.id == damage_id).with_for_update().first()
            if not damage:
                return None, "损坏记录不存在"
            
            damage.status = status
            if actual_compensation is not None and validate_positive_number(actual_compensation):
                damage.compensation_amount = actual_compensation
            if notes:
                damage.notes = (damage.notes or "") + f"\n处理备注: {notes}"
            
            if status in ["repaired", "compensated"]:
                clothing = db.query(Clothing).filter(Clothing.id == damage.clothing_id).first()
                if clothing:
                    clothing.status = "cleaning"
            
            db.commit()
            return damage, "损坏记录已更新"
        except SQLAlchemyError as e:
            db.rollback()
            return None, f"处理损坏失败: {str(e)}"
    
    @staticmethod
    def get_damage_records(db: Session, status: str = None, clothing_id: int = None,
                          start_date: date = None, end_date: date = None):
        query = db.query(DamageRecord)
        
        if status:
            query = query.filter(DamageRecord.status == status)
        if clothing_id:
            query = query.filter(DamageRecord.clothing_id == clothing_id)
        if start_date:
            query = query.filter(DamageRecord.damage_date >= start_date)
        if end_date:
            query = query.filter(DamageRecord.damage_date <= end_date)
        
        return query.order_by(DamageRecord.damage_date.desc()).all()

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
        
        daily_payments = db.query(Payment).filter(
            Payment.payment_date >= start_of_day,
            Payment.payment_date <= end_of_day
        ).all()
        
        total_payments = sum(p.amount for p in daily_payments if p.payment_type != "deposit_refund")
        total_refunds = sum(p.amount for p in daily_payments if p.payment_type == "deposit_refund")
        
        return {
            "date": target_date,
            "total_orders": len(daily_orders),
            "total_revenue": daily_revenue,
            "total_deposits": daily_deposits,
            "total_payments": total_payments,
            "total_refunds": total_refunds,
            "net_income": total_payments - total_refunds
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
        
        monthly_payments = db.query(Payment).filter(
            func.strftime('%Y-%m', Payment.payment_date) == f"{year:04d}-{month:02d}"
        ).all()
        
        total_payments = sum(p.amount for p in monthly_payments if p.payment_type != "deposit_refund")
        total_refunds = sum(p.amount for p in monthly_payments if p.payment_type == "deposit_refund")
        
        late_fees = db.query(LateFee).filter(
            func.strftime('%Y-%m', LateFee.created_at) == f"{year:04d}-{month:02d}"
        ).all()
        total_late_fees = sum(lf.total_late_fee for lf in late_fees)
        
        return {
            "year": year,
            "month": month,
            "total_orders": len(monthly_orders),
            "completed_orders": completed_orders,
            "cancelled_orders": cancelled_orders,
            "total_revenue": total_revenue,
            "total_deposits": total_deposits,
            "total_payments": total_payments,
            "total_refunds": total_refunds,
            "total_late_fees": total_late_fees,
            "net_income": total_payments - total_refunds
        }
    
    @staticmethod
    def get_clothing_utilization(db: Session, days: int = 30):
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        
        clothing_list = db.query(Clothing).all()
        utilization_report = []
        
        for clothing in clothing_list:
            rentals = db.query(RentalOrder).filter(
                RentalOrder.clothing_id == clothing.id,
                RentalOrder.rental_date >= start_date,
                RentalOrder.rental_date <= end_date,
                RentalOrder.status != "cancelled"
            ).all()
            
            rental_count = len(rentals)
            total_rental_days = sum(
                (r.actual_return_date - r.rental_date).days if r.actual_return_date 
                else (r.expected_return_date - r.rental_date).days
                for r in rentals
            )
            total_revenue = sum(r.total_amount for r in rentals)
            
            utilization_report.append({
                "clothing_id": clothing.id,
                "name": clothing.name,
                "category": clothing.category,
                "status": clothing.status,
                "price_per_day": clothing.price_per_day,
                "rental_count": rental_count,
                "total_rental_days": total_rental_days,
                "total_revenue": total_revenue,
                "utilization_rate": (total_rental_days / days) * 100 if days > 0 else 0
            })
        
        return sorted(utilization_report, key=lambda x: x['rental_count'], reverse=True)
    
    @staticmethod
    def get_overdue_statistics(db: Session):
        RentalService.check_and_update_overdue_orders(db)
        
        overdue_orders = db.query(RentalOrder).filter(
            RentalOrder.status == "overdue"
        ).all()
        
        total_overdue = len(overdue_orders)
        total_late_days = 0
        estimated_late_fees = 0
        
        for order in overdue_orders:
            late_days = (date.today() - order.expected_return_date).days
            total_late_days += late_days
            estimated_late_fees += late_days * order.daily_price
        
        paid_late_fees = db.query(LateFee).filter(LateFee.is_paid == True).all()
        total_paid_late_fees = sum(lf.total_late_fee for lf in paid_late_fees)
        
        return {
            "total_overdue_orders": total_overdue,
            "total_late_days": total_late_days,
            "estimated_late_fees": estimated_late_fees,
            "total_paid_late_fees": total_paid_late_fees
        }
    
    @staticmethod
    def get_damage_statistics(db: Session):
        pending_damages = db.query(DamageRecord).filter(DamageRecord.status == "reported").count()
        total_compensation = db.query(func.sum(DamageRecord.compensation_amount)).filter(
            DamageRecord.status.in_(["compensated", "repaired"])
        ).scalar() or 0
        
        all_damages = db.query(DamageRecord).all()
        total_repair_cost = sum(d.repair_cost for d in all_damages)
        
        return {
            "pending_damages": pending_damages,
            "total_compensation": total_compensation,
            "total_repair_cost": total_repair_cost
        }
    
    @staticmethod
    def get_customer_statistics(db: Session, days: int = 30):
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        
        total_customers = db.query(Customer).count()
        
        active_customers = db.query(Customer).join(RentalOrder).filter(
            RentalOrder.rental_date >= start_date,
            RentalOrder.status != "cancelled"
        ).distinct().count()
        
        top_customers = db.query(
            Customer.id,
            Customer.name,
            Customer.phone,
            func.count(RentalOrder.id).label('rental_count')
        ).join(RentalOrder).filter(
            RentalOrder.rental_date >= start_date,
            RentalOrder.status != "cancelled"
        ).group_by(Customer.id).order_by(
            func.count(RentalOrder.id).desc()
        ).limit(10).all()
        
        return {
            "total_customers": total_customers,
            "active_customers": active_customers,
            "top_customers": [
                {
                    "id": c.id,
                    "name": c.name,
                    "phone": c.phone,
                    "rental_count": c.rental_count
                }
                for c in top_customers
            ]
        }
    
    @staticmethod
    def get_revenue_summary(db: Session, start_date: date, end_date: date):
        orders = db.query(RentalOrder).filter(
            RentalOrder.rental_date >= start_date,
            RentalOrder.rental_date <= end_date,
            RentalOrder.status != "cancelled"
        ).all()
        
        total_rental_revenue = sum(o.total_amount for o in orders)
        
        payments = db.query(Payment).filter(
            Payment.payment_date >= datetime.combine(start_date, datetime.min.time()),
            Payment.payment_date <= datetime.combine(end_date, datetime.max.time())
        ).all()
        
        total_payments = sum(p.amount for p in payments if p.payment_type != "deposit_refund")
        total_refunds = sum(p.amount for p in payments if p.payment_type == "deposit_refund")
        
        late_fees = db.query(LateFee).filter(
            LateFee.created_at >= datetime.combine(start_date, datetime.min.time()),
            LateFee.created_at <= datetime.combine(end_date, datetime.max.time())
        ).all()
        total_late_fees = sum(lf.total_late_fee for lf in late_fees)
        
        compensations = db.query(DamageRecord).filter(
            DamageRecord.damage_date >= start_date,
            DamageRecord.damage_date <= end_date,
            DamageRecord.status == "compensated"
        ).all()
        total_compensations = sum(d.compensation_amount for d in compensations)
        
        return {
            "period_start": start_date,
            "period_end": end_date,
            "total_rental_revenue": total_rental_revenue,
            "total_payments": total_payments,
            "total_refunds": total_refunds,
            "total_late_fees": total_late_fees,
            "total_compensations": total_compensations,
            "net_income": total_payments - total_refunds + total_late_fees + total_compensations
        }
