import mysql.connector
from mysql.connector import Error
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class DatabaseManager:
    def __init__(self, host='localhost', port=3306, user='root', password='ld3125@&'):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database_name = 'spare_parts_forecast'
        self.connection = None
        
    def connect(self):
        """连接到MySQL服务器"""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password
            )
            
            if self.connection.is_connected():
                print(f"成功连接到MySQL服务器 {self.host}:{self.port}")
                return True
            else:
                print("连接失败")
                return False
                
        except Error as e:
            print(f"连接MySQL数据库时出错: {e}")
            return False
    
    def create_database(self):
        """创建数据库"""
        if not self.connection:
            print("未连接到数据库")
            return False
            
        cursor = self.connection.cursor()
        
        try:
            # 创建数据库
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.database_name}")
            print(f"数据库 '{self.database_name}' 创建成功或已存在")
            
            # 使用数据库
            cursor.execute(f"USE {self.database_name}")
            print(f"正在使用数据库 '{self.database_name}'")
            
            return True
            
        except Error as e:
            print(f"创建数据库时出错: {e}")
            return False
        finally:
            cursor.close()
    
    def create_tables(self):
        """创建所有需要的表"""
        if not self.connection:
            print("未连接到数据库")
            return False
            
        cursor = self.connection.cursor()
        
        try:
            # 使用数据库
            cursor.execute(f"USE {self.database_name}")
            
            # 1. 创建products表
            products_table_sql = """
            CREATE TABLE IF NOT EXISTS products (
                product_id INT AUTO_INCREMENT PRIMARY KEY,
                sku_code VARCHAR(50) UNIQUE NOT NULL,
                title VARCHAR(500),
                category VARCHAR(100),
                vendor VARCHAR(200),
                price DECIMAL(10, 2),
                cost DECIMAL(10, 2),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
            cursor.execute(products_table_sql)
            print("[OK] products表创建成功")
            
            # 2. 创建inventory表
            inventory_table_sql = """
            CREATE TABLE IF NOT EXISTS inventory (
                inventory_id INT AUTO_INCREMENT PRIMARY KEY,
                product_id INT NOT NULL,
                current_stock INT,
                open_pos INT,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
            )
            """
            cursor.execute(inventory_table_sql)
            print("[OK] inventory表创建成功")
            
            # 3. 创建sales_history表
            sales_history_table_sql = """
            CREATE TABLE IF NOT EXISTS sales_history (
                sale_id INT AUTO_INCREMENT PRIMARY KEY,
                product_id INT NOT NULL,
                week_number INT,
                sales_quantity INT,
                sale_date DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
            )
            """
            cursor.execute(sales_history_table_sql)
            print("[OK] sales_history表创建成功")
            
            # 4. 创建predictions表
            predictions_table_sql = """
            CREATE TABLE IF NOT EXISTS predictions (
                prediction_id INT AUTO_INCREMENT PRIMARY KEY,
                product_id INT NOT NULL,
                forecast_date DATE,
                forecast_period VARCHAR(20), -- 'week' or 'month'
                predicted_quantity INT,
                confidence_level DECIMAL(5, 2),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
            )
            """
            cursor.execute(predictions_table_sql)
            print("[OK] predictions表创建成功")
            
            # 5. 创建purchase_recommendations表
            purchase_recommendations_table_sql = """
            CREATE TABLE IF NOT EXISTS purchase_recommendations (
                recommendation_id INT AUTO_INCREMENT PRIMARY KEY,
                product_id INT NOT NULL,
                recommended_quantity INT,
                reorder_point INT,
                safety_stock INT,
                weeks_of_cover DECIMAL(10, 2),
                calculation_date DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
            )
            """
            cursor.execute(purchase_recommendations_table_sql)
            print("[OK] purchase_recommendations表创建成功")
            
            self.connection.commit()
            print("\n所有表创建成功!")
            
            return True
            
        except Error as e:
            print(f"创建表时出错: {e}")
            self.connection.rollback()
            return False
        finally:
            cursor.close()
    
    def load_excel_data(self, excel_path):
        """从Excel文件加载数据到数据库"""
        try:
            # 读取Excel文件
            print(f"正在读取Excel文件: {excel_path}")
            df = pd.read_excel(excel_path, sheet_name='Exc 6 DATA')
            
            # 清理列名
            df.columns = [col.strip().replace('\n', ' ').replace('  ', ' ') for col in df.columns]
            print(f"加载了 {len(df)} 行数据")
            
            # 显示数据概览
            print("\n数据列名:")
            for i, col in enumerate(df.columns, 1):
                print(f"  {i}. {col}")
            
            # 重命名列以便使用
            column_mapping = {
                'SKU': 'sku_code',
                'Vendor': 'vendor',
                'Category': 'category',
                'Title': 'title',
                'Price': 'price',
                'Cost': 'cost',
                'Current Stock': 'current_stock',
                'Open PO\'s': 'open_pos',
                'week -1': 'week_minus_1',
                'week -2': 'week_minus_2',
                'week-3': 'week_minus_3',
                'week-4': 'week_minus_4'
            }
            
            df.rename(columns=column_mapping, inplace=True)
            
            # 清理数据
            df['price'] = pd.to_numeric(df['price'], errors='coerce')
            df['cost'] = pd.to_numeric(df['cost'], errors='coerce')
            df['current_stock'] = pd.to_numeric(df['current_stock'], errors='coerce').fillna(0).astype(int)
            df['open_pos'] = pd.to_numeric(df['open_pos'], errors='coerce').fillna(0).astype(int)
            
            # 处理销售数据列
            for week_col in ['week_minus_1', 'week_minus_2', 'week_minus_3', 'week_minus_4']:
                df[week_col] = pd.to_numeric(df[week_col], errors='coerce').fillna(0).astype(int)
            
            print(f"\n数据清理完成，共 {len(df)} 条记录")
            
            # 插入数据到数据库
            cursor = self.connection.cursor()
            cursor.execute(f"USE {self.database_name}")
            
            # 插入产品数据
            products_inserted = 0
            for _, row in df.iterrows():
                try:
                    # 检查产品是否已存在
                    cursor.execute("SELECT product_id FROM products WHERE sku_code = %s", (row['sku_code'],))
                    existing_product = cursor.fetchone()
                    
                    if existing_product:
                        product_id = existing_product[0]
                        print(f"产品 {row['sku_code']} 已存在，跳过插入")
                    else:
                        # 插入新产品
                        insert_product_sql = """
                        INSERT INTO products (sku_code, title, category, vendor, price, cost)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """
                        cursor.execute(insert_product_sql, (
                            row['sku_code'],
                            row['title'],
                            row['category'],
                            row['vendor'],
                            float(row['price']) if not pd.isna(row['price']) else 0.0,
                            float(row['cost']) if not pd.isna(row['cost']) else 0.0
                        ))
                        product_id = cursor.lastrowid
                        products_inserted += 1
                    
                    # 插入库存数据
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
                        int(row['current_stock']),
                        int(row['open_pos'])
                    ))
                    
                    # 插入销售历史数据
                    # 假设当前是第15周（根据题目信息）
                    current_week = 15
                    
                    # 插入最近4周的销售数据
                    week_mapping = [
                        ('week_minus_1', current_week - 1),
                        ('week_minus_2', current_week - 2),
                        ('week_minus_3', current_week - 3),
                        ('week_minus_4', current_week - 4)
                    ]
                    
                    for week_col, week_number in week_mapping:
                        if week_col in df.columns:
                            sales_qty = int(row[week_col])
                            if sales_qty > 0:  # 只插入有销售记录的数据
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
                    print(f"插入产品 {row['sku_code']} 时出错: {e}")
                    continue
            
            self.connection.commit()
            cursor.close()
            
            print(f"\n数据导入完成!")
            print(f"[OK] 插入了 {products_inserted} 个新产品")
            print(f"[OK] 更新了库存数据")
            print(f"[OK] 插入了销售历史记录")
            
            return True
            
        except Exception as e:
            print(f"加载Excel数据时出错: {e}")
            return False
    
    def verify_data(self):
        """验证数据库中的数据"""
        cursor = self.connection.cursor()
        
        try:
            cursor.execute(f"USE {self.database_name}")
            
            print("\n数据库数据验证:")
            print("=" * 50)
            
            # 统计各表记录数
            tables = ['products', 'inventory', 'sales_history', 'predictions', 'purchase_recommendations']
            for table in tables:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count = cursor.fetchone()[0]
                print(f"{table}: {count} 条记录")
            
            # 查看产品示例
            print("\n产品示例 (前5个):")
            cursor.execute("SELECT sku_code, title, category, vendor FROM products LIMIT 5")
            products = cursor.fetchall()
            for product in products:
                print(f"  - {product[0]}: {product[1][:50]}... ({product[2]}, {product[3]})")
            
            # 统计销售数据
            print("\n销售历史统计:")
            cursor.execute("SELECT COUNT(*) as total_records, SUM(sales_quantity) as total_sales FROM sales_history")
            sales_stats = cursor.fetchone()
            print(f"  总销售记录: {sales_stats[0]}")
            print(f"  总销售数量: {sales_stats[1]}")
            
            # 库存统计
            print("\n库存统计:")
            cursor.execute("SELECT SUM(current_stock) as total_stock, SUM(open_pos) as total_open_pos FROM inventory")
            inventory_stats = cursor.fetchone()
            print(f"  总当前库存: {inventory_stats[0]}")
            print(f"  总待采购订单: {inventory_stats[1]}")
            
            return True
            
        except Error as e:
            print(f"验证数据时出错: {e}")
            return False
        finally:
            cursor.close()
    
    def close(self):
        """关闭数据库连接"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("数据库连接已关闭")

def main():
    """主函数"""
    print("=" * 60)
    print("备件需求预测系统 - 数据库初始化")
    print("=" * 60)
    
    # 初始化数据库管理器
    db_manager = DatabaseManager()
    
    try:
        # 1. 连接到MySQL
        if not db_manager.connect():
            return
        
        # 2. 创建数据库
        if not db_manager.create_database():
            return
        
        # 3. 创建表
        if not db_manager.create_tables():
            return
        
        # 4. 加载Excel数据
        excel_path = 'd:/工作/立达信1/03_Excel_Test_Lenovo.xlsx'
        if not db_manager.load_excel_data(excel_path):
            return
        
        # 5. 验证数据
        db_manager.verify_data()
        
        print("\n" + "=" * 60)
        print("数据库初始化完成！")
        print("=" * 60)
        
    except Exception as e:
        print(f"执行过程中出错: {e}")
    finally:
        db_manager.close()

if __name__ == "__main__":
    main()