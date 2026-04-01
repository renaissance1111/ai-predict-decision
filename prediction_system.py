import mysql.connector
from mysql.connector import Error
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')
import math

class PredictionSystem:
    def __init__(self, host='localhost', port=3306, user='root', password='ld3125@&'):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database_name = 'spare_parts_forecast'
        self.connection = None
        
    def connect(self):
        """连接到MySQL数据库"""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.database_name
            )
            
            if self.connection.is_connected():
                print(f"成功连接到MySQL数据库 '{self.database_name}'")
                return True
            else:
                print("连接失败")
                return False
                
        except Error as e:
            print(f"连接MySQL数据库时出错: {e}")
            return False
    
    def import_excel_data(self, excel_path):
        """从Excel文件导入数据到数据库"""
        try:
            print(f"正在读取Excel文件: {excel_path}")
            
            # 读取Excel文件
            df = pd.read_excel(excel_path, sheet_name='Exc 6 DATA')
            
            print(f"加载了 {len(df)} 行数据")
            print(f"列名: {df.columns.tolist()}")
            
            # 清理和重命名列
            df.columns = [str(col).strip().replace('\n', ' ').replace('  ', ' ') for col in df.columns]
            
            # 标准化列名
            column_mapping = {
                'SKU': 'sku_code',
                'Vendor': 'vendor', 
                'Category': 'category',
                'Title': 'title',
                'Price': 'price',
                'Cost': 'cost',
                'Current Stock': 'current_stock',
                'Open PO\'s': 'open_pos'
            }
            
            # 处理周销售数据列
            week_columns = []
            for col in df.columns:
                if 'week' in str(col).lower():
                    # 标准化周列名
                    if 'week -1' in str(col):
                        column_mapping[col] = 'week_minus_1'
                        week_columns.append('week_minus_1')
                    elif 'week -2' in str(col):
                        column_mapping[col] = 'week_minus_2'
                        week_columns.append('week_minus_2')
                    elif 'week-3' in str(col):
                        column_mapping[col] = 'week_minus_3'
                        week_columns.append('week_minus_3')
                    elif 'week-4' in str(col):
                        column_mapping[col] = 'week_minus_4'
                        week_columns.append('week_minus_4')
            
            df.rename(columns=column_mapping, inplace=True)
            
            # 清理数据
            numeric_columns = ['price', 'cost', 'current_stock', 'open_pos'] + week_columns
            for col in numeric_columns:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            
            print(f"数据清理完成，共 {len(df)} 条记录")
            print(f"周销售数据列: {week_columns}")
            
            # 连接到数据库
            if not self.connection or not self.connection.is_connected():
                self.connect()
            
            cursor = self.connection.cursor()
            
            # 清空现有数据（可选）
            tables = ['sales_history', 'inventory', 'products']
            for table in tables:
                try:
                    cursor.execute(f"DELETE FROM {table}")
                    print(f"已清空 {table} 表")
                except Exception as e:
                    print(f"清空 {table} 表时出错: {e}")
            
            # 插入产品数据
            products_inserted = 0
            product_mapping = {}  # 存储sku_code到product_id的映射
            
            for _, row in df.iterrows():
                try:
                    # 插入产品信息
                    insert_product_sql = """
                    INSERT INTO products (sku_code, title, category, vendor, price, cost)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE 
                    title = VALUES(title),
                    category = VALUES(category),
                    vendor = VALUES(vendor),
                    price = VALUES(price),
                    cost = VALUES(cost)
                    """
                    
                    cursor.execute(insert_product_sql, (
                        str(row['sku_code']) if pd.notna(row['sku_code']) else '',
                        str(row['title']) if pd.notna(row['title']) else '',
                        str(row['category']) if pd.notna(row['category']) else '',
                        str(row['vendor']) if pd.notna(row['vendor']) else '',
                        float(row['price']) if pd.notna(row['price']) else 0.0,
                        float(row['cost']) if pd.notna(row['cost']) else 0.0
                    ))
                    
                    # 获取产品ID
                    cursor.execute("SELECT LAST_INSERT_ID()")
                    last_id_result = cursor.fetchone()
                    
                    if last_id_result and last_id_result[0] != 0:
                        product_id = last_id_result[0]
                    else:
                        # 如果插入失败，尝试获取现有产品ID
                        cursor.execute("SELECT product_id FROM products WHERE sku_code = %s", (row['sku_code'],))
                        existing = cursor.fetchone()
                        product_id = existing[0] if existing else None
                    
                    if product_id:
                        product_mapping[row['sku_code']] = product_id
                        products_inserted += 1
                    
                    # 插入库存数据
                    if product_id:
                        insert_inventory_sql = """
                        INSERT INTO inventory (product_id, current_stock, open_pos)
                        VALUES (%s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                        current_stock = VALUES(current_stock),
                        open_pos = VALUES(open_pos),
                        last_updated = CURRENT_TIMESTAMP
                        """
                        
                        cursor.execute(insert_inventory_sql, (
                            product_id,
                            int(row['current_stock']) if pd.notna(row['current_stock']) else 0,
                            int(row['open_pos']) if pd.notna(row['open_pos']) else 0
                        ))
                        
                        # 插入销售历史数据
                        current_week = 15  # 假设当前是第15周
                        
                        # 周映射：week_minus_1对应第14周，week_minus_2对应第13周，等等
                        week_mapping = [
                            ('week_minus_1', current_week - 1),
                            ('week_minus_2', current_week - 2),
                            ('week_minus_3', current_week - 3),
                            ('week_minus_4', current_week - 4)
                        ]
                        
                        for week_col, week_number in week_mapping:
                            if week_col in df.columns and pd.notna(row[week_col]):
                                sales_qty = int(row[week_col])
                                if sales_qty > 0:
                                    # 计算销售日期（假设每周从周一开始）
                                    sale_date = datetime.now() - timedelta(weeks=(current_week - week_number))
                                    
                                    insert_sales_sql = """
                                    INSERT INTO sales_history (product_id, week_number, sales_quantity, sale_date)
                                    VALUES (%s, %s, %s, %s)
                                    """
                                    
                                    cursor.execute(insert_sales_sql, (
                                        product_id,
                                        week_number,
                                        sales_qty,
                                        sale_date.date()
                                    ))
                    
                except Exception as e:
                    print(f"处理产品 {row.get('sku_code', '未知')} 时出错: {e}")
                    continue
            
            self.connection.commit()
            cursor.close()
            
            print(f"\n数据导入完成!")
            print(f"[OK] 插入了 {products_inserted} 个产品")
            print(f"[OK] 库存数据已更新")
            print(f"[OK] 销售历史记录已插入")
            
            return True
            
        except Exception as e:
            print(f"导入Excel数据时出错: {e}")
            return False
    
    def calculate_weekly_forecast(self):
        """计算每周需求预测"""
        try:
            if not self.connection or not self.connection.is_connected():
                self.connect()
            
            cursor = self.connection.cursor()
            
            print("\n开始计算每周需求预测...")
            
            # 获取所有产品
            cursor.execute("""
                SELECT p.product_id, p.sku_code, p.title, p.category, p.vendor
                FROM products p
            """)
            products = cursor.fetchall()
            
            print(f"需要为 {len(products)} 个产品计算预测")
            
            # 清除旧的预测数据
            cursor.execute("DELETE FROM predictions WHERE forecast_period = 'week'")
            
            forecasts_created = 0
            
            for product in products:
                product_id, sku_code, title, category, vendor = product
                
                try:
                    # 获取销售历史数据
                    cursor.execute("""
                        SELECT week_number, sales_quantity
                        FROM sales_history
                        WHERE product_id = %s
                        ORDER BY week_number
                    """, (product_id,))
                    
                    sales_history = cursor.fetchall()
                    
                    if not sales_history:
                        continue
                    
                    # 提取销售数据
                    weeks = [row[0] for row in sales_history]
                    sales = [row[1] for row in sales_history]
                    
                    if len(sales) < 2:
                        continue
                    
                    # 计算方法1：简单移动平均（4周）
                    if len(sales) >= 4:
                        moving_avg = np.mean(sales[-4:])  # 最近4周的平均值
                    else:
                        moving_avg = np.mean(sales)
                    
                    # 计算方法2：指数加权移动平均
                    weights = np.exp(np.linspace(-1., 0., len(sales)))
                    weights /= weights.sum()
                    weighted_avg = np.dot(sales, weights)
                    
                    # 使用方法1和2的平均值作为预测
                    forecast_qty = int((moving_avg + weighted_avg) / 2)
                    
                    # 确保预测值至少为1（如果有销售历史）
                    if forecast_qty < 1 and sum(sales) > 0:
                        forecast_qty = 1
                    
                    # 计算预测置信度（基于数据点的数量）
                    confidence = min(0.95, 0.6 + (len(sales) * 0.1))
                    
                    # 计算未来12周的预测
                    today = datetime.now()
                    
                    for week_offset in range(1, 13):  # 未来12周
                        forecast_date = today + timedelta(weeks=week_offset)
                        
                        # 考虑轻微的季节性波动（±20%）
                        seasonal_factor = 1.0 + 0.1 * math.sin(2 * math.pi * week_offset / 52)
                        weekly_forecast = int(forecast_qty * seasonal_factor)
                        
                        # 插入预测数据
                        insert_prediction_sql = """
                        INSERT INTO predictions (product_id, forecast_date, forecast_period, predicted_quantity, confidence_level)
                        VALUES (%s, %s, %s, %s, %s)
                        """
                        
                        cursor.execute(insert_prediction_sql, (
                            product_id,
                            forecast_date.date(),
                            'week',
                            weekly_forecast,
                            confidence
                        ))
                    
                    forecasts_created += 1
                    
                    if forecasts_created % 50 == 0:
                        print(f"  已处理 {forecasts_created} 个产品...")
                    
                except Exception as e:
                    print(f"计算产品 {sku_code} 预测时出错: {e}")
                    continue
            
            self.connection.commit()
            cursor.close()
            
            print(f"\n每周需求预测计算完成!")
            print(f"[OK] 为 {forecasts_created} 个产品创建了预测")
            
            return True
            
        except Exception as e:
            print(f"计算每周预测时出错: {e}")
            return False
    
    def calculate_purchase_recommendations(self):
        """计算采购建议"""
        try:
            if not self.connection or not self.connection.is_connected():
                self.connect()
            
            cursor = self.connection.cursor()
            
            print("\n开始计算采购建议...")
            
            # 清除旧的采购建议
            cursor.execute("DELETE FROM purchase_recommendations")
            
            # 获取所有产品及其库存信息
            cursor.execute("""
                SELECT 
                    p.product_id,
                    p.sku_code,
                    p.title,
                    p.category,
                    p.vendor,
                    COALESCE(i.current_stock, 0) as current_stock,
                    COALESCE(i.open_pos, 0) as open_pos,
                    AVG(CASE WHEN sh.sales_quantity > 0 THEN sh.sales_quantity ELSE 0 END) as avg_weekly_sales,
                    STDDEV(CASE WHEN sh.sales_quantity > 0 THEN sh.sales_quantity ELSE 0 END) as sales_stddev
                FROM products p
                LEFT JOIN inventory i ON p.product_id = i.product_id
                LEFT JOIN sales_history sh ON p.product_id = sh.product_id
                GROUP BY p.product_id, p.sku_code, p.title, p.category, p.vendor, i.current_stock, i.open_pos
            """)
            
            products_data = cursor.fetchall()
            
            recommendations_created = 0
            
            for product_data in products_data:
                product_id, sku_code, title, category, vendor, current_stock, open_pos, avg_weekly_sales, sales_stddev = product_data
                
                try:
                    # 处理缺失值
                    avg_weekly_sales = avg_weekly_sales or 0
                    sales_stddev = sales_stddev or 0
                    
                    # 如果标准差为0但平均销售大于0，设置一个最小标准差
                    if avg_weekly_sales > 0 and sales_stddev == 0:
                        sales_stddev = float(avg_weekly_sales) * 0.3  # 假设30%的变异
                    
                    # 参数设置
                    lead_time_weeks = 1.0  # 交货周期（题目给定）
                    safety_stock_weeks = 0.5  # 安全库存周期（题目给定）
                    service_level_z = 1.65  # 95%服务水平对应的Z值
                    
                    # 计算安全库存
                    sales_stddev_float = float(sales_stddev)
                    avg_weekly_sales_float = float(avg_weekly_sales)
                    safety_stock = service_level_z * math.sqrt(lead_time_weeks * (sales_stddev_float ** 2))
                    safety_stock = int(max(safety_stock, avg_weekly_sales_float * safety_stock_weeks))
                    
                    # 计算再订货点
                    reorder_point = int(avg_weekly_sales_float * lead_time_weeks + safety_stock)
                    
                    # 计算建议采购量
                    if avg_weekly_sales > 0:
                        # 建议覆盖未来4周的需求
                        coverage_weeks = 4
                        target_inventory = int(avg_weekly_sales * (lead_time_weeks + coverage_weeks) + safety_stock)
                        recommended_qty = max(0, target_inventory - current_stock - open_pos)
                    else:
                        # 没有销售历史的产品，保守建议
                        recommended_qty = 0
                    
                    # 计算周覆盖率
                    if avg_weekly_sales > 0:
                        weeks_of_cover = current_stock / avg_weekly_sales
                    else:
                        weeks_of_cover = 999  # 无穷大
                    
                    # 只对需要采购的产品生成建议
                    if recommended_qty > 0 or weeks_of_cover < 2:
                        # 插入采购建议
                        insert_recommendation_sql = """
                        INSERT INTO purchase_recommendations 
                        (product_id, recommended_quantity, reorder_point, safety_stock, weeks_of_cover, calculation_date)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """
                        
                        cursor.execute(insert_recommendation_sql, (
                            product_id,
                            recommended_qty,
                            reorder_point,
                            safety_stock,
                            round(weeks_of_cover, 2),
                            datetime.now().date()
                        ))
                        
                        recommendations_created += 1
                    
                except Exception as e:
                    print(f"计算产品 {sku_code} 采购建议时出错: {e}")
                    continue
            
            self.connection.commit()
            cursor.close()
            
            print(f"\n采购建议计算完成!")
            print(f"[OK] 为 {recommendations_created} 个产品生成了采购建议")
            
            return True
            
        except Exception as e:
            print(f"计算采购建议时出错: {e}")
            return False
    
    def generate_forecast_report(self):
        """生成预测报告"""
        try:
            if not self.connection or not self.connection.is_connected():
                self.connect()
            
            cursor = self.connection.cursor()
            
            print("\n" + "="*80)
            print("备件需求预测报告")
            print("="*80)
            
            # 1. 总体统计
            cursor.execute("SELECT COUNT(*) FROM products")
            total_products = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM predictions WHERE forecast_period = 'week'")
            total_forecasts = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM purchase_recommendations WHERE recommended_quantity > 0")
            products_needing_purchase = cursor.fetchone()[0]
            
            cursor.execute("SELECT SUM(recommended_quantity) FROM purchase_recommendations")
            total_recommended_qty = cursor.fetchone()[0] or 0
            
            print(f"\n1. 总体统计:")
            print(f"   产品总数: {total_products}")
            print(f"   预测总数: {total_forecasts}")
            print(f"   需要采购的产品数: {products_needing_purchase}")
            print(f"   建议采购总量: {total_recommended_qty}")
            
            # 2. 按类别统计
            print(f"\n2. 按类别统计:")
            cursor.execute("""
                SELECT 
                    p.category,
                    COUNT(DISTINCT p.product_id) as product_count,
                    SUM(pr.recommended_quantity) as recommended_qty,
                    AVG(pr.weeks_of_cover) as avg_weeks_cover
                FROM products p
                LEFT JOIN purchase_recommendations pr ON p.product_id = pr.product_id
                GROUP BY p.category
                ORDER BY recommended_qty DESC
            """)
            
            categories = cursor.fetchall()
            
            print(f"   {'类别':<25} {'产品数':<10} {'建议采购量':<12} {'平均周覆盖率':<12}")
            print(f"   {'-'*25} {'-'*10} {'-'*12} {'-'*12}")
            
            for category in categories:
                category_name, product_count, recommended_qty, avg_cover = category
                recommended_qty = recommended_qty or 0
                avg_cover = round(avg_cover or 0, 1)
                print(f"   {str(category_name)[:24]:<25} {product_count:<10} {recommended_qty:<12} {avg_cover:<12}")
            
            # 3. 按供应商统计
            print(f"\n3. 按供应商统计:")
            cursor.execute("""
                SELECT 
                    p.vendor,
                    COUNT(DISTINCT p.product_id) as product_count,
                    SUM(pr.recommended_quantity) as recommended_qty
                FROM products p
                LEFT JOIN purchase_recommendations pr ON p.product_id = pr.product_id
                WHERE pr.recommended_quantity > 0
                GROUP BY p.vendor
                ORDER BY recommended_qty DESC
                LIMIT 10
            """)
            
            vendors = cursor.fetchall()
            
            print(f"   {'供应商':<30} {'产品数':<10} {'建议采购量':<12}")
            print(f"   {'-'*30} {'-'*10} {'-'*12}")
            
            for vendor in vendors:
                vendor_name, product_count, recommended_qty = vendor
                print(f"   {str(vendor_name)[:29]:<30} {product_count:<10} {recommended_qty:<12}")
            
            # 4. 关键产品建议
            print(f"\n4. 关键采购建议（前10个）:")
            cursor.execute("""
                SELECT 
                    p.sku_code,
                    p.title,
                    p.category,
                    pr.recommended_quantity,
                    pr.weeks_of_cover,
                    pr.reorder_point,
                    i.current_stock
                FROM purchase_recommendations pr
                JOIN products p ON pr.product_id = p.product_id
                JOIN inventory i ON p.product_id = i.product_id
                WHERE pr.recommended_quantity > 0
                ORDER BY pr.recommended_quantity DESC
                LIMIT 10
            """)
            
            top_recommendations = cursor.fetchall()
            
            print(f"   {'SKU':<15} {'类别':<15} {'当前库存':<10} {'建议采购':<10} {'周覆盖率':<10} {'再订货点':<10}")
            print(f"   {'-'*15} {'-'*15} {'-'*10} {'-'*10} {'-'*10} {'-'*10}")
            
            for rec in top_recommendations:
                sku, title, category, rec_qty, weeks_cover, reorder_point, current_stock = rec
                print(f"   {str(sku)[:14]:<15} {str(category)[:14]:<15} {current_stock:<10} {rec_qty:<10} {weeks_cover:<10.1f} {reorder_point:<10}")
            
            # 5. 库存风险分析
            print(f"\n5. 库存风险分析:")
            cursor.execute("""
                SELECT 
                    COUNT(CASE WHEN i.current_stock < 0 THEN 1 END) as negative_stock,
                    COUNT(CASE WHEN i.current_stock = 0 THEN 1 END) as zero_stock,
                    COUNT(CASE WHEN pr.weeks_of_cover < 1 THEN 1 END) as low_cover,
                    COUNT(CASE WHEN pr.weeks_of_cover > 12 THEN 1 END) as excess_stock
                FROM products p
                LEFT JOIN inventory i ON p.product_id = i.product_id
                LEFT JOIN purchase_recommendations pr ON p.product_id = pr.product_id
            """)
            
            risk_stats = cursor.fetchone()
            
            print(f"   负库存产品: {risk_stats[0]}")
            print(f"   零库存产品: {risk_stats[1]}")
            print(f"   周覆盖率<1的产品: {risk_stats[2]}")
            print(f"   周覆盖率>12的产品: {risk_stats[3]}")
            
            cursor.close()
            
            print("\n" + "="*80)
            print("报告生成完成!")
            print("="*80)
            
            return True
            
        except Exception as e:
            print(f"生成报告时出错: {e}")
            return False
    
    def save_report_to_file(self, output_file='forecast_report.txt'):
        """保存报告到文件"""
        import sys
        from io import StringIO
        
        # 重定向标准输出
        old_stdout = sys.stdout
        sys.stdout = StringIO()
        
        try:
            # 生成报告（输出会被捕获）
            self.generate_forecast_report()
            
            # 获取捕获的输出
            report_content = sys.stdout.getvalue()
            
            # 恢复标准输出
            sys.stdout = old_stdout
            
            # 保存到文件
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(report_content)
            
            print(f"[OK] 报告已保存到: {output_file}")
            return True
            
        except Exception as e:
            # 恢复标准输出
            sys.stdout = old_stdout
            print(f"保存报告时出错: {e}")
            return False
    
    def close(self):
        """关闭数据库连接"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("数据库连接已关闭")

def main():
    """主函数"""
    print("="*80)
    print("备件需求预测系统 v1.0")
    print("="*80)
    
    # 初始化预测系统
    system = PredictionSystem()
    
    try:
        # 1. 连接到数据库
        if not system.connect():
            return
        
        # 2. 导入Excel数据
        excel_path = 'd:/工作/立达信1/03_Excel_Test_Lenovo.xlsx'
        print(f"\n[步骤1] 导入Excel数据...")
        if not system.import_excel_data(excel_path):
            print("数据导入失败，尝试继续使用现有数据...")
        
        # 3. 计算每周预测
        print(f"\n[步骤2] 计算每周需求预测...")
        if not system.calculate_weekly_forecast():
            print("每周预测计算失败")
        
        # 4. 计算采购建议
        print(f"\n[步骤3] 计算采购建议...")
        if not system.calculate_purchase_recommendations():
            print("采购建议计算失败")
        
        # 5. 生成报告
        print(f"\n[步骤4] 生成预测报告...")
        system.generate_forecast_report()
        
        # 6. 保存报告到文件
        print(f"\n[步骤5] 保存报告到文件...")
        system.save_report_to_file('spare_parts_forecast_report.txt')
        
        print("\n" + "="*80)
        print("备件需求预测系统运行完成!")
        print("="*80)
        
    except Exception as e:
        print(f"系统运行过程中出错: {e}")
    finally:
        system.close()

if __name__ == "__main__":
    main()