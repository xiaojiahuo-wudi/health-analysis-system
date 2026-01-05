"""创建示例Excel数据文件用于测试"""
import pandas as pd
from datetime import datetime, timedelta
import random

# 生成示例数据
data = []
start_date = datetime(2024, 1, 1)

# 生成600天的示例数据（超过500条）
for i in range(600):
    date = start_date + timedelta(days=i)
    
    # 生成符合逻辑的健康数据
    # 根据日期周期生成不同健康状态的数据（更真实的分布）
    day_in_cycle = i % 30  # 30天一个周期
    
    if day_in_cycle < 5:  # 月初：Poor状态
        health_status = 'Poor'
        sleep_duration = random.uniform(5, 6.5)
        sleep_quality = random.uniform(40, 60)
        physical_activity = random.uniform(0.1, 0.3)
        steps = random.randint(3000, 5000)
        nutrition_score = random.uniform(40, 60)
        stress_level = random.uniform(60, 80)
    elif day_in_cycle < 15:  # 月中：Average状态
        health_status = 'Average'
        sleep_duration = random.uniform(6.5, 7.5)
        sleep_quality = random.uniform(60, 75)
        physical_activity = random.uniform(0.3, 0.5)
        steps = random.randint(5000, 8000)
        nutrition_score = random.uniform(60, 75)
        stress_level = random.uniform(40, 60)
    else:  # 月末：Good状态
        health_status = 'Good'
        sleep_duration = random.uniform(7.5, 9)
        sleep_quality = random.uniform(75, 90)
        physical_activity = random.uniform(0.5, 1.5)
        steps = random.randint(8000, 12000)
        nutrition_score = random.uniform(75, 95)
        stress_level = random.uniform(20, 40)
    
    row = {
        'date': date.strftime('%Y-%m-%d'),
        'physical_activity': round(physical_activity, 2),
        'steps': steps,
        'nutrition_score': round(nutrition_score, 1),
        'calories': random.randint(1500, 2500),
        'sleep_duration': round(sleep_duration, 2),
        'sleep_quality': round(sleep_quality, 1),
        'stress_level': round(stress_level, 1),
        'heart_rate': random.randint(60, 85),
        'health_status': health_status
    }
    data.append(row)

# 创建DataFrame
df = pd.DataFrame(data)

# 保存为Excel文件
output_file = 'sample_health_data.xlsx'
df.to_excel(output_file, index=False, engine='openpyxl')

print(f"示例数据文件已创建: {output_file}")
print(f"共包含 {len(df)} 条记录")
print(f"\n数据预览:")
print(df.head(10))
print(f"\n健康状态分布:")
print(df['health_status'].value_counts())

