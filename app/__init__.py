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
        # 创建默认管理员账户
        from app.models import User
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', email='admin@example.com', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
    
    return app

