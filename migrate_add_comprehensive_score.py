"""
数据库迁移脚本：添加comprehensive_score字段
运行此脚本以在health_data表中添加comprehensive_score字段
"""
from app import create_app, db
from app.models import HealthData

def migrate():
    """添加comprehensive_score字段"""
    app = create_app()
    
    with app.app_context():
        try:
            # 检查字段是否已存在
            from sqlalchemy import inspect
            inspector = inspect(db.engine)
            columns = [col['name'] for col in inspector.get_columns('health_data')]
            
            if 'comprehensive_score' in columns:
                print("字段 comprehensive_score 已存在，跳过迁移")
                return
            
            # 添加字段
            print("正在添加 comprehensive_score 字段...")
            db.engine.execute("""
                ALTER TABLE health_data 
                ADD COLUMN comprehensive_score FLOAT NULL
            """)
            print("✅ 成功添加 comprehensive_score 字段")
            
        except Exception as e:
            print(f"❌ 迁移失败: {e}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    migrate()

