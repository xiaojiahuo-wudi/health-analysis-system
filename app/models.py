from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

def generate_user_health_id():
    """生成自增的用户健康ID，格式：health_001（已废弃，使用批量生成）"""
    # 这个方法保留用于向后兼容，但实际应该使用批量生成
    return generate_user_health_ids(1)[0]

def generate_user_health_ids(count):
    """批量生成用户健康ID，格式：health_001, health_002, ...
    
    Args:
        count: 需要生成的ID数量
    
    Returns:
        list: ID列表
    """
    from app.models import HealthData
    from app import db
    
    # 查询所有包含 health_ 前缀的ID，只获取ID字段（避免加载完整对象）
    records = db.session.query(HealthData.user_health_id).filter(
        HealthData.user_health_id.isnot(None),
        HealthData.user_health_id.like('health_%')
    ).all()
    
    max_num = 0
    for (user_health_id,) in records:
        if user_health_id:
            try:
                # 提取数字部分（去掉 "health_" 前缀）
                num_str = user_health_id.replace('health_', '')
                num = int(num_str)
                if num > max_num:
                    max_num = num
            except (ValueError, AttributeError):
                continue
    
    start_num = max_num + 1
    
    # 批量生成ID列表
    ids = [f'health_{start_num + i:03d}' for i in range(count)]
    return ids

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
    user_health_id = db.Column(db.String(20), unique=True, index=True)  # 用户健康ID，格式：health_001
    date = db.Column(db.Date, nullable=False, index=True)
    
    # 运动指标（4个指标）
    physical_activity = db.Column(db.Float)  # 体力活动/运动时长（小时）
    steps = db.Column(db.Integer)  # 步数
    aerobic_exercise = db.Column(db.Float)  # 有氧运动时长（小时）
    strength_training = db.Column(db.Float)  # 力量训练时长（小时）
    
    # 营养指标 - 总体
    nutrition_score = db.Column(db.Float)  # 营养评分（0-100）
    calories = db.Column(db.Float)  # 卡路里摄入
    
    # 营养指标 - 细分（蛋白质、葡萄糖、维生素、膳食纤维）
    protein = db.Column(db.Float)  # 蛋白质摄入（克）
    glucose = db.Column(db.Float)  # 葡萄糖水平（mmol/L）
    vitamins = db.Column(db.Float)  # 维生素摄入（mg）
    dietary_fiber = db.Column(db.Float)  # 膳食纤维摄入（克）
    
    # 睡眠指标
    sleep_duration = db.Column(db.Float)  # 睡眠时长（小时）
    sleep_quality = db.Column(db.Float)  # 睡眠质量评分（0-100）
    
    # 压力和其他指标
    stress_level = db.Column(db.Float)  # 压力水平（0-100）
    heart_rate = db.Column(db.Integer)  # 心率
    mindfulness = db.Column(db.Float)  # 正念评分（0-100）
    water_intake = db.Column(db.Float)  # 水分摄入（升）
    bmi = db.Column(db.Float)  # 身体质量指数
    alcohol = db.Column(db.Float)  # 酒精摄入（标准单位）
    smoking = db.Column(db.Integer)  # 吸烟（支数，0表示不吸烟）
    
    # 健康评分和状态
    overall_health_score = db.Column(db.Float)  # 总体健康评分（0-100）
    comprehensive_score = db.Column(db.Float)  # 综合评分（从智能健康评估模块导入，0-100）
    health_status = db.Column(db.String(20))  # 'Poor', 'Average', 'Good'
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = db.relationship('User', backref=db.backref('health_records', lazy=True))
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'user_health_id': getattr(self, 'user_health_id', None),
            'date': self.date.isoformat() if self.date else None,
            # 运动指标
            'physical_activity': self.physical_activity,
            'steps': self.steps,
            'aerobic_exercise': self.aerobic_exercise,
            'strength_training': self.strength_training,
            # 营养指标 - 总体
            'nutrition_score': self.nutrition_score,
            'calories': self.calories,
            # 营养指标 - 细分
            'protein': self.protein,
            'glucose': self.glucose,
            'vitamins': self.vitamins,
            'dietary_fiber': self.dietary_fiber,
            # 睡眠指标
            'sleep_duration': self.sleep_duration,
            'sleep_quality': self.sleep_quality,
            # 其他健康指标
            'stress_level': self.stress_level,
            'heart_rate': self.heart_rate,
            'mindfulness': self.mindfulness,
            'water_intake': self.water_intake,
            'bmi': self.bmi,
            'alcohol': self.alcohol,
            'smoking': self.smoking,
            # 健康评分和状态
            'overall_health_score': self.overall_health_score,
            'comprehensive_score': getattr(self, 'comprehensive_score', None),
            'health_status': self.health_status
        }
    
    def __repr__(self):
        return f'<HealthData {self.date} - {self.health_status}>'

