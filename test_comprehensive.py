from datetime import date, timedelta
from config import init_db, SessionLocal
from services import (
    ClothingService, CustomerService, RentalService, 
    PaymentService, DamageService, CleaningService,
    AppointmentService
)

def test_basic_operations():
    print("="*70)
    print("  测试 1: 基本操作测试")
    print("="*70)
    
    db = SessionLocal()
    
    try:
        # 测试添加服装
        clothing, msg = ClothingService.add_clothing(
            db, "测试晚礼服", "礼服", "M", "黑色", 80.0, 300.0, "高级黑色晚礼服"
        )
        assert clothing is not None, f"添加服装失败: {msg}"
        print(f"✓ 添加服装成功: {clothing.name} (ID: {clothing.id})")
        
        # 测试添加客户
        customer, msg = CustomerService.add_customer(
            db, "测试客户", "13800138000", None, "测试地址"
        )
        assert customer is not None, f"添加客户失败: {msg}"
        print(f"✓ 添加客户成功: {customer.name} (ID: {customer.id})")
        
        # 测试创建订单
        rental_date = date.today()
        return_date = rental_date + timedelta(days=3)
        
        order, msg = RentalService.create_rental(
            db, customer.id, clothing.id, rental_date, return_date, 240.0, "微信"
        )
        assert order is not None, f"创建订单失败: {msg}"
        print(f"✓ 创建订单成功: 订单号={order.order_number}")
        
        # 测试服装状态变为已租
        updated_clothing = ClothingService.get_clothing_by_id(db, clothing.id)
        assert updated_clothing.status == "rented", f"服装状态不正确: {updated_clothing.status}"
        print(f"✓ 服装状态正确: {updated_clothing.status}")
        
        # 测试支付摘要
        summary = PaymentService.get_payment_summary(db, order.id)
        assert summary['total_paid'] == 240.0, f"支付摘要不正确: {summary['total_paid']}"
        print(f"✓ 支付摘要正确: 总支付={summary['total_paid']}")
        
        db.commit()
        print("\n✓ 所有基本操作测试通过!")
        return clothing, customer, order
        
    except AssertionError as e:
        db.rollback()
        print(f"\n✗ 测试失败: {e}")
        return None, None, None
    finally:
        db.close()

def test_return_clothing_logic():
    print("\n" + "="*70)
    print("  测试 2: 归还服装逻辑测试")
    print("="*70)
    
    db = SessionLocal()
    
    try:
        # 创建测试数据
        clothing, msg = ClothingService.add_clothing(
            db, "测试归还服装", "礼服", "L", "红色", 60.0, 200.0
        )
        assert clothing is not None, f"添加服装失败: {msg}"
        
        customer, msg = CustomerService.add_customer(
            db, "归还测试客户", "13912345678"
        )
        assert customer is not None, f"添加客户失败: {msg}"
        
        # 创建订单
        rental_date = date.today()
        return_date = rental_date + timedelta(days=2)
        
        order, msg = RentalService.create_rental(
            db, customer.id, clothing.id, rental_date, return_date, 120.0
        )
        assert order is not None, f"创建订单失败: {msg}"
        
        db.commit()
        
        # 测试 1: 正常归还，检查无损坏
        print("\n测试 2.1: 正常归还（检查无损坏）")
        actual_return = return_date  # 按时归还
        returned_order, msg = RentalService.return_clothing(
            db, order.id, actual_return, check_damage=True
        )
        assert returned_order is not None, f"归还失败: {msg}"
        
        # 检查服装状态应该是 available
        updated_clothing = ClothingService.get_clothing_by_id(db, clothing.id)
        assert updated_clothing.status == "available", f"服装状态应为 available，实际: {updated_clothing.status}"
        print(f"✓ 服装状态正确: {updated_clothing.status}")
        
        # 检查是否创建了清洗记录（不应该创建，因为 check_damage=True）
        cleaning_records = CleaningService.get_cleaning_records(db, clothing.id)
        assert len(cleaning_records) == 0, f"不应该创建清洗记录，但创建了 {len(cleaning_records)} 条"
        print(f"✓ 未创建清洗记录（符合预期）")
        
        db.commit()
        
        # 测试 2: 正常归还，未检查损坏
        print("\n测试 2.2: 正常归还（未检查损坏）")
        clothing2, msg = ClothingService.add_clothing(
            db, "测试清洗服装", "戏服", "M", "蓝色", 50.0, 150.0
        )
        assert clothing2 is not None, f"添加服装失败: {msg}"
        
        order2, msg = RentalService.create_rental(
            db, customer.id, clothing2.id, rental_date, return_date, 100.0
        )
        assert order2 is not None, f"创建订单失败: {msg}"
        
        db.commit()
        
        returned_order2, msg = RentalService.return_clothing(
            db, order2.id, actual_return, check_damage=False
        )
        assert returned_order2 is not None, f"归还失败: {msg}"
        
        # 检查服装状态应该是 cleaning
        updated_clothing2 = ClothingService.get_clothing_by_id(db, clothing2.id)
        assert updated_clothing2.status == "cleaning", f"服装状态应为 cleaning，实际: {updated_clothing2.status}"
        print(f"✓ 服装状态正确: {updated_clothing2.status}")
        
        # 检查是否创建了清洗记录
        cleaning_records2 = CleaningService.get_cleaning_records(db, clothing2.id)
        assert len(cleaning_records2) > 0, f"应该创建清洗记录"
        print(f"✓ 已创建清洗记录（符合预期）")
        
        db.commit()
        
        # 测试 3: 归还时报告损坏
        print("\n测试 2.3: 归还时报告损坏")
        clothing3, msg = ClothingService.add_clothing(
            db, "测试损坏服装", "舞蹈服", "S", "绿色", 40.0, 100.0
        )
        assert clothing3 is not None, f"添加服装失败: {msg}"
        
        order3, msg = RentalService.create_rental(
            db, customer.id, clothing3.id, rental_date, return_date, 80.0
        )
        assert order3 is not None, f"创建订单失败: {msg}"
        
        db.commit()
        
        returned_order3, msg = RentalService.return_clothing(
            db, order3.id, actual_return, check_damage=False,
            damage_description="裙摆有勾丝，约5cm"
        )
        assert returned_order3 is not None, f"归还失败: {msg}"
        
        # 检查服装状态应该是 damaged
        updated_clothing3 = ClothingService.get_clothing_by_id(db, clothing3.id)
        assert updated_clothing3.status == "damaged", f"服装状态应为 damaged，实际: {updated_clothing3.status}"
        print(f"✓ 服装状态正确: {updated_clothing3.status}")
        
        # 检查是否创建了损坏记录
        damage_records = DamageService.get_damage_records(db, clothing_id=clothing3.id)
        assert len(damage_records) > 0, f"应该创建损坏记录"
        print(f"✓ 已创建损坏记录（符合预期）")
        
        # 检查是否没有创建清洗记录
        cleaning_records3 = CleaningService.get_cleaning_records(db, clothing3.id)
        assert len(cleaning_records3) == 0, f"有损坏时不应该创建清洗记录"
        print(f"✓ 未创建清洗记录（符合预期，因为有损坏）")
        
        db.commit()
        
        print("\n✓ 所有归还服装逻辑测试通过!")
        return True
        
    except AssertionError as e:
        db.rollback()
        print(f"\n✗ 测试失败: {e}")
        return False
    finally:
        db.close()

def test_overdue_calculation():
    print("\n" + "="*70)
    print("  测试 3: 逾期费用计算测试")
    print("="*70)
    
    db = SessionLocal()
    
    try:
        # 创建测试数据
        clothing, msg = ClothingService.add_clothing(
            db, "逾期测试服装", "礼服", "M", "紫色", 100.0, 500.0
        )
        assert clothing is not None, f"添加服装失败: {msg}"
        
        customer, msg = CustomerService.add_customer(
            db, "逾期测试客户", "13776543210"
        )
        assert customer is not None, f"添加客户失败: {msg}"
        
        # 创建订单（3天）
        rental_date = date.today() - timedelta(days=5)
        expected_return_date = date.today() - timedelta(days=3)
        
        order, msg = RentalService.create_rental(
            db, customer.id, clothing.id, rental_date, expected_return_date, 300.0
        )
        assert order is not None, f"创建订单失败: {msg}"
        
        db.commit()
        
        # 逾期归还（逾期3天）
        actual_return_date = date.today()
        returned_order, msg = RentalService.return_clothing(
            db, order.id, actual_return_date, check_damage=True
        )
        assert returned_order is not None, f"归还失败: {msg}"
        
        # 检查逾期费用
        assert len(returned_order.late_fees) > 0, f"应该有逾期费用记录"
        late_fee = returned_order.late_fees[0]
        
        expected_late_days = 3
        expected_late_fee = expected_late_days * clothing.price_per_day  # 3 * 100 = 300
        
        assert late_fee.late_days == expected_late_days, f"逾期天数应为 {expected_late_days}，实际 {late_fee.late_days}"
        assert late_fee.total_late_fee == expected_late_fee, f"逾期费用应为 {expected_late_fee}，实际 {late_fee.total_late_fee}"
        
        print(f"✓ 逾期天数正确: {late_fee.late_days} 天")
        print(f"✓ 逾期费用正确: ¥{late_fee.total_late_fee}")
        
        db.commit()
        
        print("\n✓ 逾期费用计算测试通过!")
        return True
        
    except AssertionError as e:
        db.rollback()
        print(f"\n✗ 测试失败: {e}")
        return False
    finally:
        db.close()

def test_deposit_refund():
    print("\n" + "="*70)
    print("  测试 4: 押金退还测试")
    print("="*70)
    
    db = SessionLocal()
    
    try:
        # 创建测试数据
        clothing, msg = ClothingService.add_clothing(
            db, "押金测试服装", "礼服", "L", "金色", 120.0, 600.0
        )
        assert clothing is not None, f"添加服装失败: {msg}"
        
        customer, msg = CustomerService.add_customer(
            db, "押金测试客户", "13611223344"
        )
        assert customer is not None, f"添加客户失败: {msg}"
        
        # 创建订单
        rental_date = date.today()
        return_date = rental_date + timedelta(days=2)
        
        order, msg = RentalService.create_rental(
            db, customer.id, clothing.id, rental_date, return_date, 240.0
        )
        assert order is not None, f"创建订单失败: {msg}"
        
        db.commit()
        
        # 先支付押金
        deposit_payment, msg = PaymentService.add_payment(
            db, order.id, "deposit", 600.0, "微信"
        )
        assert deposit_payment is not None, f"支付押金失败: {msg}"
        db.commit()
        print(f"✓ 支付押金成功: ¥600.00")
        
        # 归还服装
        returned_order, msg = RentalService.return_clothing(
            db, order.id, return_date, check_damage=True
        )
        assert returned_order is not None, f"归还失败: {msg}"
        db.commit()
        print(f"✓ 归还服装成功")
        
        # 检查支付摘要
        summary = PaymentService.get_payment_summary(db, order.id)
        print(f"  押金支付: ¥{summary['deposit_paid']}")
        print(f"  押金退还: ¥{summary['deposit_refunded']}")
        print(f"  押金余额: ¥{summary['deposit_balance']}")
        
        # 退还押金
        refund, msg = PaymentService.refund_deposit(db, order.id, 600.0, "微信")
        assert refund is not None, f"退还押金失败: {msg}"
        db.commit()
        print(f"✓ 退还押金成功: ¥600.00")
        
        # 再次检查支付摘要
        summary2 = PaymentService.get_payment_summary(db, order.id)
        assert summary2['deposit_balance'] == 0, f"押金余额应为 0，实际 {summary2['deposit_balance']}"
        print(f"✓ 押金余额正确: ¥{summary2['deposit_balance']}")
        
        print("\n✓ 押金退还测试通过!")
        return True
        
    except AssertionError as e:
        db.rollback()
        print(f"\n✗ 测试失败: {e}")
        return False
    finally:
        db.close()

def test_order_extend():
    print("\n" + "="*70)
    print("  测试 5: 订单续租测试")
    print("="*70)
    
    db = SessionLocal()
    
    try:
        # 创建测试数据
        clothing, msg = ClothingService.add_clothing(
            db, "续租测试服装", "礼服", "M", "银色", 90.0, 400.0
        )
        assert clothing is not None, f"添加服装失败: {msg}"
        
        customer, msg = CustomerService.add_customer(
            db, "续租测试客户", "13555667788"
        )
        assert customer is not None, f"添加客户失败: {msg}"
        
        # 创建订单（2天）
        rental_date = date.today()
        original_return_date = rental_date + timedelta(days=2)
        
        order, msg = RentalService.create_rental(
            db, customer.id, clothing.id, rental_date, original_return_date, 180.0
        )
        assert order is not None, f"创建订单失败: {msg}"
        print(f"✓ 创建订单成功: 预计归还={original_return_date}")
        
        db.commit()
        
        # 续租3天
        new_return_date = original_return_date + timedelta(days=3)
        extended_order, msg = RentalService.extend_rental(db, order.id, new_return_date)
        assert extended_order is not None, f"续租失败: {msg}"
        
        print(f"✓ 续租成功: 新归还日期={extended_order.expected_return_date}")
        
        # 检查订单信息
        expected_additional_days = 3
        expected_additional_amount = expected_additional_days * clothing.price_per_day  # 3 * 90 = 270
        expected_total_amount = 180.0 + expected_additional_amount
        
        assert extended_order.expected_return_date == new_return_date, f"归还日期不正确"
        assert extended_order.total_amount == expected_total_amount, f"总金额应为 {expected_total_amount}，实际 {extended_order.total_amount}"
        
        print(f"✓ 续租额外天数: {expected_additional_days} 天")
        print(f"✓ 续租额外费用: ¥{expected_additional_amount}")
        print(f"✓ 订单总金额: ¥{extended_order.total_amount}")
        
        db.commit()
        
        print("\n✓ 订单续租测试通过!")
        return True
        
    except AssertionError as e:
        db.rollback()
        print(f"\n✗ 测试失败: {e}")
        return False
    finally:
        db.close()

def test_data_validation():
    print("\n" + "="*70)
    print("  测试 6: 数据验证测试")
    print("="*70)
    
    db = SessionLocal()
    
    try:
        # 测试无效的电话号码
        customer, msg = CustomerService.add_customer(
            db, "测试客户", "1234567890"  # 无效电话
        )
        assert customer is None, f"应该拒绝无效电话，但成功了"
        print(f"✓ 正确拒绝无效电话: {msg}")
        
        # 测试无效的价格
        clothing, msg = ClothingService.add_clothing(
            db, "测试服装", "礼服", "M", "红色", -50.0, 200.0  # 负价格
        )
        assert clothing is None, f"应该拒绝负价格，但成功了"
        print(f"✓ 正确拒绝负价格: {msg}")
        
        # 测试无效的押金
        clothing, msg = ClothingService.add_clothing(
            db, "测试服装", "礼服", "M", "红色", 50.0, -100.0  # 负押金
        )
        assert clothing is None, f"应该拒绝负押金，但成功了"
        print(f"✓ 正确拒绝负押金: {msg}")
        
        # 测试正常数据
        clothing, msg = ClothingService.add_clothing(
            db, "验证测试服装", "礼服", "M", "粉色", 70.0, 250.0
        )
        assert clothing is not None, f"应该接受有效数据: {msg}"
        print(f"✓ 正确接受有效数据: {clothing.name}")
        
        # 测试无效的订单日期范围
        customer, msg = CustomerService.add_customer(
            db, "验证客户", "13899887766"
        )
        assert customer is not None, f"添加客户失败: {msg}"
        
        rental_date = date.today()
        return_date = rental_date - timedelta(days=1)  # 归还日期早于租赁日期
        
        order, msg = RentalService.create_rental(
            db, customer.id, clothing.id, rental_date, return_date, 0.0
        )
        assert order is None, f"应该拒绝无效日期范围，但成功了"
        print(f"✓ 正确拒绝无效日期范围: {msg}")
        
        db.commit()
        
        print("\n✓ 数据验证测试通过!")
        return True
        
    except AssertionError as e:
        db.rollback()
        print(f"\n✗ 测试失败: {e}")
        return False
    finally:
        db.close()

def run_all_tests():
    print("="*70)
    print("  演出服租赁系统 - 全面功能测试")
    print("="*70)
    
    # 初始化数据库
    init_db()
    
    # 运行所有测试
    results = []
    
    results.append(("基本操作测试", test_basic_operations() is not None))
    results.append(("归还服装逻辑测试", test_return_clothing_logic()))
    results.append(("逾期费用计算测试", test_overdue_calculation()))
    results.append(("押金退还测试", test_deposit_refund()))
    results.append(("订单续租测试", test_order_extend()))
    results.append(("数据验证测试", test_data_validation()))
    
    # 打印测试结果汇总
    print("\n" + "="*70)
    print("  测试结果汇总")
    print("="*70)
    
    passed = 0
    failed = 0
    
    for test_name, result in results:
        if result:
            passed += 1
            status = "✓ 通过"
        else:
            failed += 1
            status = "✗ 失败"
        print(f"  {test_name}: {status}")
    
    print("\n" + "-"*70)
    print(f"  总计: {passed + failed} 个测试")
    print(f"  通过: {passed} 个")
    print(f"  失败: {failed} 个")
    print("="*70)
    
    return failed == 0

if __name__ == "__main__":
    success = run_all_tests()
    if success:
        print("\n✓ 所有测试通过!")
    else:
        print("\n✗ 部分测试失败，请检查代码")
