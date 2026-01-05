"""
数据库迁移脚本：添加新的健康指标字段
运行方式: python migrate_add_new_fields.py
"""
import sqlite3
from pathlib import Path
from config import Config

def migrate_database():
    """执行数据库迁移，添加新字段"""
    # 获取数据库路径
    db_uri = Config.SQLALCHEMY_DATABASE_URI
    if db_uri.startswith('sqlite:///'):
        db_path_str = db_uri.replace('sqlite:///', '')
        # 处理Windows路径
        if db_path_str.startswith('/'):
            db_path = Path(db_path_str[1:])
        else:
            db_path = Path(db_path_str)
    else:
        db_path = Path(__file__).parent / 'database' / 'health_data.db'
    
    # 转换为绝对路径
    if not db_path.is_absolute():
        db_path = Path(__file__).parent / db_path
    
    if not db_path.exists():
        print(f"数据库文件不存在: {db_path}")
        print("请先运行应用程序以创建数据库，然后再运行此迁移脚本。")
        return
    
    print(f"开始迁移数据库: {db_path}")
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    try:
        # 检查表是否存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='health_data'")
        if not cursor.fetchone():
            print("health_data 表不存在，请先运行应用程序创建数据库。")
            return
        
        # 获取现有列
        cursor.execute("PRAGMA table_info(health_data)")
        existing_columns = [row[1] for row in cursor.fetchall()]
        print(f"现有列: {existing_columns}")
        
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
        
        # 添加新字段
        for field_name, field_type in new_fields:
            if field_name not in existing_columns:
                try:
                    cursor.execute(f"ALTER TABLE health_data ADD COLUMN {field_name} {field_type}")
                    print(f"✓ 成功添加字段: {field_name}")
                except sqlite3.OperationalError as e:
                    if "duplicate column name" in str(e).lower():
                        print(f"  {field_name} 字段已存在，跳过")
                    else:
                        print(f"✗ 添加字段 {field_name} 失败: {e}")
            else:
                print(f"  {field_name} 字段已存在，跳过")
        
        conn.commit()
        print("\n迁移完成！")
        
        # 显示最终的表结构
        cursor.execute("PRAGMA table_info(health_data)")
        columns = cursor.fetchall()
        print("\n最终表结构:")
        for col in columns:
            print(f"  {col[1]} ({col[2]})")
    
    except Exception as e:
        conn.rollback()
        print(f"\n迁移失败: {e}")
        raise
    
    finally:
        conn.close()

if __name__ == '__main__':
    migrate_database()

