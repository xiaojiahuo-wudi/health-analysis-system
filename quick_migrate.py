# -*- coding: utf-8 -*-
import sqlite3
import sys
from pathlib import Path

# 强制刷新输出
sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout, 'reconfigure') else None

basedir = Path(__file__).parent.absolute()
db_path = basedir / 'database' / 'health_data.db'

print(f"数据库路径: {db_path}", flush=True)
print(f"文件存在: {db_path.exists()}", flush=True)

if not db_path.exists():
    print("错误: 数据库文件不存在！请先运行应用程序。", flush=True)
    sys.exit(1)

conn = sqlite3.connect(str(db_path))
cursor = conn.cursor()

try:
    cursor.execute("PRAGMA table_info(health_data)")
    existing = [r[1] for r in cursor.fetchall()]
    print(f"当前列数: {len(existing)}", flush=True)
    
    new_fields = [
        ('aerobic_exercise', 'FLOAT'), ('strength_training', 'FLOAT'),
        ('protein', 'FLOAT'), ('glucose', 'FLOAT'), ('vitamins', 'FLOAT'), ('dietary_fiber', 'FLOAT'),
        ('mindfulness', 'FLOAT'), ('water_intake', 'FLOAT'), ('bmi', 'FLOAT'),
        ('alcohol', 'FLOAT'), ('smoking', 'INTEGER'), ('overall_health_score', 'FLOAT'),
    ]
    
    added = 0
    for name, type_ in new_fields:
        if name not in existing:
            cursor.execute(f"ALTER TABLE health_data ADD COLUMN {name} {type_}")
            print(f"✓ {name}", flush=True)
            added += 1
        else:
            print(f"跳过 {name} (已存在)", flush=True)
    
    conn.commit()
    print(f"\n完成！添加了 {added} 个字段", flush=True)
    
except Exception as e:
    print(f"错误: {e}", flush=True)
    conn.rollback()
    import traceback
    traceback.print_exc()
finally:
    conn.close()








