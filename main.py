from datetime import datetime, date
from config import SessionLocal, init_db
from models import Clothing, RentalOrder
from services import (
    ClothingService, CustomerService, AppointmentService, 
    RentalService, CleaningService, DamageService, StatisticsService
)

def print_header(title):
    print("\n" + "="*50)
    print(f"  {title}")
    print("="*50)

def print_menu(options):
    for i, option in enumerate(options, 1):
        print(f"  {i}. {option}")
    print(f"  0. 返回上一级菜单")
    print("="*50)

def get_user_input(prompt, input_type=str, allow_empty=False):
    while True:
        try:
            user_input = input(prompt).strip()
            if not user_input:
                if allow_empty:
                    return None
                print("输入不能为空，请重新输入！")
                continue
            if input_type == int:
                return int(user_input)
            elif input_type == float:
                return float(user_input)
            elif input_type == date:
                return datetime.strptime(user_input, "%Y-%m-%d").date()
            elif input_type == datetime:
                return datetime.strptime(user_input, "%Y-%m-%d %H:%M")
            else:
                return user_input
        except ValueError as e:
            print(f"输入格式错误：{e}，请重新输入！")

def clothing_management():
    db = SessionLocal()
    while True:
        print_header("服装管理")
        print_menu([
            "添加新服装",
            "查看所有服装",
            "搜索服装",
            "更新服装信息",
            "更新服装状态"
        ])
        
        choice = get_user_input("请选择操作：", int)
        
        if choice == 0:
            break
            
        elif choice == 1:
            print_header("添加新服装")
            name = get_user_input("服装名称：")
            category = get_user_input("服装类别（如：礼服、戏服、舞蹈服等）：")
            size = get_user_input("尺码：")
            color = get_user_input("颜色：")
            price_per_day = get_user_input("每日租金：", float)
            deposit = get_user_input("押金：", float)
            description = get_user_input("描述（可选）：", allow_empty=True)
            
            clothing = ClothingService.add_clothing(
                db, name, category, size, color, price_per_day, deposit, description
            )
            print(f"\n服装添加成功！ID: {clothing.id}, 名称: {clothing.name}")
            
        elif choice == 2:
            print_header("所有服装列表")
            clothing_list = ClothingService.get_all_clothing(db)
            if not clothing_list:
                print("暂无服装数据")
            else:
                print(f"{'ID':<5} {'名称':<20} {'类别':<10} {'尺码':<8} {'颜色':<8} {'日租金':<10} {'押金':<10} {'状态':<10}")
                print("-"*90)
                for c in clothing_list:
                    print(f"{c.id:<5} {c.name:<20} {c.category:<10} {c.size:<8} {c.color:<8} {c.price_per_day:<10} {c.deposit:<10} {c.status:<10}")
                    
        elif choice == 3:
            print_header("搜索服装")
            keyword = get_user_input("关键词（可选，直接回车跳过）：", allow_empty=True)
            category = get_user_input("类别（可选，直接回车跳过）：", allow_empty=True)
            size = get_user_input("尺码（可选，直接回车跳过）：", allow_empty=True)
            status = get_user_input("状态（可选，直接回车跳过）：", allow_empty=True)
            
            results = ClothingService.search_clothing(db, keyword, category, size, status)
            if not results:
                print("未找到匹配的服装")
            else:
                print(f"\n找到 {len(results)} 条记录：")
                print(f"{'ID':<5} {'名称':<20} {'类别':<10} {'尺码':<8} {'颜色':<8} {'日租金':<10} {'状态':<10}")
                print("-"*80)
                for c in results:
                    print(f"{c.id:<5} {c.name:<20} {c.category:<10} {c.size:<8} {c.color:<8} {c.price_per_day:<10} {c.status:<10}")
                    
        elif choice == 4:
            print_header("更新服装信息")
            clothing_id = get_user_input("请输入服装ID：", int)
            clothing = db.query(Clothing).filter_by(id=clothing_id).first()
            if not clothing:
                print("服装不存在")
            else:
                print(f"当前信息：名称={clothing.name}, 类别={clothing.category}, 日租金={clothing.price_per_day}")
                print("直接回车保持原值，输入新值修改")
                
                new_name = get_user_input(f"新名称 [{clothing.name}]：", allow_empty=True) or clothing.name
                new_category = get_user_input(f"新类别 [{clothing.category}]：", allow_empty=True) or clothing.category
                new_price = get_user_input(f"新日租金 [{clothing.price_per_day}]：", float, allow_empty=True) or clothing.price_per_day
                
                ClothingService.update_clothing(db, clothing_id, name=new_name, category=new_category, price_per_day=new_price)
                print("服装信息更新成功")
                
        elif choice == 5:
            print_header("更新服装状态")
            clothing_id = get_user_input("请输入服装ID：", int)
            status_options = ["available", "rented", "cleaning", "damaged", "reserved"]
            print("可选状态：")
            for i, s in enumerate(status_options, 1):
                print(f"  {i}. {s}")
                
            status_choice = get_user_input("请选择状态：", int)
            if 1 <= status_choice <= len(status_options):
                new_status = status_options[status_choice - 1]
                if ClothingService.update_clothing_status(db, clothing_id, new_status):
                    print(f"服装状态已更新为：{new_status}")
                else:
                    print("服装不存在")
                    
    db.close()

def customer_management():
    db = SessionLocal()
    while True:
        print_header("客户管理")
        print_menu([
            "添加新客户",
            "查看所有客户",
            "搜索客户",
            "查看客户租赁记录"
        ])
        
        choice = get_user_input("请选择操作：", int)
        
        if choice == 0:
            break
            
        elif choice == 1:
            print_header("添加新客户")
            name = get_user_input("客户姓名：")
            phone = get_user_input("联系电话：")
            id_card = get_user_input("身份证号（可选）：", allow_empty=True)
            address = get_user_input("地址（可选）：", allow_empty=True)
            
            customer = CustomerService.add_customer(db, name, phone, id_card, address)
            print(f"\n客户添加成功！ID: {customer.id}, 姓名: {customer.name}")
            
        elif choice == 2:
            print_header("客户列表")
            customers = CustomerService.search_customers(db)
            if not customers:
                print("暂无客户数据")
            else:
                print(f"{'ID':<5} {'姓名':<15} {'电话':<15} {'身份证号':<20} {'注册日期':<12}")
                print("-"*70)
                for c in customers:
                    print(f"{c.id:<5} {c.name:<15} {c.phone:<15} {c.id_card or '-':<20} {c.registration_date.strftime('%Y-%m-%d'):<12}")
                    
        elif choice == 3:
            print_header("搜索客户")
            keyword = get_user_input("请输入姓名或电话关键词：")
            customers = CustomerService.search_customers(db, keyword)
            if not customers:
                print("未找到匹配的客户")
            else:
                print(f"\n找到 {len(customers)} 条记录：")
                for c in customers:
                    print(f"ID: {c.id}, 姓名: {c.name}, 电话: {c.phone}")
                    
        elif choice == 4:
            print_header("客户租赁记录")
            phone = get_user_input("请输入客户电话：")
            customer = CustomerService.get_customer_by_phone(db, phone)
            if not customer:
                print("客户不存在")
            else:
                print(f"\n客户：{customer.name} (ID: {customer.id})")
                if not customer.rentals:
                    print("暂无租赁记录")
                else:
                    print(f"\n{'订单号':<20} {'服装':<15} {'租赁日期':<12} {'归还日期':<12} {'状态':<10} {'金额':<10}")
                    print("-"*95)
                    for r in customer.rentals:
                        actual_return = r.actual_return_date.strftime('%Y-%m-%d') if r.actual_return_date else '-'
                        print(f"{r.order_number:<20} {r.clothing.name:<15} {r.rental_date.strftime('%Y-%m-%d'):<12} {actual_return:<12} {r.status:<10} {r.total_amount:<10}")
                        
    db.close()

def appointment_management():
    db = SessionLocal()
    while True:
        print_header("试穿预约管理")
        print_menu([
            "创建新预约",
            "查看今日预约",
            "查看指定日期预约",
            "取消预约",
            "完成预约"
        ])
        
        choice = get_user_input("请选择操作：", int)
        
        if choice == 0:
            break
            
        elif choice == 1:
            print_header("创建新预约")
            phone = get_user_input("客户电话：")
            customer = CustomerService.get_customer_by_phone(db, phone)
            if not customer:
                name = get_user_input("新客户，请输入姓名：")
                customer = CustomerService.add_customer(db, name, phone)
                print(f"新客户创建成功：ID={customer.id}")
            
            clothing_id = get_user_input("服装ID：", int)
            appointment_date = get_user_input("预约时间（格式：YYYY-MM-DD HH:MM）：", datetime)
            notes = get_user_input("备注（可选）：", allow_empty=True)
            
            appointment, message = AppointmentService.create_appointment(
                db, customer.id, clothing_id, appointment_date, notes
            )
            print(f"\n{message}")
            if appointment:
                print(f"预约ID: {appointment.id}, 时间: {appointment.appointment_date}")
                
        elif choice == 2:
            print_header("今日预约")
            appointments = AppointmentService.get_appointments_by_date(db, date.today())
            if not appointments:
                print("今日暂无预约")
            else:
                print(f"{'ID':<5} {'客户':<10} {'服装':<15} {'预约时间':<20} {'状态':<10}")
                print("-"*70)
                for a in appointments:
                    print(f"{a.id:<5} {a.customer.name:<10} {a.clothing.name:<15} {a.appointment_date.strftime('%Y-%m-%d %H:%M'):<20} {a.status:<10}")
                    
        elif choice == 3:
            print_header("查看指定日期预约")
            target_date = get_user_input("请输入日期（格式：YYYY-MM-DD）：", date)
            appointments = AppointmentService.get_appointments_by_date(db, target_date)
            if not appointments:
                print(f"{target_date} 暂无预约")
            else:
                print(f"\n{target_date} 预约列表：")
                for a in appointments:
                    print(f"ID: {a.id}, 客户: {a.customer.name}, 服装: {a.clothing.name}, 时间: {a.appointment_date.strftime('%H:%M')}, 状态: {a.status}")
                    
        elif choice == 4:
            print_header("取消预约")
            appointment_id = get_user_input("请输入预约ID：", int)
            if AppointmentService.cancel_appointment(db, appointment_id):
                print("预约已取消")
            else:
                print("预约不存在")
                
        elif choice == 5:
            print_header("完成预约")
            appointment_id = get_user_input("请输入预约ID：", int)
            if AppointmentService.complete_appointment(db, appointment_id):
                print("预约已完成")
            else:
                print("预约不存在")
                
    db.close()

def rental_management():
    db = SessionLocal()
    while True:
        print_header("租赁订单管理")
        print_menu([
            "创建租赁订单",
            "归还服装",
            "取消订单",
            "查看订单列表",
            "查看逾期订单",
            "查看订单详情"
        ])
        
        choice = get_user_input("请选择操作：", int)
        
        if choice == 0:
            break
            
        elif choice == 1:
            print_header("创建租赁订单")
            phone = get_user_input("客户电话：")
            customer = CustomerService.get_customer_by_phone(db, phone)
            if not customer:
                name = get_user_input("新客户，请输入姓名：")
                customer = CustomerService.add_customer(db, name, phone)
                print(f"新客户创建成功：ID={customer.id}")
            
            clothing_id = get_user_input("服装ID：", int)
            rental_date = get_user_input("租赁日期（格式：YYYY-MM-DD，今天直接回车）：", date, allow_empty=True) or date.today()
            expected_return_date = get_user_input("预计归还日期（格式：YYYY-MM-DD）：", date)
            paid_amount = get_user_input("已支付金额（可选，默认0）：", float, allow_empty=True) or 0
            payment_method = get_user_input("支付方式（可选）：", allow_empty=True)
            
            order, message = RentalService.create_rental(
                db, customer.id, clothing_id, rental_date, expected_return_date,
                paid_amount, payment_method
            )
            print(f"\n{message}")
            if order:
                print(f"订单号：{order.order_number}")
                print(f"租金：{order.total_amount}元，押金：{order.deposit}元")
                
        elif choice == 2:
            print_header("归还服装")
            order_id = get_user_input("订单ID：", int)
            actual_return_date = get_user_input("实际归还日期（格式：YYYY-MM-DD，今天直接回车）：", date, allow_empty=True)
            check_damage = get_user_input("是否已检查无损坏？(y/n)：").lower() == 'y'
            
            order, message = RentalService.return_clothing(db, order_id, actual_return_date, check_damage)
            print(f"\n{message}")
            
        elif choice == 3:
            print_header("取消订单")
            order_id = get_user_input("订单ID：", int)
            success, message = RentalService.cancel_order(db, order_id)
            print(f"\n{message}")
            
        elif choice == 4:
            print_header("订单列表")
            status_options = [None, "pending", "confirmed", "picked_up", "returned", "cancelled", "overdue"]
            print("状态选项：")
            print("  1. 全部")
            for i, s in enumerate(status_options[1:], 2):
                print(f"  {i}. {s}")
            
            status_choice = get_user_input("请选择状态：", int)
            if 1 <= status_choice <= len(status_options):
                status = status_options[status_choice - 1]
                if status:
                    orders = RentalService.get_orders_by_status(db, status)
                else:
                    orders = db.query(RentalOrder).all()
                
                if not orders:
                    print("暂无订单数据")
                else:
                    print(f"\n{'订单号':<20} {'客户':<10} {'服装':<15} {'租赁日期':<12} {'状态':<10} {'金额':<10}")
                    print("-"*95)
                    for o in orders:
                        print(f"{o.order_number:<20} {o.customer.name:<10} {o.clothing.name:<15} {o.rental_date.strftime('%Y-%m-%d'):<12} {o.status:<10} {o.total_amount:<10}")
                        
        elif choice == 5:
            print_header("逾期订单")
            overdue_orders = RentalService.get_overdue_orders(db)
            if not overdue_orders:
                print("暂无逾期订单")
            else:
                print(f"\n{'订单号':<20} {'客户':<10} {'服装':<15} {'预计归还':<12} {'逾期天数':<10}")
                print("-"*80)
                for o in overdue_orders:
                    late_days = (date.today() - o.expected_return_date).days
                    print(f"{o.order_number:<20} {o.customer.name:<10} {o.clothing.name:<15} {o.expected_return_date.strftime('%Y-%m-%d'):<12} {late_days:<10}天")
                    
        elif choice == 6:
            print_header("订单详情")
            order_id = get_user_input("订单ID：", int)
            order = db.query(RentalOrder).filter_by(id=order_id).first()
            if not order:
                print("订单不存在")
            else:
                print(f"\n订单号：{order.order_number}")
                print(f"客户：{order.customer.name} (电话：{order.customer.phone})")
                print(f"服装：{order.clothing.name} (类别：{order.clothing.category})")
                print(f"租赁日期：{order.rental_date}")
                print(f"预计归还：{order.expected_return_date}")
                print(f"实际归还：{order.actual_return_date or '未归还'}")
                print(f"日租金：{order.daily_price}元")
                print(f"押金：{order.deposit}元")
                print(f"总金额：{order.total_amount}元")
                print(f"已支付：{order.paid_amount}元")
                print(f"状态：{order.status}")
                
                if order.late_fees:
                    print(f"\n逾期费用：")
                    for lf in order.late_fees:
                        print(f"  逾期{lf.late_days}天，费用{lf.total_late_fee}元，{'已支付' if lf.is_paid else '未支付'}")
                        
    db.close()

def cleaning_management():
    db = SessionLocal()
    while True:
        print_header("清洗记录管理")
        print_menu([
            "添加清洗记录",
            "查看所有清洗记录",
            "查看指定服装的清洗记录"
        ])
        
        choice = get_user_input("请选择操作：", int)
        
        if choice == 0:
            break
            
        elif choice == 1:
            print_header("添加清洗记录")
            clothing_id = get_user_input("服装ID：", int)
            cleaned_by = get_user_input("清洗人（可选）：", allow_empty=True)
            cleaning_method = get_user_input("清洗方式（可选）：", allow_empty=True)
            cost = get_user_input("清洗费用（可选，默认0）：", float, allow_empty=True) or 0
            notes = get_user_input("备注（可选）：", allow_empty=True)
            
            record, message = CleaningService.add_cleaning_record(
                db, clothing_id, cleaned_by, cleaning_method, cost, notes
            )
            print(f"\n{message}")
            
        elif choice == 2:
            print_header("所有清洗记录")
            records = CleaningService.get_cleaning_records(db)
            if not records:
                print("暂无清洗记录")
            else:
                print(f"{'ID':<5} {'服装':<15} {'清洗日期':<12} {'清洗人':<10} {'费用':<10}")
                print("-"*60)
                for r in records:
                    print(f"{r.id:<5} {r.clothing.name:<15} {r.cleaned_date.strftime('%Y-%m-%d'):<12} {r.cleaned_by or '-':<10} {r.cost:<10}")
                    
        elif choice == 3:
            print_header("指定服装的清洗记录")
            clothing_id = get_user_input("服装ID：", int)
            records = CleaningService.get_cleaning_records(db, clothing_id)
            if not records:
                print("该服装暂无清洗记录")
            else:
                print(f"\n服装 {clothing_id} 的清洗记录：")
                for r in records:
                    print(f"日期: {r.cleaned_date}, 方式: {r.cleaning_method or '-'}, 费用: {r.cost}元")
                    
    db.close()

def damage_management():
    db = SessionLocal()
    while True:
        print_header("损坏赔偿管理")
        print_menu([
            "报告服装损坏",
            "查看损坏记录",
            "处理损坏记录"
        ])
        
        choice = get_user_input("请选择操作：", int)
        
        if choice == 0:
            break
            
        elif choice == 1:
            print_header("报告服装损坏")
            order_id = get_user_input("订单ID（可选，无订单输入0）：", int)
            order_id = None if order_id == 0 else order_id
            clothing_id = get_user_input("服装ID：", int)
            damage_description = get_user_input("损坏描述：")
            repair_cost = get_user_input("维修费用（可选，默认0）：", float, allow_empty=True) or 0
            compensation_amount = get_user_input("赔偿金额（可选，默认0）：", float, allow_empty=True) or 0
            notes = get_user_input("备注（可选）：", allow_empty=True)
            
            record, message = DamageService.report_damage(
                db, order_id, clothing_id, damage_description, repair_cost, compensation_amount, notes
            )
            print(f"\n{message}")
            
        elif choice == 2:
            print_header("损坏记录")
            status_options = [None, "reported", "repaired", "compensated", "written_off"]
            print("状态选项：")
            print("  1. 全部")
            for i, s in enumerate(status_options[1:], 2):
                print(f"  {i}. {s}")
            
            status_choice = get_user_input("请选择状态：", int)
            if 1 <= status_choice <= len(status_options):
                status = status_options[status_choice - 1]
                records = DamageService.get_damage_records(db, status)
                
                if not records:
                    print("暂无损坏记录")
                else:
                    print(f"\n{'ID':<5} {'服装':<15} {'日期':<12} {'状态':<15} {'赔偿金额':<10}")
                    print("-"*65)
                    for r in records:
                        print(f"{r.id:<5} {r.clothing.name:<15} {r.damage_date.strftime('%Y-%m-%d'):<12} {r.status:<15} {r.compensation_amount:<10}")
                        
        elif choice == 3:
            print_header("处理损坏记录")
            damage_id = get_user_input("损坏记录ID：", int)
            status_options = ["repaired", "compensated", "written_off"]
            print("处理选项：")
            for i, s in enumerate(status_options, 1):
                print(f"  {i}. {s}")
            
            status_choice = get_user_input("请选择处理方式：", int)
            if 1 <= status_choice <= len(status_options):
                new_status = status_options[status_choice - 1]
                actual_compensation = get_user_input("实际赔偿金额（可选，回车保持原值）：", float, allow_empty=True)
                
                record, message = DamageService.resolve_damage(db, damage_id, new_status, actual_compensation)
                print(f"\n{message}")
                
    db.close()

def statistics_management():
    db = SessionLocal()
    while True:
        print_header("统计报表")
        print_menu([
            "今日统计",
            "月度统计",
            "服装使用率统计",
            "逾期统计",
            "损坏赔偿统计"
        ])
        
        choice = get_user_input("请选择操作：", int)
        
        if choice == 0:
            break
            
        elif choice == 1:
            print_header("今日统计")
            stats = StatisticsService.get_daily_statistics(db, date.today())
            print(f"\n日期：{stats['date']}")
            print(f"今日订单数：{stats['total_orders']}")
            print(f"今日营收：{stats['total_revenue']}元")
            print(f"今日押金：{stats['total_deposits']}元")
            
        elif choice == 2:
            print_header("月度统计")
            year = get_user_input("年份（如：2024）：", int)
            month = get_user_input("月份（1-12）：", int)
            
            if 1 <= month <= 12:
                stats = StatisticsService.get_monthly_statistics(db, year, month)
                print(f"\n{stats['year']}年{stats['month']}月统计：")
                print(f"总订单数：{stats['total_orders']}")
                print(f"完成订单：{stats['completed_orders']}")
                print(f"取消订单：{stats['cancelled_orders']}")
                print(f"总营收：{stats['total_revenue']}元")
                print(f"总押金：{stats['total_deposits']}元")
                
        elif choice == 3:
            print_header("服装使用率统计")
            days = get_user_input("统计周期（天，默认30）：", int, allow_empty=True) or 30
            report = StatisticsService.get_clothing_utilization(db, days)
            
            if not report:
                print("暂无数据")
            else:
                print(f"\n近{days}天服装使用率统计：")
                print(f"{'ID':<5} {'名称':<20} {'类别':<10} {'状态':<10} {'租赁次数':<10} {'日租金':<10}")
                print("-"*80)
                for item in report:
                    print(f"{item['clothing_id']:<5} {item['name']:<20} {item['category']:<10} {item['status']:<10} {item['rental_count']:<10} {item['price_per_day']:<10}")
                    
        elif choice == 4:
            print_header("逾期统计")
            stats = StatisticsService.get_overdue_statistics(db)
            print(f"\n逾期订单数：{stats['total_overdue_orders']}")
            print(f"总逾期天数：{stats['total_late_days']}天")
            print(f"预计逾期费用：{stats['estimated_late_fees']}元")
            
        elif choice == 5:
            print_header("损坏赔偿统计")
            stats = StatisticsService.get_damage_statistics(db)
            print(f"\n待处理损坏记录：{stats['pending_damages']}")
            print(f"累计赔偿金额：{stats['total_compensation']}元")
            
    db.close()

def main_menu():
    while True:
        print_header("演出服租赁管理系统")
        print_menu([
            "服装管理",
            "客户管理",
            "试穿预约管理",
            "租赁订单管理",
            "清洗记录管理",
            "损坏赔偿管理",
            "统计报表",
            "系统初始化"
        ])
        
        choice = get_user_input("请选择操作：", int)
        
        if choice == 0:
            print("\n感谢使用演出服租赁管理系统，再见！")
            break
            
        elif choice == 1:
            clothing_management()
            
        elif choice == 2:
            customer_management()
            
        elif choice == 3:
            appointment_management()
            
        elif choice == 4:
            rental_management()
            
        elif choice == 5:
            cleaning_management()
            
        elif choice == 6:
            damage_management()
            
        elif choice == 7:
            statistics_management()
            
        elif choice == 8:
            print_header("系统初始化")
            confirm = get_user_input("确定要初始化数据库吗？这将创建所有表结构。(y/n)：").lower()
            if confirm == 'y':
                init_db()
                print("数据库初始化完成！")
                
def main():
    print("\n" + "="*50)
    print("  欢迎使用演出服租赁管理系统")
    print("  版本 1.0")
    print("="*50)
    print("\n系统正在启动...")
    init_db()
    print("数据库已就绪！\n")
    main_menu()

if __name__ == "__main__":
    main()
