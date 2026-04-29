from datetime import datetime, date
import re

def validate_phone(phone: str) -> bool:
    if not phone:
        return False
    pattern = r'^1[3-9]\d{9}$'
    return bool(re.match(pattern, phone))

def validate_id_card(id_card: str) -> bool:
    if not id_card:
        return True
    pattern = r'^[1-9]\d{5}(19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dXx]$'
    return bool(re.match(pattern, id_card))

def validate_positive_number(value: float) -> bool:
    return value is not None and value >= 0

def validate_date_range(start_date: date, end_date: date) -> bool:
    if not start_date or not end_date:
        return False
    return end_date >= start_date

def validate_future_date(target_date: date, reference_date: date = None) -> bool:
    if reference_date is None:
        reference_date = date.today()
    return target_date >= reference_date

def validate_clothing_status(status: str) -> bool:
    valid_statuses = ["available", "rented", "cleaning", "damaged", "reserved"]
    return status in valid_statuses

def validate_order_status(status: str) -> bool:
    valid_statuses = ["pending", "confirmed", "picked_up", "returned", "cancelled", "overdue"]
    return status in valid_statuses

def format_currency(amount: float) -> str:
    return f"¥{amount:.2f}"

def format_date(date_obj: date) -> str:
    if date_obj is None:
        return "-"
    return date_obj.strftime("%Y-%m-%d")

def format_datetime(datetime_obj: datetime) -> str:
    if datetime_obj is None:
        return "-"
    return datetime_obj.strftime("%Y-%m-%d %H:%M:%S")

def calculate_days(start_date: date, end_date: date) -> int:
    if start_date is None or end_date is None:
        return 0
    return (end_date - start_date).days

def generate_unique_id(prefix: str = "", length: int = 8) -> str:
    import random
    import string
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))
    if prefix:
        return f"{prefix}{timestamp}{random_suffix}"
    return f"{timestamp}{random_suffix}"

def sanitize_string(input_str: str, max_length: int = None) -> str:
    if input_str is None:
        return ""
    sanitized = str(input_str).strip()
    if max_length and len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
    return sanitized

class ValidationError(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)

def validate_and_sanitize_clothing_data(data: dict) -> dict:
    errors = []
    
    if not data.get('name') or not data['name'].strip():
        errors.append("服装名称不能为空")
    
    if not data.get('category') or not data['category'].strip():
        errors.append("服装类别不能为空")
    
    if not data.get('size') or not data['size'].strip():
        errors.append("服装尺码不能为空")
    
    if not validate_positive_number(data.get('price_per_day', 0)):
        errors.append("日租金必须为非负数")
    elif data.get('price_per_day', 0) <= 0:
        errors.append("日租金必须大于0")
    
    if not validate_positive_number(data.get('deposit', 0)):
        errors.append("押金必须为非负数")
    
    if errors:
        raise ValidationError("; ".join(errors))
    
    return {
        'name': sanitize_string(data.get('name'), 100),
        'category': sanitize_string(data.get('category'), 50),
        'size': sanitize_string(data.get('size'), 20),
        'color': sanitize_string(data.get('color'), 50),
        'price_per_day': float(data.get('price_per_day', 0)),
        'deposit': float(data.get('deposit', 0)),
        'description': sanitize_string(data.get('description', ''))
    }

def validate_and_sanitize_customer_data(data: dict) -> dict:
    errors = []
    
    if not data.get('name') or not data['name'].strip():
        errors.append("客户姓名不能为空")
    
    if not validate_phone(data.get('phone')):
        errors.append("手机号码格式不正确（应为11位数字，以1开头）")
    
    if data.get('id_card') and not validate_id_card(data.get('id_card')):
        errors.append("身份证号码格式不正确")
    
    if errors:
        raise ValidationError("; ".join(errors))
    
    return {
        'name': sanitize_string(data.get('name'), 100),
        'phone': sanitize_string(data.get('phone'), 20),
        'id_card': sanitize_string(data.get('id_card'), 50) if data.get('id_card') else None,
        'address': sanitize_string(data.get('address', ''))
    }

def validate_and_sanitize_rental_data(data: dict) -> dict:
    errors = []
    
    if not data.get('customer_id') or data['customer_id'] <= 0:
        errors.append("客户ID不能为空且必须为正整数")
    
    if not data.get('clothing_id') or data['clothing_id'] <= 0:
        errors.append("服装ID不能为空且必须为正整数")
    
    rental_date = data.get('rental_date')
    expected_return_date = data.get('expected_return_date')
    
    if rental_date and expected_return_date:
        if not validate_date_range(rental_date, expected_return_date):
            errors.append("预计归还日期必须晚于或等于租赁日期")
        
        if (expected_return_date - rental_date).days <= 0:
            errors.append("租赁天数必须大于0")
    
    if not validate_positive_number(data.get('paid_amount', 0)):
        errors.append("支付金额必须为非负数")
    
    if errors:
        raise ValidationError("; ".join(errors))
    
    return {
        'customer_id': int(data.get('customer_id', 0)),
        'clothing_id': int(data.get('clothing_id', 0)),
        'rental_date': rental_date,
        'expected_return_date': expected_return_date,
        'paid_amount': float(data.get('paid_amount', 0)),
        'payment_method': sanitize_string(data.get('payment_method', ''), 50)
    }
