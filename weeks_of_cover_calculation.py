import pandas as pd
import numpy as np
import math
from datetime import datetime, timedelta

def calculate_weeks_of_cover():
    """计算每个SKU的周覆盖率（weeks-of-cover）"""
    
    try:
        excel_path = 'd:/工作/立达信1/03_Excel_Test_Lenovo.xlsx'
        print(f"正在读取Excel文件: {excel_path}")
        
        # 读取Excel文件
        df = pd.read_excel(excel_path, sheet_name='Exc 6 DATA')
        
        print(f"加载了 {len(df)} 行数据")
        
        # 清理和重命名列
        df.columns = [str(col).strip().replace('\n', ' ').replace('  ', ' ') for col in df.columns]
        
        print("\n原始列名:")
        for i, col in enumerate(df.columns, 1):
            print(f"  {i}. {col}")
        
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
        week_column_mapping = {}
        for col in df.columns:
            if 'week' in str(col).lower():
                # 标准化周列名
                if 'week -1' in str(col):
                    column_mapping[col] = 'week_minus_1'
                    week_column_mapping[col] = 'week_minus_1'
                    week_columns.append('week_minus_1')
                elif 'week -2' in str(col):
                    column_mapping[col] = 'week_minus_2'
                    week_column_mapping[col] = 'week_minus_2'
                    week_columns.append('week_minus_2')
                elif 'week-3' in str(col):
                    column_mapping[col] = 'week_minus_3'
                    week_column_mapping[col] = 'week_minus_3'
                    week_columns.append('week_minus_3')
                elif 'week-4' in str(col):
                    column_mapping[col] = 'week_minus_4'
                    week_column_mapping[col] = 'week_minus_4'
                    week_columns.append('week_minus_4')
        
        df.rename(columns=column_mapping, inplace=True)
        
        print(f"\n处理后的列名:")
        for i, col in enumerate(df.columns, 1):
            print(f"  {i}. {col}")
        
        # 清理数据
        numeric_columns = ['current_stock', 'open_pos'] + week_columns
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        
        print(f"\n周销售数据列: {week_columns}")
        
        # 计算每个SKU的周覆盖率
        results = []
        
        for _, row in df.iterrows():
            try:
                sku = row['sku_code']
                current_stock = row['current_stock']
                
                # 根据问题描述：基于上周销售量（week -1）
                # 当前是第15周，所以上周是第14周，对应week -1列
                if 'week_minus_1' in df.columns:
                    last_week_sales = row['week_minus_1']
                elif week_columns:  # 如果有其他周列，使用最后一个
                    last_week_sales = row[week_columns[-1]] if week_columns else 0
                else:
                    last_week_sales = 0
                
                # 如果上周销售为0，周覆盖率为无穷大（用999表示）
                if last_week_sales > 0:
                    weeks_of_cover = current_stock / last_week_sales
                else:
                    weeks_of_cover = 999  # 无穷大
                
                results.append({
                    'SKU': sku,
                    'Current Stock': current_stock,
                    'Last Week Sales (week -1)': last_week_sales,
                    'Weeks of Cover': round(weeks_of_cover, 2)
                })
                
            except Exception as e:
                print(f"计算SKU {row.get('sku_code', '未知')} 时出错: {e}")
                continue
        
        # 创建结果DataFrame
        results_df = pd.DataFrame(results)
        
        print("\n" + "="*80)
        print("SKU周覆盖率计算结果")
        print("="*80)
        
        # 总体统计
        print(f"\n总体统计:")
        print(f"  总SKU数量: {len(results_df)}")
        print(f"  有上周销售记录的SKU: {len(results_df[results_df['Last Week Sales (week -1)'] > 0])}")
        print(f"  周覆盖率<1的SKU: {len(results_df[results_df['Weeks of Cover'] < 1])}")
        print(f"  周覆盖率<2的SKU: {len(results_df[results_df['Weeks of Cover'] < 2])}")
        print(f"  周覆盖率>12的SKU: {len(results_df[results_df['Weeks of Cover'] > 12])}")
        
        # 显示前20个结果
        print(f"\n前20个SKU的周覆盖率:")
        print(results_df.head(20).to_string(index=False))
        
        # 按周覆盖率排序
        print(f"\n周覆盖率最低的10个SKU（库存风险最高）:")
        low_cover_df = results_df[results_df['Weeks of Cover'] < 999].copy()
        if len(low_cover_df) > 0:
            low_cover_df = low_cover_df.sort_values('Weeks of Cover').head(10)
            print(low_cover_df.to_string(index=False))
        else:
            print("  无有效上周销售数据")
        
        # 按周覆盖率排序（最高）
        print(f"\n周覆盖率最高的10个SKU（库存充足）:")
        high_cover_df = results_df[results_df['Weeks of Cover'] < 999].copy()
        if len(high_cover_df) > 0:
            high_cover_df = high_cover_df.sort_values('Weeks of Cover', ascending=False).head(10)
            print(high_cover_df.to_string(index=False))
        else:
            print("  无有效上周销售数据")
        
        # 保存结果到文件
        output_file = 'sku_weeks_of_cover_report.csv'
        results_df.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"\n结果已保存到: {output_file}")
        
        # 生成详细报告
        generate_detailed_report(results_df)
        
        return True
        
    except Exception as e:
        print(f"计算周覆盖率时出错: {e}")
        import traceback
        traceback.print_exc()
        return False

def generate_detailed_report(results_df):
    """生成详细报告"""
    
    print("\n" + "="*80)
    print("详细周覆盖率分析报告")
    print("="*80)
    
    # 分类统计
    categories = [
        ('紧急库存 (<1周)', results_df['Weeks of Cover'] < 1),
        ('低库存 (1-2周)', (results_df['Weeks of Cover'] >= 1) & (results_df['Weeks of Cover'] < 2)),
        ('适中库存 (2-4周)', (results_df['Weeks of Cover'] >= 2) & (results_df['Weeks of Cover'] < 4)),
        ('充足库存 (4-8周)', (results_df['Weeks of Cover'] >= 4) & (results_df['Weeks of Cover'] < 8)),
        ('过量库存 (8-12周)', (results_df['Weeks of Cover'] >= 8) & (results_df['Weeks of Cover'] < 12)),
        ('过剩库存 (>12周)', results_df['Weeks of Cover'] >= 12),
        ('无销售数据', results_df['Weeks of Cover'] == 999),
    ]
    
    print("\n库存状况分类:")
    for category_name, condition in categories:
        count = len(results_df[condition])
        percentage = (count / len(results_df)) * 100
        print(f"  {category_name}: {count}个SKU ({percentage:.1f}%)")
    
    # 计算平均周覆盖率（排除无销售数据）
    valid_cover = results_df[results_df['Weeks of Cover'] < 999]['Weeks of Cover']
    if len(valid_cover) > 0:
        avg_cover = valid_cover.mean()
        median_cover = valid_cover.median()
        min_cover = valid_cover.min()
        max_cover = valid_cover.max()
        
        print(f"\n周覆盖率统计（排除无销售数据）:")
        print(f"  平均周覆盖率: {avg_cover:.2f}周")
        print(f"  中位数周覆盖率: {median_cover:.2f}周")
        print(f"  最小周覆盖率: {min_cover:.2f}周")
        print(f"  最大周覆盖率: {max_cover:.2f}周")
    
    # 库存风险分析
    high_risk = results_df[results_df['Weeks of Cover'] < 1]
    medium_risk = results_df[(results_df['Weeks of Cover'] >= 1) & (results_df['Weeks of Cover'] < 2)]
    
    print(f"\n库存风险分析:")
    print(f"  高风险库存（<1周）: {len(high_risk)}个SKU")
    print(f"  中风险库存（1-2周）: {len(medium_risk)}个SKU")
    
    if len(high_risk) > 0:
        print(f"\n高风险SKU列表:")
        print(high_risk[['SKU', 'Current Stock', 'Last Week Sales (week -1)', 'Weeks of Cover']].to_string(index=False))
    
    # 生成采购建议
    print(f"\n" + "-"*60)
    print("采购建议摘要")
    print("-"*60)
    
    for _, row in results_df.iterrows():
        if row['Weeks of Cover'] < 1:
            print(f"SKU {row['SKU']}: 紧急！周覆盖率仅{row['Weeks of Cover']:.1f}周，建议立即采购。")
        elif row['Weeks of Cover'] < 2:
            print(f"SKU {row['SKU']}: 警告！周覆盖率{row['Weeks of Cover']:.1f}周，建议本周内采购。")
        elif row['Weeks of Cover'] > 12:
            print(f"SKU {row['SKU']}: 注意！周覆盖率{row['Weeks of Cover']:.1f}周，库存过剩，建议暂停采购。")

def main():
    """主函数"""
    print("="*80)
    print("SKU周覆盖率计算系统 (问题6.6)")
    print("="*80)
    print("问题: Calculate the weeks-of-cover* on an SKU basis,")
    print("      based on actual inventory and units sold in the last week.")
    print("      当前是第15周，使用week -1（第14周）的销售数据")
    print("="*80)
    
    calculate_weeks_of_cover()
    
    print("\n" + "="*80)
    print("周覆盖率计算完成!")
    print("="*80)

if __name__ == "__main__":
    main()