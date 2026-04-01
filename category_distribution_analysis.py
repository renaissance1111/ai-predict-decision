import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
from scipy.stats import shapiro, probplot
import warnings
warnings.filterwarnings('ignore')

def load_and_clean_data():
    """加载并清洗Excel数据"""
    excel_path = 'd:/工作/立达信1/lidaxin_Project/03_Excel_Test_Lenovo.xlsx'
    
    try:
        # 读取Excel文件
        df = pd.read_excel(excel_path, sheet_name='Exc 6 DATA')
        print(f"数据加载成功: {df.shape[0]}行, {df.shape[1]}列")
        
        # 显示列名
        print("\n所有列名:")
        for i, col in enumerate(df.columns, 1):
            print(f"{i:2d}. {col}")
        
        # 查找Category列
        category_col = None
        for col in df.columns:
            if 'category' in str(col).lower():
                category_col = col
                break
        
        if category_col is None:
            # 尝试其他可能的列名
            possible_names = ['Category', 'CATEGORY', '品类', '产品类别']
            for name in possible_names:
                if name in df.columns:
                    category_col = name
                    break
        
        if category_col is None:
            # 如果还是找不到，使用第一个可能是分类的列
            for col in df.columns:
                if df[col].dtype == 'object' and len(df[col].unique()) < 100:
                    category_col = col
                    break
        
        # 查找最近一周销量列
        sales_col = None
        for col in df.columns:
            col_str = str(col).lower()
            if 'week' in col_str and ('-1' in col_str or 'week -1' in col_str):
                sales_col = col
                break
        
        if sales_col is None:
            # 尝试其他可能的列名
            possible_sales_names = ['week-1', 'week -1', 'week-1销量', '最近一周销量', '销量']
            for name in possible_sales_names:
                if name in df.columns:
                    sales_col = name
                    break
        
        print(f"\n使用品类列: {category_col}")
        print(f"使用销量列: {sales_col}")
        
        # 清洗数据
        df_clean = df.copy()
        
        # 重命名列以便使用
        df_clean = df_clean.rename(columns={category_col: 'Category', sales_col: 'Sales'})
        
        # 确保销量列是数值类型
        df_clean['Sales'] = pd.to_numeric(df_clean['Sales'], errors='coerce')
        
        # 删除销量为空的记录
        original_rows = len(df_clean)
        df_clean = df_clean.dropna(subset=['Sales'])
        cleaned_rows = len(df_clean)
        print(f"\n数据清洗: 删除了 {original_rows - cleaned_rows} 个缺失值行")
        
        # 如果Category有空值，填充为'Unknown'
        df_clean['Category'] = df_clean['Category'].fillna('Unknown')
        
        # 显示品类统计
        print(f"\n品类数量: {df_clean['Category'].nunique()}")
        print("每个品类的样本量:")
        category_counts = df_clean['Category'].value_counts()
        for category, count in category_counts.items():
            print(f"  {category}: {count}个样本")
        
        return df_clean
        
    except Exception as e:
        print(f"加载数据时出错: {e}")
        return None

def analyze_category_distribution(df):
    """分析每个品类的分布特征"""
    if df is None:
        return []
    
    # 按品类分组
    categories = df['Category'].unique()
    results = []
    
    print("\n" + "="*80)
    print("开始品类分布分析")
    print("="*80)
    
    for category in categories:
        category_data = df[df['Category'] == category]['Sales'].dropna()
        n = len(category_data)
        
        print(f"\n分析品类: {category}")
        print(f"样本量: {n}")
        
        if n == 0:
            print("  样本量为0，跳过")
            continue
        
        # 计算统计量
        mean = np.mean(category_data)
        std = np.std(category_data)
        
        print(f"均值: {mean:.2f}")
        print(f"标准差: {std:.2f}")
        
        # 进行正态性检验（仅当样本量≥3时）
        p_value = None
        conclusion = ""
        
        if n >= 3:
            try:
                # Shapiro-Wilk检验
                _, p_value = shapiro(category_data)
                print(f"Shapiro-Wilk p值: {p_value:.4f}")
                
                # 判断结论
                if p_value > 0.05:
                    conclusion = "近似正态"
                else:
                    # 检查偏态方向
                    skewness = stats.skew(category_data)
                    if skewness > 0:
                        conclusion = "右偏态"
                    else:
                        conclusion = "左偏态"
            except Exception as e:
                print(f"正态性检验出错: {e}")
                p_value = None
                conclusion = "检验失败"
        else:
            print("样本量 < 3，跳过正态性检验")
            conclusion = "样本量不足"
        
        # 推荐预测方法
        recommendation = recommend_prediction_method(n, mean, std, p_value, conclusion)
        
        # 存储结果
        results.append({
            'Category': category,
            '样本量': n,
            '均值': round(mean, 2),
            '标准差': round(std, 2),
            'p值': round(p_value, 4) if p_value is not None else None,
            '结论': conclusion,
            '推荐方法': recommendation
        })
    
    return results

def recommend_prediction_method(n, mean, std, p_value, conclusion):
    """根据分布特征推荐预测方法"""
    if n < 3:
        return "SMA/EWMA (样本量不足)"
    
    if conclusion == "近似正态":
        return "移动平均 / ARIMA"
    elif conclusion == "右偏态":
        return "对数变换 + 移动平均 或 分位数回归"
    elif conclusion == "左偏态":
        return "移动平均 或 Box-Cox变换"
    else:
        # 其他情况
        if mean < 5:  # 小销量
            return "SMA 或 泊松回归"
        else:
            return "移动平均 / 指数平滑"

def create_visualizations_english(df, results):
    """Create visualizations with English labels (to avoid Chinese encoding issues)"""
    if df is None or len(results) == 0:
        return
    
    # Set font to avoid encoding issues
    plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans', 'Liberation Sans']
    plt.rcParams['axes.unicode_minus'] = False
    
    # Determine subplot layout
    n_categories = len(results)
    n_rows = (n_categories + 1) // 2  # 2 categories per row
    fig_width = 16
    fig_height = 5 * n_rows
    
    fig, axes = plt.subplots(n_rows, 2, figsize=(fig_width, fig_height))
    axes = axes.flatten() if n_rows > 1 else [axes]
    
    # Create charts for each category
    for idx, result in enumerate(results):
        if idx >= len(axes):
            break
            
        category = result['Category']
        category_data = df[df['Category'] == category]['Sales'].dropna()
        n = len(category_data)
        
        ax1 = axes[idx]
        
        # Histogram + KDE
        ax1.hist(category_data, bins=min(20, max(5, n//5)), density=True, alpha=0.7, color='skyblue', edgecolor='black')
        
        # Add KDE curve
        if n >= 2:
            from scipy.stats import gaussian_kde
            try:
                kde = gaussian_kde(category_data)
                x_range = np.linspace(min(category_data), max(category_data), 100)
                ax1.plot(x_range, kde(x_range), 'r-', linewidth=2)
            except:
                pass
        
        # Add normal distribution curve for comparison
        if n >= 2 and result['均值'] is not None and result['标准差'] is not None:
            try:
                x_norm = np.linspace(min(category_data), max(category_data), 100)
                y_norm = stats.norm.pdf(x_norm, result['均值'], result['标准差'])
                ax1.plot(x_norm, y_norm, 'g--', linewidth=2, alpha=0.7)
            except:
                pass
        
        ax1.set_title(f'{category}\nSample Size: {n}, Mean: {result["均值"]:.2f}, Std Dev: {result["标准差"]:.2f}')
        ax1.set_xlabel('Sales')
        ax1.set_ylabel('Density')
        ax1.grid(True, alpha=0.3)
        
        # Add legend
        handles = [plt.Rectangle((0,0),1,1, fc='skyblue', alpha=0.7, edgecolor='black'),
                  plt.Line2D([0], [0], color='r', linewidth=2),
                  plt.Line2D([0], [0], color='g', linestyle='--', linewidth=2, alpha=0.7)]
        labels = ['Histogram', 'KDE Density Curve', 'Normal Distribution']
        ax1.legend(handles, labels)
    
    # Hide extra subplots
    for idx in range(len(results), len(axes)):
        axes[idx].set_visible(False)
    
    plt.suptitle('Sales Distribution by Category (Histogram + KDE)', fontsize=16, y=0.98)
    plt.tight_layout()
    plt.savefig('category_distribution_histograms_en.png', dpi=300, bbox_inches='tight')
    print(f"\nHistogram saved as: category_distribution_histograms_en.png")
    
    # Create Q-Q plots
    fig2, axes2 = plt.subplots(n_rows, 2, figsize=(fig_width, fig_height))
    axes2 = axes2.flatten() if n_rows > 1 else [axes2]
    
    for idx, result in enumerate(results):
        if idx >= len(axes2):
            break
            
        category = result['Category']
        category_data = df[df['Category'] == category]['Sales'].dropna()
        n = len(category_data)
        
        ax2 = axes2[idx]
        
        # Q-Q plot
        if n >= 2:
            try:
                probplot(category_data, dist="norm", plot=ax2)
                ax2.get_lines()[0].set_marker('o')
                ax2.get_lines()[0].set_markersize(4)
                ax2.get_lines()[0].set_markerfacecolor('blue')
                ax2.get_lines()[0].set_markeredgecolor('blue')
                ax2.get_lines()[0].set_alpha(0.6)
                
                # Add reference line
                ax2.get_lines()[1].set_color('red')
                ax2.get_lines()[1].set_linewidth(2)
            except Exception as e:
                print(f"Error creating Q-Q plot for {category}: {e}")
                ax2.text(0.5, 0.5, f"Q-Q plot failed\nn={n}", 
                        ha='center', va='center', transform=ax2.transAxes)
                ax2.set_xlabel('Theoretical Quantiles')
                ax2.set_ylabel('Sample Quantiles')
        
        ax2.set_title(f'{category}\nQ-Q Plot (vs Normal Distribution)')
        ax2.grid(True, alpha=0.3)
    
    # Hide extra subplots
    for idx in range(len(results), len(axes2)):
        axes2[idx].set_visible(False)
    
    plt.suptitle('Q-Q Plots by Category (Normality Test)', fontsize=16, y=0.98)
    plt.tight_layout()
    plt.savefig('category_qq_plots_en.png', dpi=300, bbox_inches='tight')
    print(f"Q-Q plots saved as: category_qq_plots_en.png")
    
    return fig, fig2

def create_visualizations(df, results):
    """创建可视化图表"""
    if df is None or len(results) == 0:
        return
    
    # 确定子图布局
    n_categories = len(results)
    n_rows = (n_categories + 1) // 2  # 每行2个品类
    fig_width = 16
    fig_height = 5 * n_rows
    
    fig, axes = plt.subplots(n_rows, 2, figsize=(fig_width, fig_height))
    axes = axes.flatten() if n_rows > 1 else [axes]
    
    # 为每个品类创建图表
    for idx, result in enumerate(results):
        if idx >= len(axes):
            break
            
        category = result['Category']
        category_data = df[df['Category'] == category]['Sales'].dropna()
        n = len(category_data)
        
        ax1 = axes[idx]
        
        # 左侧：直方图 + KDE
        ax1.hist(category_data, bins=min(20, max(5, n//5)), density=True, alpha=0.7, color='skyblue', edgecolor='black')
        
        # 添加KDE曲线
        if n >= 2:
            from scipy.stats import gaussian_kde
            try:
                kde = gaussian_kde(category_data)
                x_range = np.linspace(min(category_data), max(category_data), 100)
                ax1.plot(x_range, kde(x_range), 'r-', linewidth=2)
            except:
                pass
        
        # 添加正态分布曲线对比
        if n >= 2 and result['均值'] is not None and result['标准差'] is not None:
            try:
                x_norm = np.linspace(min(category_data), max(category_data), 100)
                y_norm = stats.norm.pdf(x_norm, result['均值'], result['标准差'])
                ax1.plot(x_norm, y_norm, 'g--', linewidth=2, alpha=0.7)
            except:
                pass
        
        ax1.set_title(f'{category}\n样本量: {n}, 均值: {result["均值"]:.2f}, 标准差: {result["标准差"]:.2f}')
        ax1.set_xlabel('销量')
        ax1.set_ylabel('密度')
        ax1.grid(True, alpha=0.3)
        
        # 添加图例
        handles = [plt.Rectangle((0,0),1,1, fc='skyblue', alpha=0.7, edgecolor='black'),
                  plt.Line2D([0], [0], color='r', linewidth=2),
                  plt.Line2D([0], [0], color='g', linestyle='--', linewidth=2, alpha=0.7)]
        labels = ['直方图', 'KDE密度曲线', '正态分布']
        ax1.legend(handles, labels)
    
    # 隐藏多余的子图
    for idx in range(len(results), len(axes)):
        axes[idx].set_visible(False)
    
    plt.suptitle('各品类销量分布直方图 + KDE密度曲线', fontsize=16, y=0.98)
    plt.tight_layout()
    plt.savefig('category_distribution_histograms.png', dpi=300, bbox_inches='tight')
    print(f"\n直方图已保存为: category_distribution_histograms.png")
    
    # 创建Q-Q图
    fig2, axes2 = plt.subplots(n_rows, 2, figsize=(fig_width, fig_height))
    axes2 = axes2.flatten() if n_rows > 1 else [axes2]
    
    for idx, result in enumerate(results):
        if idx >= len(axes2):
            break
            
        category = result['Category']
        category_data = df[df['Category'] == category]['Sales'].dropna()
        n = len(category_data)
        
        ax2 = axes2[idx]
        
        # Q-Q图
        if n >= 2:
            try:
                probplot(category_data, dist="norm", plot=ax2)
                ax2.get_lines()[0].set_marker('o')
                ax2.get_lines()[0].set_markersize(4)
                ax2.get_lines()[0].set_markerfacecolor('blue')
                ax2.get_lines()[0].set_markeredgecolor('blue')
                ax2.get_lines()[0].set_alpha(0.6)
                
                # 添加参考线
                ax2.get_lines()[1].set_color('red')
                ax2.get_lines()[1].set_linewidth(2)
            except Exception as e:
                print(f"创建Q-Q图时出错 ({category}): {e}")
                ax2.text(0.5, 0.5, f"Q-Q图创建失败\nn={n}", 
                        ha='center', va='center', transform=ax2.transAxes)
                ax2.set_xlabel('理论分位数')
                ax2.set_ylabel('样本分位数')
        
        ax2.set_title(f'{category}\nQ-Q图 (与正态分布对比)')
        ax2.grid(True, alpha=0.3)
    
    # 隐藏多余的子图
    for idx in range(len(results), len(axes2)):
        axes2[idx].set_visible(False)
    
    plt.suptitle('各品类销量Q-Q图 (正态性检验)', fontsize=16, y=0.98)
    plt.tight_layout()
    plt.savefig('category_qq_plots.png', dpi=300, bbox_inches='tight')
    print(f"Q-Q图已保存为: category_qq_plots.png")
    
    return fig, fig2

def print_results_table(results):
    """打印结果表格"""
    print("\n" + "="*80)
    print("品类分布分析结果")
    print("="*80)
    print("\n| Category | 样本量 | 均值 | 标准差 | p值 | 结论 | 推荐方法 |")
    print("|----------|--------|------|--------|-----|------|---------|")
    
    for result in results:
        category = result['Category']
        n = result['样本量']
        mean = result['均值']
        std = result['标准差']
        p_value = result['p值']
        conclusion = result['结论']
        recommendation = result['推荐方法']
        
        # 格式化输出
        p_str = f"{p_value:.4f}" if p_value is not None else "N/A"
        print(f"| {category} | {n} | {mean:.2f} | {std:.2f} | {p_str} | {conclusion} | {recommendation} |")
    
    print("\n" + "="*80)

def save_results_to_csv(results):
    """保存结果到CSV文件"""
    try:
        # 转换为DataFrame
        df_results = pd.DataFrame(results)
        
        # 保存到CSV
        df_results.to_csv('category_analysis_results.csv', index=False, encoding='utf-8-sig')
        
        # 同时保存英文版本，便于国际使用
        df_results_en = df_results.copy()
        df_results_en.columns = ['Category', 'Sample_Size', 'Mean', 'Std_Dev', 'P_Value', 'Conclusion', 'Recommendation']
        df_results_en.to_csv('category_analysis_results_en.csv', index=False)
        
    except Exception as e:
        print(f"保存结果到CSV时出错: {e}")

def main():
    """主函数"""
    print("开始品类销量分布分析")
    print("="*80)
    
    # 1. 加载并清洗数据
    df = load_and_clean_data()
    if df is None:
        print("数据加载失败，程序终止")
        return
    
    # 2. 分析品类分布
    results = analyze_category_distribution(df)
    
    if len(results) == 0:
        print("没有找到有效品类进行分析")
        return
    
    # 3. 创建可视化图表 (英文版避免乱码)
    print("\n" + "="*80)
    print("生成可视化图表(英文版以避免乱码)...")
    create_visualizations_english(df, results)
    
    # 4. 打印结果表格
    print_results_table(results)
    
    # 5. 显示图表信息
    print("\n图表已保存为PNG文件(英文版):")
    print("  - category_distribution_histograms_en.png (Histogram + KDE)")
    print("  - category_qq_plots_en.png (Q-Q Plots)")
    print("\n您可以在文件资源管理器中查看这些图片文件。")
    
    print("\n分析完成!")
    
    # 自动保存结果到CSV文件
    save_results_to_csv(results)
    
    print(f"\n结果已保存到: category_analysis_results.csv")
    print("任务完成!")

if __name__ == "__main__":
    main()