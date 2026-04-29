from datetime import datetime, date, timedelta
from config import SessionLocal, init_db
from models import Clothing, Customer, RentalOrder
from services import (
    ClothingService, CustomerService, AppointmentService, 
    RentalService, CleaningService, DamageService, StatisticsService
)

def run_tests():
    print("="*60)
    print("  演出服租赁系统功能测试")
    print("="*60)
    
    # 初始化数据库
    init_db()
    db = SessionLocal()
    
    try:
        print("\n[测试 1] 添加服装")
        clothing1 = ClothingService.add_clothing(
            db, 
            name="红色晚礼服", 
            category="礼服", 
            size="M", 
            color="红色", 
            price_per_day=50.0, 
            deposit=200.0,
            description="优雅红色晚礼服，适合晚宴场合"
        )
        clothing2 = ClothingService.add_clothing(
            db, 
            name="古典舞服", 
            category="舞蹈服", 
            size="L", 
            color="白色", 
            price_per_day=30.0, 
            deposit=100.0
        )
        print(f"  ✓ 添加服装成功: {clothing1.name} (ID: {clothing1.id})")
        print(f"  ✓ 添加服装成功: {clothing2.name} (ID: {clothing2.id})")
        
        print("\n[测试 2] 查看所有服装")
        all_clothing = ClothingService.get_all_clothing(db)
        print(f"  ✓ 服装总数: {len(all_clothing)}")
        for c in all_clothing:
            print(f"      - {c.name} ({c.category}) - ¥{c.price_per_day}/天")
        
        print("\n[测试 3] 添加客户")
        customer1 = CustomerService.add_customer(
            db,
            name="张三",
            phone="13800138001",
            id_card="110101199001011234",
            address="北京市朝阳区"
        )
        customer2 = CustomerService.add_customer(
            db,
            name="李四",
            phone="13800138002"
        )
        print(f"  ✓ 添加客户成功: {customer1.name} (ID: {customer1.id})")
        print(f"  ✓ 添加客户成功: {customer2.name} (ID: {customer2.id})")
        
        print("\n[测试 4] 创建试穿预约")
        appointment, message = AppointmentService.create_appointment(
            db,
            customer_id=customer1.id,
            clothing_id=clothing1.id,
            appointment_date=datetime.now() + timedelta(days=1),
            notes="首次试穿"
        )
        if appointment:
            print(f"  ✓ 预约创建成功: ID={appointment.id}, 时间={appointment.appointment_date}")
        else:
            print(f"  ✗ 预约创建失败: {message}")
        
        print("\n[测试 5] 创建租赁订单")
        rental_date = date.today()
        expected_return_date = rental_date + timedelta(days=3)
        
        order, message = RentalService.create_rental(
            db,
            customer_id=customer1.id,
            clothing_id=clothing1.id,
            rental_date=rental_date,
            expected_return_date=expected_return_date,
            paid_amount=150.0,
            payment_method="微信"
        )
        if order:
            print(f"  ✓ 订单创建成功: 订单号={order.order_number}")
            print(f"      客户: {order.customer.name}, 服装: {order.clothing.name}")
            print(f"      租赁日期: {order.rental_date}")
            print(f"      预计归还: {order.expected_return_date}")
            print(f"      日租金: ¥{order.daily_price}, 押金: ¥{order.deposit}")
            print(f"      总金额: ¥{order.total_amount}, 已支付: ¥{order.paid_amount}")
        else:
            print(f"  ✗ 订单创建失败: {message}")
        
        print("\n[测试 6] 检查服装状态变化")
        updated_clothing = db.query(Clothing).filter_by(id=clothing1.id).first()
        print(f"  ✓ 服装状态: {updated_clothing.status} (预期: rented)")
        
        print("\n[测试 7] 归还服装（产生逾期）")
        actual_return_date = expected_return_date + timedelta(days=2)  # 逾期2天
        returned_order, message = RentalService.return_clothing(
            db,
            order_id=order.id,
            actual_return_date=actual_return_date,
            check_damage=False
        )
        if returned_order:
            print(f"  ✓ 服装归还成功")
            print(f"      实际归还日期: {returned_order.actual_return_date}")
            print(f"      订单状态: {returned_order.status}")
            
            # 检查逾期费用
            if returned_order.late_fees:
                for lf in returned_order.late_fees:
                    print(f"      逾期天数: {lf.late_days}天")
                    print(f"      逾期费用: ¥{lf.total_late_fee}")
            else:
                print(f"      无逾期费用")
        else:
            print(f"  ✗ 归还失败: {message}")
        
        print("\n[测试 8] 添加清洗记录")
        cleaning_record, message = CleaningService.add_cleaning_record(
            db,
            clothing_id=clothing1.id,
            cleaned_by="王阿姨",
            cleaning_method="干洗",
            cost=20.0,
            notes="常规清洗"
        )
        if cleaning_record:
            print(f"  ✓ 清洗记录添加成功: ID={cleaning_record.id}")
        else:
            print(f"  ✗ 清洗记录添加失败: {message}")
        
        print("\n[测试 9] 报告服装损坏")
        damage_record, message = DamageService.report_damage(
            db,
            order_id=order.id,
            clothing_id=clothing1.id,
            damage_description="裙摆处有轻微勾丝，约5cm",
            repair_cost=30.0,
            compensation_amount=50.0,
            notes="客户愿意承担赔偿"
        )
        if damage_record:
            print(f"  ✓ 损坏记录添加成功: ID={damage_record.id}")
            print(f"      损坏描述: {damage_record.damage_description}")
            print(f"      维修费用: ¥{damage_record.repair_cost}")
            print(f"      赔偿金额: ¥{damage_record.compensation_amount}")
        else:
            print(f"  ✗ 损坏记录添加失败: {message}")
        
        print("\n[测试 10] 今日统计")
        daily_stats = StatisticsService.get_daily_statistics(db, date.today())
        print(f"  ✓ 今日统计:")
        print(f"      日期: {daily_stats['date']}")
        print(f"      订单数: {daily_stats['total_orders']}")
        print(f"      营收: ¥{daily_stats['total_revenue']}")
        print(f"      押金: ¥{daily_stats['total_deposits']}")
        
        print("\n[测试 11] 服装使用率统计")
        utilization = StatisticsService.get_clothing_utilization(db, days=30)
        print(f"  ✓ 近30天服装使用率:")
        for item in utilization:
            print(f"      - {item['name']} ({item['category']}): 租赁{item['rental_count']}次, 状态:{item['status']}")
        
        print("\n[测试 12] 逾期统计")
        overdue_stats = StatisticsService.get_overdue_statistics(db)
        print(f"  ✓ 逾期统计:")
        print(f"      逾期订单数: {overdue_stats['total_overdue_orders']}")
        print(f"      总逾期天数: {overdue_stats['total_late_days']}")
        print(f"      预计逾期费用: ¥{overdue_stats['estimated_late_fees']}")
        
        print("\n[测试 13] 损坏赔偿统计")
        damage_stats = StatisticsService.get_damage_statistics(db)
        print(f"  ✓ 损坏赔偿统计:")
        print(f"      待处理损坏记录: {damage_stats['pending_damages']}")
        print(f"      累计赔偿金额: ¥{damage_stats['total_compensation']}")
        
        print("\n[测试 14] 搜索服装")
        search_results = ClothingService.search_clothing(db, keyword="礼服")
        print(f"  ✓ 搜索'礼服'结果: {len(search_results)}条")
        for c in search_results:
            print(f"      - {c.name} (¥{c.price_per_day}/天)")
        
        print("\n[测试 15] 搜索客户")
        customer_results = CustomerService.search_customers(db, keyword="张")
        print(f"  ✓ 搜索'张'结果: {len(customer_results)}条")
        for c in customer_results:
            print(f"      - {c.name} ({c.phone})")
        
        print("\n" + "="*60)
        print("  所有测试完成!")
        print("="*60)
        
    except Exception as e:
        print(f"\n✗ 测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    run_tests()
