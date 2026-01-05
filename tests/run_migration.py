"""直接运行数据库迁移"""
import sqlite3
import os
from pathlib import Path

# 数据库路径
db_path = Path(__file__).parent / 'database' / 'health_data.db'

if not db_path.exists():
    print(f"数据库文件不存在: {db_path}")
    print("请先运行应用程序以创建数据库。")
    exit(1)

print(f"开始迁移数据库: {db_path.absolute()}")

conn = sqlite3.connect(str(db_path))
cursor = conn.cursor()

try:
    # 检查表是否存在
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='health_data'")
    if not cursor.fetchone():
        print("health_data 表不存在！")
        exit(1)
    
    # 获取现有列
    cursor.execute("PRAGMA table_info(health_data)")
    existing_columns = [row[1] for row in cursor.fetchall()]
    print(f"\n现有列数: {len(existing_columns)}")
    
    # 需要添加的新字段列表
    new_fields = [
        ('aerobic_exercise', 'FLOAT'),
        ('strength_training', 'FLOAT'),
        ('protein', 'FLOAT'),
        ('glucose', 'FLOAT'),
        ('vitamins', 'FLOAT'),
        ('dietary_fiber', 'FLOAT'),
        ('mindfulness', 'FLOAT'),
        ('water_intake', 'FLOAT'),
        ('bmi', 'FLOAT'),
        ('alcohol', 'FLOAT'),
        ('smoking', 'INTEGER'),
        ('overall_health_score', 'FLOAT'),
    ]
    
    print("\n开始添加新字段...")
    added_count = 0
    
    # 添加新字段
    for field_name, field_type in new_fields:
        if field_name not in existing_columns:
            try:
                cursor.execute(f"ALTER TABLE health_data ADD COLUMN {field_name} {field_type}")
                print(f"✓ 成功添加字段: {field_name} ({field_type})")
                added_count += 1
            except sqlite3.OperationalError as e:
                print(f"✗ 添加字段 {field_name} 失败: {e}")
        else:
            print(f"  {field_name} 字段已存在，跳过")
    
    conn.commit()
    print(f"\n迁移完成！共添加 {added_count} 个新字段。")
    
    # 显示最终的表结构
    cursor.execute("PRAGMA table_info(health_data)")
    columns = cursor.fetchall()
    print(f"\n最终表结构 (共 {len(columns)} 列):")
    for col in columns:
        print(f"  - {col[1]} ({col[2]})")

except Exception as e:
    conn.rollback()
    print(f"\n迁移失败: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

finally:
    conn.close()








