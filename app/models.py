from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class User(UserMixin, db.Model):
    """用户模型"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='user')  # 'admin' or 'user'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        """设置密码"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class HealthData(db.Model):
    """健康数据模型"""
    __tablename__ = 'health_data'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.Date, nullable=False, index=True)
    
    # 运动指标
    physical_activity = db.Column(db.Float)  # 运动时长（小时）
    steps = db.Column(db.Integer)  # 步数
    
    # 营养指标
    nutrition_score = db.Column(db.Float)  # 营养评分（0-100）
    calories = db.Column(db.Float)  # 卡路里摄入
    
    # 睡眠指标
    sleep_duration = db.Column(db.Float)  # 睡眠时长（小时）
    sleep_quality = db.Column(db.Float)  # 睡眠质量评分（0-100）
    
    # 压力和其他指标
    stress_level = db.Column(db.Float)  # 压力水平（0-100）
    heart_rate = db.Column(db.Integer)  # 心率
    
    # 健康状态（标签）
    health_status = db.Column(db.String(20))  # 'Poor', 'Average', 'Good'
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = db.relationship('User', backref=db.backref('health_records', lazy=True))
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'date': self.date.isoformat() if self.date else None,
            'physical_activity': self.physical_activity,
            'steps': self.steps,
            'nutrition_score': self.nutrition_score,
            'calories': self.calories,
            'sleep_duration': self.sleep_duration,
            'sleep_quality': self.sleep_quality,
            'stress_level': self.stress_level,
            'heart_rate': self.heart_rate,
            'health_status': self.health_status
        }
    
    def __repr__(self):
        return f'<HealthData {self.date} - {self.health_status}>'

