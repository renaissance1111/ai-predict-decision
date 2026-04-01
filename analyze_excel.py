import pandas as pd
import openpyxl
import mysql.connector
from mysql.connector import Error
import warnings
warnings.filterwarnings('ignore')

def analyze_excel_structure():
    """分析Excel文件结构"""
    excel_path = 'd:/工作/立达信1/03_Excel_Test_Lenovo.xlsx'
    
    try:
        # 读取所有工作表名称
        xls = pd.ExcelFile(excel_path)
        print("Excel文件包含的工作表:")
        for i, sheet in enumerate(xls.sheet_names, 1):
            print(f"{i}. {sheet}")
        
        # 详细分析Exc 6 DATA工作表
        print("\n" + "="*80)
        print("分析 Exc 6 DATA 工作表:")
        
        # 读取Exc 6 DATA工作表
        df_data = pd.read_excel(excel_path, sheet_name='Exc 6 DATA')
        
        print(f"数据形状: {df_data.shape}")
        print(f"行数: {df_data.shape[0]}, 列数: {df_data.shape[1]}")
        
        print("\n列名和数据类型:")
        for col in df_data.columns:
            print(f"  {col}: {df_data[col].dtype}")
        
        print("\n前5行数据:")
        print(df_data.head().to_string())
        
        print("\n统计信息:")
        print(df_data.describe().to_string())
        
        # 检查数据质量
        print("\n缺失值检查:")
        missing_values = df_data.isnull().sum()
        for col, missing in missing_values.items():
            if missing > 0:
                print(f"  {col}: {missing} 个缺失值")
        
        # 检查销售数据列
        sales_columns = [col for col in df_data.columns if 'week' in str(col).lower()]
        print(f"\n销售数据列: {sales_columns}")
        
        # 检查库存相关列
        inventory_columns = [col for col in df_data.columns if 'stock' in str(col).lower() or 'inventory' in str(col).lower()]
        print(f"库存相关列: {inventory_columns}")
        
        return df_data
        
    except Exception as e:
        print(f"读取Excel文件时出错: {e}")
        return None

def connect_to_mysql():
    """连接到MySQL数据库"""
    try:
        connection = mysql.connector.connect(
            host='localhost',
            port=3306,
            user='root',
            password='ld3125@&'
        )
        
        if connection.is_connected():
            print("成功连接到MySQL数据库")
            db_info = connection.get_server_info()
            print(f"MySQL服务器版本: {db_info}")
            
            cursor = connection.cursor()
            cursor.execute("SHOW DATABASES")
            databases = cursor.fetchall()
            print("现有数据库:")
            for db in databases:
                print(f"  - {db[0]}")
            
            return connection
        else:
            print("连接失败")
            return None
            
    except Error as e:
        print(f"连接MySQL数据库时出错: {e}")
        return None

if __name__ == "__main__":
    print("开始分析Excel文件和数据库连接...")
    
    # 1. 分析Excel结构
    df_data = analyze_excel_structure()
    
    # 2. 连接MySQL数据库
    connection = connect_to_mysql()
    
    if connection:
        connection.close()
        print("\n数据库连接已关闭")