"""
性能测试
支持≥500条数据集的快速导入与分析，响应时间≤3秒
"""
import unittest
import os
import sys
import time
import pandas as pd
from datetime import datetime, timedelta
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app, db
from app.models import HealthData, User

class PerformanceTestCase(unittest.TestCase):
    """性能测试类"""
    
    def setUp(self):
        """测试前准备"""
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
        
        # 登录
        self.client.post('/auth/login', data={
            'username': 'testuser',
            'password': 'testpass'
        }, follow_redirects=True)
    
    def tearDown(self):
        """测试后清理"""
        db.session.remove()
        db.drop_all()
        self.ctx.pop()
    
    def test_bulk_data_import_performance(self):
        """测试批量数据导入性能（≥500条，≤3秒）"""
        # 创建500条测试数据
        data = []
        for i in range(500):
            data.append({
                'date': (datetime.now() - timedelta(days=i % 30)).strftime('%Y-%m-%d'),
                'physical_activity': 0.5 + (i % 10) * 0.1,
                'steps': 5000 + (i % 10) * 100,
                'nutrition_score': 60 + (i % 10) * 2,
                'calories': 2000 + (i % 10) * 50,
                'sleep_duration': 7 + (i % 10) * 0.1,
                'sleep_quality': 70 + (i % 10),
                'stress_level': 50 - (i % 10),
                'heart_rate': 70 + (i % 10),
                'health_status': 'Good' if i % 3 == 0 else ('Average' if i % 3 == 1 else 'Poor')
            })
        
        df = pd.DataFrame(data)
        
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            df.to_excel(f.name, index=False, engine='openpyxl')
            temp_file = f.name
        
        try:
            # 测试导入时间
            start_time = time.time()
            
            with open(temp_file, 'rb') as f:
                response = self.client.post('/data/upload',
                                          data={'file': (f, os.path.basename(temp_file))},
                                          content_type='multipart/form-data')
            
            end_time = time.time()
            elapsed_time = end_time - start_time
            
            print(f"\n导入500条数据耗时: {elapsed_time:.2f}秒")
            
            self.assertEqual(response.status_code, 200)
            result = response.get_json()
            self.assertTrue(result['success'])
            
            # 验证性能要求：≤3秒
            self.assertLessEqual(elapsed_time, 3.0, 
                               f"导入500条数据应在3秒内完成，实际耗时{elapsed_time:.2f}秒")
            
            # 验证数据确实导入
            records = HealthData.query.filter_by(user_id=self.test_user.id).all()
            self.assertGreaterEqual(len(records), 500)
            
        finally:
            os.unlink(temp_file)
    
    def test_analysis_response_time(self):
        """测试分析响应时间（≤3秒）"""
        # 先导入测试数据
        for i in range(100):
            health_data = HealthData(
                user_id=self.test_user.id,
                date=(datetime.now() - timedelta(days=i % 30)).date(),
                sleep_duration=7 + (i % 10) * 0.1,
                stress_level=50 - (i % 10) * 2,
                nutrition_score=60 + (i % 10) * 2,
                physical_activity=0.5 + (i % 10) * 0.1,
                health_status='Good' if i % 3 == 0 else ('Average' if i % 3 == 1 else 'Poor')
            )
            db.session.add(health_data)
        db.session.commit()
        
        # 测试统计分析响应时间
        start_time = time.time()
        response = self.client.get('/analysis/statistics')
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        print(f"\n统计分析响应时间: {elapsed_time:.2f}秒")
        
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertTrue(result['success'])
        
        # 验证性能要求：≤3秒
        self.assertLessEqual(elapsed_time, 3.0,
                           f"统计分析应在3秒内完成，实际耗时{elapsed_time:.2f}秒")
        
        # 测试单指标趋势响应时间
        start_time = time.time()
        response = self.client.get('/analysis/single_indicator?indicator=sleep_duration')
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        print(f"单指标趋势响应时间: {elapsed_time:.2f}秒")
        self.assertLessEqual(elapsed_time, 3.0)
        
        # 测试关联分析响应时间
        start_time = time.time()
        response = self.client.get('/analysis/correlation?indicator1=sleep_duration&indicator2=stress_level')
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        print(f"关联分析响应时间: {elapsed_time:.2f}秒")
        self.assertLessEqual(elapsed_time, 3.0)

if __name__ == '__main__':
    unittest.main()










