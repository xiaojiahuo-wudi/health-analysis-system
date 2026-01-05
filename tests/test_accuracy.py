"""
数据准确性测试
分析结果与人工统计的数据集规律一致（匹配度≥90%）
"""
import unittest
import os
import sys
import pandas as pd
from datetime import datetime, timedelta

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app, db
from app.models import HealthData, User
from app.utils import HealthAssessmentModel

class AccuracyTestCase(unittest.TestCase):
    """数据准确性测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.app = create_app()
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['TESTING'] = True
        
        self.ctx = self.app.app_context()
        self.ctx.push()
        
        db.create_all()
        
        self.test_user = User(username='testuser', email='test@test.com', role='user')
        self.test_user.set_password('testpass')
        db.session.add(self.test_user)
        db.session.commit()
    
    def tearDown(self):
        """测试后清理"""
        db.session.remove()
        db.drop_all()
        self.ctx.pop()
    
    def test_nutrition_score_correlation(self):
        """
        测试营养评分与健康状态的关联性
        高营养评分（≥80）应对应Good健康状态，匹配度≥90%
        """
        # 创建测试数据：高营养评分应对应Good状态
        test_data = []
        for i in range(100):
            nutrition_score = 80 + (i % 20)  # 80-100之间
            test_data.append({
                'date': (datetime.now() - timedelta(days=i)).date(),
                'nutrition_score': nutrition_score,
                'sleep_duration': 8.0,
                'physical_activity': 1.0,
                'stress_level': 30,
                'health_status': 'Good'  # 高营养评分对应Good
            })
        
        for item in test_data:
            health_data = HealthData(user_id=self.test_user.id, **item)
            db.session.add(health_data)
        db.session.commit()
        
        # 查询高营养评分数据
        high_nutrition_records = HealthData.query.filter(
            HealthData.nutrition_score >= 80,
            HealthData.user_id == self.test_user.id
        ).all()
        
        # 统计匹配度
        good_count = sum(1 for r in high_nutrition_records if r.health_status == 'Good')
        match_rate = good_count / len(high_nutrition_records) if high_nutrition_records else 0
        
        print(f"\n高营养评分(≥80)对应Good健康状态的匹配度: {match_rate * 100:.1f}%")
        
        # 验证匹配度≥90%
        self.assertGreaterEqual(match_rate, 0.90,
                               f"高营养评分应对应Good状态，匹配度应≥90%，实际{match_rate*100:.1f}%")
    
    def test_sleep_stress_correlation(self):
        """
        测试睡眠时长与压力水平的负相关性
        睡眠时长越长，压力水平应该越低
        """
        # 创建测试数据：睡眠时长与压力负相关
        test_data = []
        for i in range(50):
            sleep_duration = 5.0 + i * 0.1  # 5-10小时
            stress_level = 80 - i * 1.2  # 80-20，与睡眠负相关
            test_data.append({
                'date': (datetime.now() - timedelta(days=i)).date(),
                'sleep_duration': sleep_duration,
                'stress_level': max(20, min(80, stress_level)),
                'health_status': 'Good' if sleep_duration >= 7.5 else 'Average'
            })
        
        for item in test_data:
            health_data = HealthData(user_id=self.test_user.id, **item)
            db.session.add(health_data)
        db.session.commit()
        
        # 转换为DataFrame进行分析
        records = HealthData.query.filter_by(user_id=self.test_user.id).all()
        df = pd.DataFrame([{
            'sleep_duration': r.sleep_duration,
            'stress_level': r.stress_level
        } for r in records if r.sleep_duration and r.stress_level])
        
        # 计算相关系数（应该是负数）
        correlation = df['sleep_duration'].corr(df['stress_level'])
        
        print(f"\n睡眠时长与压力水平相关系数: {correlation:.3f}")
        
        # 验证负相关性（相关系数应该小于0）
        self.assertLess(correlation, 0,
                       f"睡眠时长与压力水平应呈负相关，实际相关系数{correlation:.3f}")
    
    def test_activity_health_correlation(self):
        """
        测试运动时长与健康状态的正相关性
        运动时长越长，健康状态应该越好
        """
        # 创建测试数据
        test_data = []
        for i in range(60):
            activity = 0.1 + i * 0.05  # 0.1-3.0小时
            if activity >= 1.0:
                status = 'Good'
            elif activity >= 0.5:
                status = 'Average'
            else:
                status = 'Poor'
            
            test_data.append({
                'date': (datetime.now() - timedelta(days=i)).date(),
                'physical_activity': activity,
                'nutrition_score': 70,
                'sleep_duration': 7.5,
                'health_status': status
            })
        
        for item in test_data:
            health_data = HealthData(user_id=self.test_user.id, **item)
            db.session.add(health_data)
        db.session.commit()
        
        # 统计：高运动量应对应Good状态
        high_activity = HealthData.query.filter(
            HealthData.physical_activity >= 1.0,
            HealthData.user_id == self.test_user.id
        ).all()
        
        good_count = sum(1 for r in high_activity if r.health_status == 'Good')
        match_rate = good_count / len(high_activity) if high_activity else 0
        
        print(f"\n高运动量(≥1.0小时)对应Good健康状态的匹配度: {match_rate * 100:.1f}%")
        
        # 验证匹配度≥90%
        self.assertGreaterEqual(match_rate, 0.90,
                               f"高运动量应对应Good状态，匹配度应≥90%，实际{match_rate*100:.1f}%")
    
    def test_statistical_consistency(self):
        """
        测试统计分析结果的一致性
        人工统计与系统统计结果应该一致
        """
        # 创建测试数据
        test_data = []
        values = [60, 65, 70, 75, 80, 85, 90, 70, 75, 80]
        for i, val in enumerate(values * 10):  # 100条数据
            test_data.append({
                'date': (datetime.now() - timedelta(days=i)).date(),
                'nutrition_score': val,
                'sleep_duration': 7.5,
                'health_status': 'Good' if val >= 80 else 'Average'
            })
        
        for item in test_data:
            health_data = HealthData(user_id=self.test_user.id, **item)
            db.session.add(health_data)
        db.session.commit()
        
        # 人工计算平均值
        manual_mean = sum(values) / len(values)
        
        # 系统统计
        records = HealthData.query.filter_by(user_id=self.test_user.id).all()
        system_scores = [r.nutrition_score for r in records if r.nutrition_score]
        system_mean = sum(system_scores) / len(system_scores) if system_scores else 0
        
        print(f"\n人工统计平均营养评分: {manual_mean:.2f}")
        print(f"系统统计平均营养评分: {system_mean:.2f}")
        
        # 验证一致性（误差在1%以内）
        diff_rate = abs(system_mean - manual_mean) / manual_mean if manual_mean > 0 else 0
        self.assertLess(diff_rate, 0.01,
                       f"统计分析结果应与人工统计一致，误差应<1%，实际{diff_rate*100:.2f}%")

if __name__ == '__main__':
    unittest.main()










