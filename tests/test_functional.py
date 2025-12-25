"""
功能测试
验证数据导入、可视化图表生成、评估结果的准确性
"""
import unittest
import os
import sys
import pandas as pd
from datetime import datetime, timedelta
import tempfile

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app, db
from app.models import HealthData, User
from app.utils import HealthAssessmentModel

class FunctionalTestCase(unittest.TestCase):
    """功能测试类"""
    
    def setUp(self):
        """测试前准备"""
        # 使用内存数据库进行测试
        self.app = create_app()
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['TESTING'] = True
        self.app.config['WTF_CSRF_ENABLED'] = False
        
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()
        
        db.create_all()
        
        # 创建测试用户
        self.test_user = User(username='testuser', email='test@test.com', role='user')
        self.test_user.set_password('testpass')
        db.session.add(self.test_user)
        db.session.commit()
    
    def tearDown(self):
        """测试后清理"""
        db.session.remove()
        db.drop_all()
        self.ctx.pop()
    
    def test_data_import(self):
        """测试数据导入功能"""
        # 创建测试Excel文件
        data = []
        for i in range(10):
            data.append({
                'date': (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d'),
                'physical_activity': 0.5 + i * 0.1,
                'steps': 5000 + i * 100,
                'nutrition_score': 60 + i * 2,
                'calories': 2000 + i * 50,
                'sleep_duration': 7 + i * 0.1,
                'sleep_quality': 70 + i,
                'stress_level': 50 - i,
                'heart_rate': 70 + i,
                'health_status': 'Good' if i > 5 else 'Average'
            })
        
        df = pd.DataFrame(data)
        
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            df.to_excel(f.name, index=False, engine='openpyxl')
            temp_file = f.name
        
        try:
            # 登录
            self.client.post('/auth/login', data={
                'username': 'testuser',
                'password': 'testpass'
            }, follow_redirects=True)
            
            # 上传文件
            with open(temp_file, 'rb') as f:
                response = self.client.post('/data/upload', 
                                          data={'file': (f, os.path.basename(temp_file))},
                                          content_type='multipart/form-data')
            
            self.assertEqual(response.status_code, 200)
            result = response.get_json()
            self.assertTrue(result['success'])
            self.assertIn('成功导入', result['message'])
            
            # 验证数据已导入
            records = HealthData.query.filter_by(user_id=self.test_user.id).all()
            self.assertGreaterEqual(len(records), 10)
            
        finally:
            os.unlink(temp_file)
    
    def test_data_query(self):
        """测试数据查询功能"""
        # 登录
        self.client.post('/auth/login', data={
            'username': 'testuser',
            'password': 'testpass'
        }, follow_redirects=True)
        
        # 添加测试数据
        for i in range(5):
            health_data = HealthData(
                user_id=self.test_user.id,
                date=(datetime.now() - timedelta(days=i)).date(),
                sleep_duration=7.5,
                nutrition_score=75,
                health_status='Good'
            )
            db.session.add(health_data)
        db.session.commit()
        
        # 测试查询接口
        response = self.client.get('/data/list?page=1&per_page=20')
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertTrue(result['success'])
        self.assertGreaterEqual(len(result['data']), 5)
    
    def test_visualization_data(self):
        """测试可视化数据生成"""
        # 添加测试数据
        for i in range(10):
            health_data = HealthData(
                user_id=self.test_user.id,
                date=(datetime.now() - timedelta(days=i)).date(),
                sleep_duration=7 + i * 0.1,
                stress_level=50 - i * 2
            )
            db.session.add(health_data)
        db.session.commit()
        
        # 登录
        self.client.post('/auth/login', data={
            'username': 'testuser',
            'password': 'testpass'
        }, follow_redirects=True)
        
        # 测试单指标趋势
        response = self.client.get('/analysis/single_indicator?indicator=sleep_duration')
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertTrue(result['success'])
        self.assertGreater(len(result['data']), 0)
        
        # 测试关联分析
        response = self.client.get('/analysis/correlation?indicator1=sleep_duration&indicator2=stress_level')
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertTrue(result['success'])
        self.assertGreater(len(result['data']), 0)
        self.assertIsNotNone(result.get('correlation'))
    
    def test_assessment_accuracy(self):
        """测试评估结果准确性"""
        # 准备带标签的测试数据
        test_cases = [
            # (sleep_duration, nutrition_score, physical_activity, stress_level, expected_status)
            (8.0, 85, 1.0, 30, 'Good'),
            (7.5, 70, 0.5, 40, 'Average'),
            (6.0, 50, 0.2, 70, 'Poor'),
            (9.0, 90, 1.5, 20, 'Good'),
            (5.5, 45, 0.1, 80, 'Poor'),
        ]
        
        model = HealthAssessmentModel()
        
        correct_predictions = 0
        total_predictions = len(test_cases)
        
        for sleep, nutrition, activity, stress, expected in test_cases:
            data = {
                'sleep_duration': sleep,
                'nutrition_score': nutrition,
                'physical_activity': activity,
                'stress_level': stress,
                'steps': 8000,
                'calories': 2000,
                'sleep_quality': 80,
                'heart_rate': 70
            }
            
            predicted = model.predict(data)
            if predicted == expected:
                correct_predictions += 1
        
        accuracy = correct_predictions / total_predictions
        print(f"评估准确率: {accuracy * 100:.1f}%")
        
        # 要求准确率至少50%（因为规则基础的方法可能不够精确）
        self.assertGreater(accuracy, 0.5, "评估准确率应至少达到50%")
    
    def test_report_generation(self):
        """测试报告生成功能"""
        # 添加测试数据
        for i in range(5):
            health_data = HealthData(
                user_id=self.test_user.id,
                date=(datetime.now() - timedelta(days=i)).date(),
                sleep_duration=7.5,
                nutrition_score=75,
                health_status='Good'
            )
            db.session.add(health_data)
        db.session.commit()
        
        # 登录
        self.client.post('/auth/login', data={
            'username': 'testuser',
            'password': 'testpass'
        }, follow_redirects=True)
        
        # 生成报告
        start_date = (datetime.now() - timedelta(days=10)).strftime('%Y-%m-%d')
        end_date = datetime.now().strftime('%Y-%m-%d')
        
        response = self.client.post('/report/generate',
                                  json={'start_date': start_date, 'end_date': end_date},
                                  content_type='application/json')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, 'application/pdf')
        self.assertGreater(len(response.data), 0)

if __name__ == '__main__':
    unittest.main()

