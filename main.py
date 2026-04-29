from datetime import datetime, date, timedelta
from config import SessionLocal, init_db
from models import Clothing, RentalOrder
from services import (
    ClothingService, CustomerService, AppointmentService, 
    RentalService, CleaningService, DamageService, StatisticsService,
    PaymentService
)
from utils import validate_phone, validate_id_card, format_currency, format_date

def print_header(title):
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)

def print_menu(options):
    for i, option in enumerate(options, 1):
        print(f"  {i}. {option}")
    print(f"  0. 返回上一级菜单")
    print("="*60)

def get_user_input(prompt, input_type=str, allow_empty=False, default=None):
    while True:
        try:
            user_input = input(prompt).strip()
            if not user_input:
                if allow_empty:
                    return default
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

def pause_for_input():
    input("\n按回车键继续...")

def clothing_management():
    db = SessionLocal()
    while True:
        print_header("服装管理")
        print_menu([
            "添加新服装",
            "查看所有服装",
            "搜索服装（高级筛选）",
            "查看服装类别列表",
            "更新服装信息",
            "更新服装状态",
            "删除服装"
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
            
            clothing, message = ClothingService.add_clothing(
                db, name, category, size, color, price_per_day, deposit, description
            )
            print(f"\n{message}")
            if clothing:
                print(f"服装ID: {clothing.id}, 名称: {clothing.name}")
            pause_for_input()
            
        elif choice == 2:
            print_header("所有服装列表")
            status = get_user_input("按状态筛选（可选，直接回车显示全部）：", allow_empty=True)
            clothing_list = ClothingService.get_all_clothing(db, status)
            
            if not clothing_list:
                print("暂无服装数据")
            else:
                print(f"\n共找到 {len(clothing_list)} 件服装")
                print(f"{'ID':<5} {'名称':<20} {'类别':<10} {'尺码':<8} {'颜色':<8} {'日租金':<10} {'押金':<10} {'状态':<10}")
                print("-"*90)
                for c in clothing_list:
                    print(f"{c.id:<5} {c.name:<20} {c.category:<10} {c.size:<8} {c.color:<8} {c.price_per_day:<10} {c.deposit:<10} {c.status:<10}")
            pause_for_input()
            
        elif choice == 3:
            print_header("高级搜索服装")
            keyword = get_user_input("关键词（可选）：", allow_empty=True)
            category = get_user_input("类别（可选）：", allow_empty=True)
            size = get_user_input("尺码（可选）：", allow_empty=True)
            status = get_user_input("状态（可选）：", allow_empty=True)
            min_price = get_user_input("最低价格（可选）：", float, allow_empty=True)
            max_price = get_user_input("最高价格（可选）：", float, allow_empty=True)
            
            results = ClothingService.search_clothing(
                db, keyword, category, size, status, min_price, max_price
            )
            
            if not results:
                print("未找到匹配的服装")
            else:
                print(f"\n找到 {len(results)} 条记录：")
                print(f"{'ID':<5} {'名称':<20} {'类别':<10} {'尺码':<8} {'颜色':<8} {'日租金':<10} {'状态':<10}")
                print("-"*80)
                for c in results:
                    print(f"{c.id:<5} {c.name:<20} {c.category:<10} {c.size:<8} {c.color:<8} {c.price_per_day:<10} {c.status:<10}")
            pause_for_input()
            
        elif choice == 4:
            print_header("服装类别列表")
            categories = ClothingService.get_clothing_categories(db)
            if not categories:
                print("暂无类别数据")
            else:
                print("\n现有类别：")
                for i, cat in enumerate(categories, 1):
                    print(f"  {i}. {cat}")
            pause_for_input()
            
        elif choice == 5:
            print_header("更新服装信息")
            clothing_id = get_user_input("请输入服装ID：", int)
            clothing = ClothingService.get_clothing_by_id(db, clothing_id)
            
            if not clothing:
                print("服装不存在")
            else:
                print(f"\n当前信息：")
                print(f"  名称: {clothing.name}")
                print(f"  类别: {clothing.category}")
                print(f"  尺码: {clothing.size}")
                print(f"  颜色: {clothing.color}")
                print(f"  日租金: {clothing.price_per_day}")
                print(f"  押金: {clothing.deposit}")
                print(f"  状态: {clothing.status}")
                print("\n直接回车保持原值，输入新值修改")
                
                updates = {}
                new_name = get_user_input(f"新名称 [{clothing.name}]：", allow_empty=True)
                if new_name:
                    updates['name'] = new_name
                
                new_category = get_user_input(f"新类别 [{clothing.category}]：", allow_empty=True)
                if new_category:
                    updates['category'] = new_category
                
                new_size = get_user_input(f"新尺码 [{clothing.size}]：", allow_empty=True)
                if new_size:
                    updates['size'] = new_size
                
                new_price = get_user_input(f"新日租金 [{clothing.price_per_day}]：", float, allow_empty=True)
                if new_price is not None:
                    updates['price_per_day'] = new_price
                
                new_deposit = get_user_input(f"新押金 [{clothing.deposit}]：", float, allow_empty=True)
                if new_deposit is not None:
                    updates['deposit'] = new_deposit
                
                if updates:
                    success, message = ClothingService.update_clothing(db, clothing_id, **updates)
                    print(f"\n{message}")
                else:
                    print("\n未做任何修改")
            pause_for_input()
            
        elif choice == 6:
            print_header("更新服装状态")
            clothing_id = get_user_input("请输入服装ID：", int)
            clothing = ClothingService.get_clothing_by_id(db, clothing_id)
            
            if not clothing:
                print("服装不存在")
            else:
                print(f"当前状态: {clothing.status}")
                status_options = ["available", "reserved", "rented", "cleaning", "damaged"]
                print("\n可选状态：")
                for i, s in enumerate(status_options, 1):
                    print(f"  {i}. {s}")
                
                status_choice = get_user_input("请选择状态：", int)
                if 1 <= status_choice <= len(status_options):
                    new_status = status_options[status_choice - 1]
                    success, message = ClothingService.update_clothing_status(db, clothing_id, new_status)
                    print(f"\n{message}")
            pause_for_input()
            
        elif choice == 7:
            print_header("删除服装")
            clothing_id = get_user_input("请输入服装ID：", int)
            clothing = ClothingService.get_clothing_by_id(db, clothing_id)
            
            if not clothing:
                print("服装不存在")
            else:
                print(f"\n服装信息：")
                print(f"  名称: {clothing.name}")
                print(f"  类别: {clothing.category}")
                print(f"  状态: {clothing.status}")
                
                confirm = get_user_input("\n确定要删除此服装吗？(y/n)：")
                if confirm.lower() == 'y':
                    success, message = ClothingService.delete_clothing(db, clothing_id)
                    print(f"\n{message}")
                else:
                    print("\n已取消删除")
            pause_for_input()
            
    db.close()

def customer_management():
    db = SessionLocal()
    while True:
        print_header("客户管理")
        print_menu([
            "添加新客户",
            "查看所有客户",
            "搜索客户",
            "更新客户信息",
            "查看客户租赁历史",
            "查看客户统计"
        ])
        
        choice = get_user_input("请选择操作：", int)
        
        if choice == 0:
            break
            
        elif choice == 1:
            print_header("添加新客户")
            name = get_user_input("客户姓名：")
            
            while True:
                phone = get_user_input("联系电话：")
                if validate_phone(phone):
                    break
                print("手机号码格式不正确，请重新输入（11位数字，以1开头）")
            
            id_card = get_user_input("身份证号（可选）：", allow_empty=True)
            if id_card and not validate_id_card(id_card):
                print("身份证号码格式不正确，已跳过")
                id_card = None
            
            address = get_user_input("地址（可选）：", allow_empty=True)
            
            customer, message = CustomerService.add_customer(db, name, phone, id_card, address)
            print(f"\n{message}")
            if customer:
                print(f"客户ID: {customer.id}, 姓名: {customer.name}")
            pause_for_input()
            
        elif choice == 2:
            print_header("客户列表")
            customers = CustomerService.get_all_customers(db)
            if not customers:
                print("暂无客户数据")
            else:
                print(f"\n共 {len(customers)} 位客户")
                print(f"{'ID':<5} {'姓名':<15} {'电话':<15} {'身份证号':<20} {'租赁次数':<10}")
                print("-"*75)
                for c in customers:
                    rental_count = len(c.rentals)
                    id_display = c.id_card[-4:] if c.id_card else '-'
                    print(f"{c.id:<5} {c.name:<15} {c.phone:<15} {id_display:<20} {rental_count:<10}")
            pause_for_input()
            
        elif choice == 3:
            print_header("搜索客户")
            keyword = get_user_input("请输入姓名或电话关键词：")
            min_rentals = get_user_input("最少租赁次数（可选）：", int, allow_empty=True)
            
            customers = CustomerService.search_customers(db, keyword, min_rentals)
            if not customers:
                print("未找到匹配的客户")
            else:
                print(f"\n找到 {len(customers)} 条记录：")
                for c in customers:
                    print(f"ID: {c.id}, 姓名: {c.name}, 电话: {c.phone}, 租赁次数: {len(c.rentals)}")
            pause_for_input()
            
        elif choice == 4:
            print_header("更新客户信息")
            phone = get_user_input("请输入客户电话：")
            customer = CustomerService.get_customer_by_phone(db, phone)
            
            if not customer:
                print("客户不存在")
            else:
                print(f"\n当前信息：")
                print(f"  姓名: {customer.name}")
                print(f"  电话: {customer.phone}")
                print(f"  身份证: {customer.id_card or '-'}")
                print(f"  地址: {customer.address or '-'}")
                print("\n直接回车保持原值，输入新值修改")
                
                updates = {}
                new_name = get_user_input(f"新姓名 [{customer.name}]：", allow_empty=True)
                if new_name:
                    updates['name'] = new_name
                
                new_phone = get_user_input(f"新电话 [{customer.phone}]：", allow_empty=True)
                if new_phone:
                    if validate_phone(new_phone):
                        updates['phone'] = new_phone
                    else:
                        print("手机号码格式不正确，跳过")
                
                new_id_card = get_user_input(f"新身份证号 [{customer.id_card or '-'}]：", allow_empty=True)
                if new_id_card:
                    if validate_id_card(new_id_card):
                        updates['id_card'] = new_id_card
                    else:
                        print("身份证号码格式不正确，跳过")
                
                new_address = get_user_input(f"新地址 [{customer.address or '-'}]：", allow_empty=True)
                if new_address:
                    updates['address'] = new_address
                
                if updates:
                    success, message = CustomerService.update_customer(db, customer.id, **updates)
                    print(f"\n{message}")
                else:
                    print("\n未做任何修改")
            pause_for_input()
            
        elif choice == 5:
            print_header("客户租赁历史")
            phone = get_user_input("请输入客户电话：")
            customer = CustomerService.get_customer_by_phone(db, phone)
            
            if not customer:
                print("客户不存在")
            else:
                rentals, message = CustomerService.get_customer_rental_history(db, customer.id)
                print(f"\n客户：{customer.name} (ID: {customer.id})")
                
                if not rentals:
                    print("暂无租赁记录")
                else:
                    print(f"\n{'订单号':<22} {'服装':<15} {'租赁日期':<12} {'归还日期':<12} {'状态':<10} {'金额':<10}")
                    print("-"*95)
                    for r in rentals:
                        actual_return = format_date(r.actual_return_date)
                        print(f"{r.order_number:<22} {r.clothing.name:<15} {format_date(r.rental_date):<12} {actual_return:<12} {r.status:<10} {format_currency(r.total_amount):<10}")
            pause_for_input()
            
        elif choice == 6:
            print_header("客户统计")
            days = get_user_input("统计周期（天，默认30）：", int, allow_empty=True, default=30)
            stats = StatisticsService.get_customer_statistics(db, days)
            
            print(f"\n近{days}天客户统计：")
            print(f"  总客户数: {stats['total_customers']}")
            print(f"  活跃客户数: {stats['active_customers']}")
            
            if stats['top_customers']:
                print(f"\nTop 10 租赁客户：")
                print(f"{'排名':<5} {'客户名':<15} {'电话':<15} {'租赁次数':<10}")
                print("-"*55)
                for i, c in enumerate(stats['top_customers'], 1):
                    print(f"{i:<5} {c['name']:<15} {c['phone']:<15} {c['rental_count']:<10}")
            pause_for_input()
            
    db.close()

def appointment_management():
    db = SessionLocal()
    while True:
        print_header("试穿预约管理")
        print_menu([
            "创建新预约",
            "查看今日预约",
            "查看即将到来的预约",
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
                customer, message = CustomerService.add_customer(db, name, phone)
                print(f"\n{message}")
            
            clothing_id = get_user_input("服装ID：", int)
            appointment_date = get_user_input("预约时间（格式：YYYY-MM-DD HH:MM）：", datetime)
            notes = get_user_input("备注（可选）：", allow_empty=True)
            
            appointment, message = AppointmentService.create_appointment(
                db, customer.id, clothing_id, appointment_date, notes
            )
            print(f"\n{message}")
            if appointment:
                print(f"预约ID: {appointment.id}, 时间: {appointment.appointment_date}")
            pause_for_input()
            
        elif choice == 2:
            print_header("今日预约")
            appointments = AppointmentService.get_appointments_by_date(db, date.today())
            if not appointments:
                print("今日暂无预约")
            else:
                print(f"\n今日共 {len(appointments)} 个预约")
                print(f"{'ID':<5} {'客户':<10} {'服装':<15} {'预约时间':<20} {'状态':<10}")
                print("-"*70)
                for a in appointments:
                    print(f"{a.id:<5} {a.customer.name:<10} {a.clothing.name:<15} {a.appointment_date.strftime('%H:%M'):<20} {a.status:<10}")
            pause_for_input()
            
        elif choice == 3:
            print_header("即将到来的预约")
            days = get_user_input("查看未来几天的预约（默认7天）：", int, allow_empty=True, default=7)
            appointments = AppointmentService.get_upcoming_appointments(db, days)
            
            if not appointments:
                print(f"未来{days}天暂无预约")
            else:
                print(f"\n未来{days}天共 {len(appointments)} 个预约")
                print(f"{'ID':<5} {'客户':<10} {'服装':<15} {'预约时间':<20}")
                print("-"*60)
                for a in appointments:
                    print(f"{a.id:<5} {a.customer.name:<10} {a.clothing.name:<15} {a.appointment_date.strftime('%m-%d %H:%M'):<20}")
            pause_for_input()
            
        elif choice == 4:
            print_header("查看指定日期预约")
            target_date = get_user_input("请输入日期（格式：YYYY-MM-DD）：", date)
            appointments = AppointmentService.get_appointments_by_date(db, target_date)
            
            if not appointments:
                print(f"{target_date} 暂无预约")
            else:
                print(f"\n{target_date} 共 {len(appointments)} 个预约：")
                for a in appointments:
                    print(f"ID: {a.id}, 客户: {a.customer.name}, 服装: {a.clothing.name}, 时间: {a.appointment_date.strftime('%H:%M')}, 状态: {a.status}")
            pause_for_input()
            
        elif choice == 5:
            print_header("取消预约")
            appointment_id = get_user_input("请输入预约ID：", int)
            reason = get_user_input("取消原因（可选）：", allow_empty=True)
            
            success, message = AppointmentService.cancel_appointment(db, appointment_id, reason)
            print(f"\n{message}")
            pause_for_input()
            
        elif choice == 6:
            print_header("完成预约")
            appointment_id = get_user_input("请输入预约ID：", int)
            notes = get_user_input("完成备注（可选）：", allow_empty=True)
            
            success, message = AppointmentService.complete_appointment(db, appointment_id, notes)
            print(f"\n{message}")
            pause_for_input()
            
    db.close()

def rental_management():
    db = SessionLocal()
    while True:
        print_header("租赁订单管理")
        print_menu([
            "创建租赁订单",
            "归还服装",
            "续租订单",
            "取消订单",
            "查看订单列表",
            "查看订单详情",
            "查看逾期订单",
            "按日期范围查询订单",
            "支付管理",
            "押金退还"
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
                customer, message = CustomerService.add_customer(db, name, phone)
                print(f"\n{message}")
            
            clothing_id = get_user_input("服装ID：", int)
            rental_date = get_user_input("租赁日期（格式：YYYY-MM-DD，今天直接回车）：", date, allow_empty=True, default=date.today())
            expected_return_date = get_user_input("预计归还日期（格式：YYYY-MM-DD）：", date)
            paid_amount = get_user_input("已支付金额（可选，默认0）：", float, allow_empty=True, default=0)
            payment_method = get_user_input("支付方式（可选，如：微信、支付宝、现金等）：", allow_empty=True)
            notes = get_user_input("备注（可选）：", allow_empty=True)
            
            order, message = RentalService.create_rental(
                db, customer.id, clothing_id, rental_date, expected_return_date,
                paid_amount, payment_method, notes
            )
            print(f"\n{message}")
            if order:
                print(f"订单号：{order.order_number}")
                print(f"租金：{format_currency(order.total_amount)}，押金：{format_currency(order.deposit)}")
            pause_for_input()
            
        elif choice == 2:
            print_header("归还服装")
            order_id = get_user_input("订单ID：", int)
            order = RentalService.get_order_by_id(db, order_id)
            
            if not order:
                print("订单不存在")
            else:
                print(f"\n订单信息：")
                print(f"  客户: {order.customer.name}")
                print(f"  服装: {order.clothing.name}")
                print(f"  预计归还: {order.expected_return_date}")
                
                actual_return_date = get_user_input("实际归还日期（格式：YYYY-MM-DD，今天直接回车）：", date, allow_empty=True, default=date.today())
                check_damage = get_user_input("是否已检查无损坏？(y/n)：").lower() == 'y'
                damage_description = None
                
                if not check_damage:
                    damage_description = get_user_input("请描述损坏情况（可选）：", allow_empty=True)
                
                returned_order, message = RentalService.return_clothing(
                    db, order_id, actual_return_date, check_damage, damage_description
                )
                print(f"\n{message}")
            pause_for_input()
            
        elif choice == 3:
            print_header("续租订单")
            order_id = get_user_input("订单ID：", int)
            order = RentalService.get_order_by_id(db, order_id)
            
            if not order:
                print("订单不存在")
            else:
                print(f"\n当前订单信息：")
                print(f"  预计归还日期: {order.expected_return_date}")
                print(f"  日租金: {format_currency(order.daily_price)}")
                
                new_return_date = get_user_input("新的预计归还日期（格式：YYYY-MM-DD）：", date)
                
                extended_order, message = RentalService.extend_rental(db, order_id, new_return_date)
                print(f"\n{message}")
            pause_for_input()
            
        elif choice == 4:
            print_header("取消订单")
            order_id = get_user_input("订单ID：", int)
            reason = get_user_input("取消原因（可选）：", allow_empty=True)
            
            success, message = RentalService.cancel_order(db, order_id, reason)
            print(f"\n{message}")
            pause_for_input()
            
        elif choice == 5:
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
                    print(f"\n共 {len(orders)} 条订单")
                    print(f"{'订单号':<22} {'客户':<10} {'服装':<15} {'租赁日期':<12} {'状态':<10} {'金额':<10}")
                    print("-"*95)
                    for o in orders:
                        print(f"{o.order_number:<22} {o.customer.name:<10} {o.clothing.name:<15} {format_date(o.rental_date):<12} {o.status:<10} {format_currency(o.total_amount):<10}")
            pause_for_input()
            
        elif choice == 6:
            print_header("订单详情")
            order_id = get_user_input("订单ID：", int)
            order = RentalService.get_order_by_id(db, order_id)
            
            if not order:
                order_number = get_user_input("订单号（可选，通过订单号查询）：", allow_empty=True)
                if order_number:
                    order = RentalService.get_order_by_number(db, order_number)
            
            if not order:
                print("订单不存在")
            else:
                print(f"\n订单号：{order.order_number}")
                print(f"客户：{order.customer.name} (电话：{order.customer.phone})")
                print(f"服装：{order.clothing.name} (类别：{order.clothing.category})")
                print(f"租赁日期：{format_date(order.rental_date)}")
                print(f"预计归还：{format_date(order.expected_return_date)}")
                print(f"实际归还：{format_date(order.actual_return_date)}")
                print(f"日租金：{format_currency(order.daily_price)}")
                print(f"押金：{format_currency(order.deposit)}")
                print(f"总金额：{format_currency(order.total_amount)}")
                print(f"已支付：{format_currency(order.paid_amount)}")
                print(f"状态：{order.status}")
                
                payments = PaymentService.get_payments_by_order(db, order.id)
                if payments:
                    print(f"\n支付记录：")
                    for p in payments:
                        print(f"  - {p.payment_type}: {format_currency(p.amount)} ({p.payment_method or '未指定'}), {p.payment_date}")
                
                if order.late_fees:
                    print(f"\n逾期费用：")
                    for lf in order.late_fees:
                        paid_status = "已支付" if lf.is_paid else "未支付"
                        print(f"  逾期{lf.late_days}天，费用{format_currency(lf.total_late_fee)}，{paid_status}")
            pause_for_input()
            
        elif choice == 7:
            print_header("逾期订单")
            overdue_orders = RentalService.get_overdue_orders(db)
            
            if not overdue_orders:
                print("暂无逾期订单")
            else:
                print(f"\n共 {len(overdue_orders)} 个逾期订单")
                print(f"{'订单号':<22} {'客户':<10} {'服装':<15} {'预计归还':<12} {'逾期天数':<10}")
                print("-"*80)
                for o in overdue_orders:
                    late_days = (date.today() - o.expected_return_date).days
                    print(f"{o.order_number:<22} {o.customer.name:<10} {o.clothing.name:<15} {format_date(o.expected_return_date):<12} {late_days:<10}天")
            pause_for_input()
            
        elif choice == 8:
            print_header("按日期范围查询订单")
            start_date = get_user_input("开始日期（格式：YYYY-MM-DD）：", date)
            end_date = get_user_input("结束日期（格式：YYYY-MM-DD）：", date)
            
            date_types = ["rental", "expected_return", "actual_return"]
            print("\n日期类型选项：")
            print("  1. 租赁日期")
            print("  2. 预计归还日期")
            print("  3. 实际归还日期")
            
            type_choice = get_user_input("请选择日期类型：", int)
            if 1 <= type_choice <= len(date_types):
                date_type = date_types[type_choice - 1]
                orders = RentalService.get_orders_by_date_range(db, start_date, end_date, date_type)
                
                if not orders:
                    print("该日期范围内暂无订单")
                else:
                    print(f"\n共 {len(orders)} 条订单")
                    for o in orders:
                        print(f"订单号: {o.order_number}, 客户: {o.customer.name}, 服装: {o.clothing.name}, 状态: {o.status}")
            pause_for_input()
            
        elif choice == 9:
            payment_management(db)
            
        elif choice == 10:
            print_header("押金退还")
            order_id = get_user_input("订单ID：", int)
            order = RentalService.get_order_by_id(db, order_id)
            
            if not order:
                print("订单不存在")
            else:
                print(f"\n订单信息：")
                print(f"  状态: {order.status}")
                print(f"  押金: {format_currency(order.deposit)}")
                
                payments = PaymentService.get_payments_by_order(db, order.id)
                total_paid = sum(p.amount for p in payments if p.payment_type != "deposit_refund")
                total_refunded = sum(p.amount for p in payments if p.payment_type == "deposit_refund")
                max_refund = min(order.deposit, total_paid - total_refunded)
                
                print(f"  可退还金额: {format_currency(max_refund)}")
                
                if max_refund <= 0:
                    print("无可退还金额")
                else:
                    refund_amount = get_user_input(f"退还金额（默认可退还全额 {max_refund}）：", float, allow_empty=True, default=max_refund)
                    payment_method = get_user_input("退还方式（可选）：", allow_empty=True)
                    
                    result, message = PaymentService.refund_deposit(db, order_id, refund_amount, payment_method)
                    print(f"\n{message}")
            pause_for_input()
            
    db.close()

def payment_management(db):
    while True:
        print_header("支付管理")
        print_menu([
            "添加支付记录",
            "查看订单支付记录",
            "按类型查看支付记录"
        ])
        
        choice = get_user_input("请选择操作：", int)
        
        if choice == 0:
            break
            
        elif choice == 1:
            print_header("添加支付记录")
            order_id = get_user_input("订单ID：", int)
            order = RentalService.get_order_by_id(db, order_id)
            
            if not order:
                print("订单不存在")
            else:
                payment_types = ["deposit", "rental", "late_fee", "compensation"]
                print("\n支付类型：")
                for i, t in enumerate(payment_types, 1):
                    print(f"  {i}. {t}")
                
                type_choice = get_user_input("请选择支付类型：", int)
                if 1 <= type_choice <= len(payment_types):
                    payment_type = payment_types[type_choice - 1]
                    amount = get_user_input("支付金额：", float)
                    payment_method = get_user_input("支付方式（可选）：", allow_empty=True)
                    transaction_id = get_user_input("交易号（可选）：", allow_empty=True)
                    notes = get_user_input("备注（可选）：", allow_empty=True)
                    
                    payment, message = PaymentService.add_payment(
                        db, order_id, payment_type, amount, payment_method, transaction_id, notes
                    )
                    print(f"\n{message}")
            pause_for_input()
            
        elif choice == 2:
            print_header("查看订单支付记录")
            order_id = get_user_input("订单ID：", int)
            payments = PaymentService.get_payments_by_order(db, order_id)
            
            if not payments:
                print("该订单暂无支付记录")
            else:
                print(f"\n共 {len(payments)} 条支付记录")
                print(f"{'类型':<15} {'金额':<12} {'方式':<10} {'时间':<20}")
                print("-"*60)
                for p in payments:
                    print(f"{p.payment_type:<15} {format_currency(p.amount):<12} {p.payment_method or '-':<10} {p.payment_date.strftime('%Y-%m-%d %H:%M'):<20}")
            pause_for_input()
            
        elif choice == 3:
            print_header("按类型查看支付记录")
            payment_types = ["deposit", "rental", "late_fee", "compensation", "deposit_refund"]
            print("支付类型：")
            for i, t in enumerate(payment_types, 1):
                print(f"  {i}. {t}")
            
            type_choice = get_user_input("请选择支付类型：", int)
            if 1 <= type_choice <= len(payment_types):
                payment_type = payment_types[type_choice - 1]
                payments = PaymentService.get_payments_by_type(db, payment_type)
                
                if not payments:
                    print(f"暂无{payment_type}类型的支付记录")
                else:
                    print(f"\n共 {len(payments)} 条记录")
                    for p in payments:
                        print(f"订单ID: {p.order_id}, 金额: {format_currency(p.amount)}, 时间: {p.payment_date}")
            pause_for_input()

def cleaning_management():
    db = SessionLocal()
    while True:
        print_header("清洗记录管理")
        print_menu([
            "添加清洗记录",
            "查看所有清洗记录",
            "查看指定服装的清洗记录",
            "查看清洗统计"
        ])
        
        choice = get_user_input("请选择操作：", int)
        
        if choice == 0:
            break
            
        elif choice == 1:
            print_header("添加清洗记录")
            clothing_id = get_user_input("服装ID：", int)
            cleaned_by = get_user_input("清洗人（可选）：", allow_empty=True)
            cleaning_method = get_user_input("清洗方式（可选）：", allow_empty=True)
            cost = get_user_input("清洗费用（可选，默认0）：", float, allow_empty=True, default=0)
            notes = get_user_input("备注（可选）：", allow_empty=True)
            
            record, message = CleaningService.add_cleaning_record(
                db, clothing_id, cleaned_by, cleaning_method, cost, notes
            )
            print(f"\n{message}")
            pause_for_input()
            
        elif choice == 2:
            print_header("所有清洗记录")
            start_date = get_user_input("开始日期（可选）：", date, allow_empty=True)
            end_date = get_user_input("结束日期（可选）：", date, allow_empty=True)
            
            records = CleaningService.get_cleaning_records(db, start_date=start_date, end_date=end_date)
            
            if not records:
                print("暂无清洗记录")
            else:
                print(f"\n共 {len(records)} 条清洗记录")
                print(f"{'ID':<5} {'服装':<15} {'清洗日期':<12} {'清洗人':<10} {'费用':<10}")
                print("-"*60)
                for r in records:
                    print(f"{r.id:<5} {r.clothing.name:<15} {format_date(r.cleaned_date):<12} {r.cleaned_by or '-':<10} {format_currency(r.cost):<10}")
            pause_for_input()
            
        elif choice == 3:
            print_header("指定服装的清洗记录")
            clothing_id = get_user_input("服装ID：", int)
            records = CleaningService.get_cleaning_records(db, clothing_id)
            
            if not records:
                print("该服装暂无清洗记录")
            else:
                print(f"\n服装 {clothing_id} 的清洗记录：")
                for r in records:
                    print(f"日期: {r.cleaned_date}, 方式: {r.cleaning_method or '-'}, 费用: {format_currency(r.cost)}")
            pause_for_input()
            
        elif choice == 4:
            print_header("清洗统计")
            start_date = get_user_input("开始日期（可选）：", date, allow_empty=True)
            end_date = get_user_input("结束日期（可选）：", date, allow_empty=True)
            
            stats = CleaningService.get_cleaning_statistics(db, start_date, end_date)
            
            print(f"\n清洗统计：")
            print(f"  总清洗次数: {stats['total_cleanings']}")
            print(f"  总费用: {format_currency(stats['total_cost'])}")
            print(f"  平均费用: {format_currency(stats['average_cost'])}")
            pause_for_input()
            
    db.close()

def damage_management():
    db = SessionLocal()
    while True:
        print_header("损坏赔偿管理")
        print_menu([
            "报告服装损坏",
            "查看损坏记录",
            "处理损坏记录",
            "查看损坏统计"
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
            repair_cost = get_user_input("维修费用（可选，默认0）：", float, allow_empty=True, default=0)
            compensation_amount = get_user_input("赔偿金额（可选，默认0）：", float, allow_empty=True, default=0)
            notes = get_user_input("备注（可选）：", allow_empty=True)
            
            record, message = DamageService.report_damage(
                db, order_id, clothing_id, damage_description, repair_cost, compensation_amount, notes
            )
            print(f"\n{message}")
            pause_for_input()
            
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
                start_date = get_user_input("开始日期（可选）：", date, allow_empty=True)
                end_date = get_user_input("结束日期（可选）：", date, allow_empty=True)
                
                records = DamageService.get_damage_records(db, status, start_date, end_date)
                
                if not records:
                    print("暂无损坏记录")
                else:
                    print(f"\n共 {len(records)} 条记录")
                    print(f"{'ID':<5} {'服装':<15} {'日期':<12} {'状态':<15} {'赔偿金额':<10}")
                    print("-"*65)
                    for r in records:
                        print(f"{r.id:<5} {r.clothing.name:<15} {format_date(r.damage_date):<12} {r.status:<15} {format_currency(r.compensation_amount):<10}")
            pause_for_input()
            
        elif choice == 3:
            print_header("处理损坏记录")
            damage_id = get_user_input("损坏记录ID：", int)
            damage = DamageService.get_damage_by_id(db, damage_id)
            
            if not damage:
                print("损坏记录不存在")
            else:
                print(f"\n当前信息：")
                print(f"  服装: {damage.clothing.name}")
                print(f"  损坏描述: {damage.damage_description}")
                print(f"  维修费用: {format_currency(damage.repair_cost)}")
                print(f"  赔偿金额: {format_currency(damage.compensation_amount)}")
                print(f"  当前状态: {damage.status}")
                
                status_options = ["repaired", "compensated", "written_off"]
                print("\n处理选项：")
                for i, s in enumerate(status_options, 1):
                    print(f"  {i}. {s}")
                
                status_choice = get_user_input("请选择处理方式：", int)
                if 1 <= status_choice <= len(status_options):
                    new_status = status_options[status_choice - 1]
                    actual_compensation = get_user_input("实际赔偿金额（可选，回车保持原值）：", float, allow_empty=True)
                    notes = get_user_input("处理备注（可选）：", allow_empty=True)
                    
                    result, message = DamageService.resolve_damage(db, damage_id, new_status, actual_compensation, notes)
                    print(f"\n{message}")
            pause_for_input()
            
        elif choice == 4:
            print_header("损坏赔偿统计")
            stats = StatisticsService.get_damage_statistics(db)
            
            print(f"\n损坏赔偿统计：")
            print(f"  待处理损坏记录: {stats['pending_damages']}")
            print(f"  累计赔偿金额: {format_currency(stats['total_compensation'])}")
            print(f"  累计维修费用: {format_currency(stats['total_repair_cost'])}")
            pause_for_input()
            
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
            "客户统计",
            "收入汇总统计",
            "更新逾期订单状态"
        ])
        
        choice = get_user_input("请选择操作：", int)
        
        if choice == 0:
            break
            
        elif choice == 1:
            print_header("今日统计")
            stats = StatisticsService.get_daily_statistics(db, date.today())
            print(f"\n日期：{stats['date']}")
            print(f"今日订单数：{stats['total_orders']}")
            print(f"今日营收：{format_currency(stats['total_revenue'])}")
            print(f"今日押金：{format_currency(stats['total_deposits'])}")
            print(f"今日收入：{format_currency(stats['total_payments'])}")
            print(f"今日退款：{format_currency(stats['total_refunds'])}")
            print(f"今日净收入：{format_currency(stats['net_income'])}")
            pause_for_input()
            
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
                print(f"总营收：{format_currency(stats['total_revenue'])}")
                print(f"总押金：{format_currency(stats['total_deposits'])}")
                print(f"总收入：{format_currency(stats['total_payments'])}")
                print(f"总退款：{format_currency(stats['total_refunds'])}")
                print(f"逾期费用：{format_currency(stats['total_late_fees'])}")
                print(f"净收入：{format_currency(stats['net_income'])}")
            pause_for_input()
            
        elif choice == 3:
            print_header("服装使用率统计")
            days = get_user_input("统计周期（天，默认30）：", int, allow_empty=True, default=30)
            report = StatisticsService.get_clothing_utilization(db, days)
            
            if not report:
                print("暂无数据")
            else:
                print(f"\n近{days}天服装使用率统计（按租赁次数排序）：")
                print(f"{'排名':<5} {'名称':<20} {'类别':<10} {'状态':<10} {'租赁次数':<10} {'使用天数':<10} {'使用率':<10}")
                print("-"*95)
                for i, item in enumerate(report, 1):
                    print(f"{i:<5} {item['name']:<20} {item['category']:<10} {item['status']:<10} {item['rental_count']:<10} {item['total_rental_days']:<10} {item['utilization_rate']:.1f}%{'':<5}")
            pause_for_input()
            
        elif choice == 4:
            print_header("逾期统计")
            stats = StatisticsService.get_overdue_statistics(db)
            print(f"\n逾期统计：")
            print(f"逾期订单数：{stats['total_overdue_orders']}")
            print(f"总逾期天数：{stats['total_late_days']}天")
            print(f"预计逾期费用：{format_currency(stats['estimated_late_fees'])}")
            print(f"已收取逾期费用：{format_currency(stats['total_paid_late_fees'])}")
            pause_for_input()
            
        elif choice == 5:
            print_header("客户统计")
            days = get_user_input("统计周期（天，默认30）：", int, allow_empty=True, default=30)
            stats = StatisticsService.get_customer_statistics(db, days)
            
            print(f"\n近{days}天客户统计：")
            print(f"  总客户数: {stats['total_customers']}")
            print(f"  活跃客户数: {stats['active_customers']}")
            
            if stats['top_customers']:
                print(f"\nTop 10 租赁客户：")
                print(f"{'排名':<5} {'客户名':<15} {'电话':<15} {'租赁次数':<10}")
                print("-"*55)
                for i, c in enumerate(stats['top_customers'], 1):
                    print(f"{i:<5} {c['name']:<15} {c['phone']:<15} {c['rental_count']:<10}")
            pause_for_input()
            
        elif choice == 6:
            print_header("收入汇总统计")
            start_date = get_user_input("开始日期（格式：YYYY-MM-DD）：", date)
            end_date = get_user_input("结束日期（格式：YYYY-MM-DD）：", date)
            
            stats = StatisticsService.get_revenue_summary(db, start_date, end_date)
            
            print(f"\n收入汇总（{stats['period_start']} 至 {stats['period_end']}）：")
            print(f"  租赁营收：{format_currency(stats['total_rental_revenue'])}")
            print(f"  实际收入：{format_currency(stats['total_payments'])}")
            print(f"  退款金额：{format_currency(stats['total_refunds'])}")
            print(f"  逾期费用：{format_currency(stats['total_late_fees'])}")
            print(f"  赔偿收入：{format_currency(stats['total_compensations'])}")
            print(f"  净收入：{format_currency(stats['net_income'])}")
            pause_for_input()
            
        elif choice == 7:
            print_header("更新逾期订单状态")
            count = RentalService.check_and_update_overdue_orders(db)
            print(f"\n已更新 {count} 个逾期订单状态")
            pause_for_input()
            
    db.close()

def main_menu():
    while True:
        print_header("演出服租赁管理系统 v2.0")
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
            confirm = get_user_input("确定要初始化数据库吗？这将创建所有表结构。(y/n)：")
            if confirm.lower() == 'y':
                init_db()
                print("数据库初始化完成！")
            pause_for_input()

def main():
    print("\n" + "="*60)
    print("  欢迎使用演出服租赁管理系统")
    print("  版本 2.0 - 功能增强版")
    print("="*60)
    print("\n系统正在启动...")
    init_db()
    print("数据库已就绪！\n")
    main_menu()

if __name__ == "__main__":
    main()
