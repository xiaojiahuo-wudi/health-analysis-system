"""测试大屏API是否能正常工作"""
from app import create_app, db
from app.models import User, HealthData
from datetime import datetime, timedelta
import json

app = create_app()

with app.app_context():
    # 检查数据库中的数据
    user_count = User.query.count()
    data_count = HealthData.query.count()
    
    print(f"用户数量: {user_count}")
    print(f"健康数据记录数量: {data_count}")
    
    # 检查是否有最近30天的数据
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=29)
    recent_data = HealthData.query.filter(
        HealthData.date >= start_date,
        HealthData.date <= end_date
    ).count()
    
    print(f"最近30天的数据: {recent_data} 条")
    
    # 测试API端点（需要模拟登录）
    with app.test_client() as client:
        # 先登录
        user = User.query.first()
        if user:
            print(f"\n使用用户 '{user.username}' 进行测试")
            # 登录
            response = client.post('/auth/login', data={
                'username': user.username,
                'password': 'admin123'  # 假设密码
            }, follow_redirects=True)
            
            # 测试API
            response = client.get('/api/bigscreen/overall')
            print(f"\nAPI响应状态码: {response.status_code}")
            
            if response.status_code == 200:
                data = json.loads(response.data)
                print(f"API响应成功: {data.get('success')}")
                print(f"有数据: {data.get('has_data')}")
                if data.get('data'):
                    print(f"返回的数据键: {list(data['data'].keys())}")
            else:
                print(f"API错误: {response.data.decode()}")
        else:
            print("没有找到用户，无法测试API")







