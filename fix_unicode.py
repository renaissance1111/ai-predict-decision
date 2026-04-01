import re

def fix_unicode_in_file(file_path):
    """修复文件中的Unicode字符"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 替换所有特殊字符
        replacements = {
            '✓': '[OK]',
            '✔': '[OK]',
            '✅': '[OK]',
            '✗': '[FAIL]',
            '✘': '[FAIL]',
            '❌': '[FAIL]'
        }
        
        fixed_content = content
        for old, new in replacements.items():
            fixed_content = fixed_content.replace(old, new)
        
        # 保存修复后的文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(fixed_content)
        
        print(f"已修复文件: {file_path}")
        print(f"替换了 {content.count('✓')} 个✓字符")
        print(f"替换了 {content.count('✔')} 个✔字符")
        print(f"替换了 {content.count('✅')} 个✅字符")
        
        return True
        
    except Exception as e:
        print(f"修复文件时出错: {e}")
        return False

def create_safe_database_script():
    """创建一个安全的数据库脚本，避免Unicode问题"""
    safe_script = '''import mysql.connector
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
            print("\\n所有表创建成功!")
            
            return True
            
        except Error as e:
            print(f"创建表时出错: {e}")
            self.connection.rollback()
            return False
        finally:
            cursor.close()
    
    def simple_data_load(self):
        """简化的数据加载方法，避免复杂处理"""
        try:
            print("\\n使用简化的数据加载方法...")
            cursor = self.connection.cursor()
            cursor.execute(f"USE {self.database_name}")
            
            # 这里可以添加简化的数据插入逻辑
            print("数据加载将在下一版本中实现")
            
            cursor.close()
            return True
            
        except Exception as e:
            print(f"简化数据加载时出错: {e}")
            return False
    
    def verify_tables(self):
        """验证表是否创建成功"""
        cursor = self.connection.cursor()
        
        try:
            cursor.execute(f"USE {self.database_name}")
            
            print("\\n数据库表验证:")
            print("=" * 50)
            
            # 检查表是否存在
            tables = ['products', 'inventory', 'sales_history', 'predictions', 'purchase_recommendations']
            for table in tables:
                cursor.execute(f"SHOW TABLES LIKE '{table}'")
                result = cursor.fetchone()
                if result:
                    print(f"[OK] {table}表存在")
                else:
                    print(f"[FAIL] {table}表不存在")
            
            return True
            
        except Error as e:
            print(f"验证表时出错: {e}")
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
    print("备件需求预测系统 - 数据库初始化 (安全版)")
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
        
        # 4. 验证表
        db_manager.verify_tables()
        
        print("\\n" + "=" * 60)
        print("数据库初始化完成!")
        print("下一步: 开发预测模型")
        print("=" * 60)
        
    except Exception as e:
        print(f"执行过程中出错: {e}")
    finally:
        db_manager.close()

if __name__ == "__main__":
    main()'''
    
    with open('create_database_safe.py', 'w', encoding='utf-8') as f:
        f.write(safe_script)
    
    print("已创建安全的数据库脚本: create_database_safe.py")
    return True

if __name__ == "__main__":
    # 1. 修复现有文件
    fix_unicode_in_file('create_database.py')
    
    # 2. 创建安全的数据库脚本
    create_safe_database_script()