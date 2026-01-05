from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = '请先登录以访问该页面'

@login_manager.user_loader
def load_user(user_id):
    from app.models import User
    return User.query.get(int(user_id))

def create_app(config_class=Config):
    import os
    from pathlib import Path
    
    # 获取应用根目录
    base_dir = Path(__file__).parent.parent
    
    app = Flask(__name__, 
                template_folder=str(base_dir / 'app' / 'templates'),
                static_folder=str(base_dir / 'app' / 'static'))
    app.config.from_object(config_class)
    
    # 确保上传目录存在
    app.config['UPLOAD_FOLDER'].mkdir(parents=True, exist_ok=True)
    
    db.init_app(app)
    login_manager.init_app(app)
    
    # 注册蓝图
    from app.routes import main, auth, data, analysis, report
    app.register_blueprint(main.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(data.bp)
    app.register_blueprint(analysis.bp)
    app.register_blueprint(report.bp)
    
    # 初始化数据库
    with app.app_context():
        db.create_all()
        
        # 自动执行数据库迁移 - 添加新字段
        _auto_migrate_database()
        
        # 创建默认管理员账户
        from app.models import User
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', email='admin@example.com', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
    
    return app

def _auto_migrate_database():
    """自动迁移数据库，添加新字段"""
    import sqlite3
    from pathlib import Path
    from config import Config
    
    try:
        # 获取数据库路径
        db_uri = Config.SQLALCHEMY_DATABASE_URI
        if db_uri.startswith('sqlite:///'):
            db_path_str = db_uri.replace('sqlite:///', '')
            if db_path_str.startswith('/'):
                db_path = Path(db_path_str[1:])
            else:
                db_path = Path(db_path_str)
        else:
            db_path = Path(__file__).parent.parent / 'database' / 'health_data.db'
        
        if not db_path.exists():
            return  # 数据库不存在，将由 db.create_all() 创建
        
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        try:
            # 检查表是否存在
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='health_data'")
            if not cursor.fetchone():
                conn.close()
                return  # 表不存在，将由 db.create_all() 创建
            
            # 获取现有列
            cursor.execute("PRAGMA table_info(health_data)")
            existing_columns = [row[1] for row in cursor.fetchall()]
            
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
                ('comprehensive_score', 'FLOAT'),
                ('user_health_id', 'VARCHAR(20)'),
            ]
            
            # 添加新字段
            added_count = 0
            for field_name, field_type in new_fields:
                if field_name not in existing_columns:
                    try:
                        cursor.execute(f"ALTER TABLE health_data ADD COLUMN {field_name} {field_type}")
                        added_count += 1
                        print(f"数据库迁移: 添加字段 {field_name}")
                    except sqlite3.OperationalError as e:
                        if "duplicate column" not in str(e).lower():
                            print(f"数据库迁移警告: 添加字段 {field_name} 失败: {e}")
            
            if added_count > 0:
                conn.commit()
                print(f"数据库迁移完成: 共添加 {added_count} 个新字段")
        
        finally:
            conn.close()
    
    except Exception as e:
        print(f"数据库自动迁移出错: {e}")
        # 不中断应用启动，继续运行

