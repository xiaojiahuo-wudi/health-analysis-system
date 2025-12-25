from flask import Blueprint, request, jsonify, render_template, flash, redirect, url_for
from flask_login import login_required, current_user
import pandas as pd
import os
from datetime import datetime
from werkzeug.utils import secure_filename
from app import db
from app.models import HealthData, User
from config import Config

bp = Blueprint('data', __name__, url_prefix='/data')

def allowed_file(filename):
    """检查文件扩展名是否允许"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

@bp.route('/')
@login_required
def index():
    """数据管理页面"""
    return render_template('data/index.html')

@bp.route('/upload', methods=['POST'])
@login_required
def upload():
    """上传Excel文件"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': '未选择文件'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': '未选择文件'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{filename}"
        filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        try:
            # 读取Excel文件
            df = pd.read_excel(filepath)
            
            # 列名映射（支持常见的列名变体）
            column_mapping = {
                'date': ['date', '日期', 'Date', 'DATE'],
                'physical_activity': ['physical_activity', '运动时长', '运动', 'activity', 'Activity'],
                'steps': ['steps', '步数', 'Steps', 'STEPS'],
                'nutrition_score': ['nutrition_score', '营养评分', '营养', 'nutrition', 'Nutrition'],
                'calories': ['calories', '卡路里', 'Calories', 'CALORIES'],
                'sleep_duration': ['sleep_duration', '睡眠时长', '睡眠', 'sleep', 'Sleep'],
                'sleep_quality': ['sleep_quality', '睡眠质量', 'sleep_quality_score'],
                'stress_level': ['stress_level', '压力水平', '压力', 'stress', 'Stress'],
                'heart_rate': ['heart_rate', '心率', 'heartrate'],
                'health_status': ['health_status', '健康状态', '状态', 'status', 'Status']
            }
            
            # 标准化列名
            df.columns = df.columns.str.strip()
            for standard_name, variants in column_mapping.items():
                for variant in variants:
                    if variant in df.columns:
                        df.rename(columns={variant: standard_name}, inplace=True)
                        break
            
            # 处理日期列
            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'], errors='coerce')
            else:
                return jsonify({'success': False, 'message': 'Excel文件中缺少日期列'}), 400
            
            # 批量插入数据
            count = 0
            for _, row in df.iterrows():
                if pd.isna(row.get('date')):
                    continue
                
                health_data = HealthData(
                    user_id=current_user.id,
                    date=row['date'].date() if hasattr(row['date'], 'date') else row['date'],
                    physical_activity=float(row.get('physical_activity', 0)) if pd.notna(row.get('physical_activity')) else None,
                    steps=int(row.get('steps', 0)) if pd.notna(row.get('steps')) else None,
                    nutrition_score=float(row.get('nutrition_score', 0)) if pd.notna(row.get('nutrition_score')) else None,
                    calories=float(row.get('calories', 0)) if pd.notna(row.get('calories')) else None,
                    sleep_duration=float(row.get('sleep_duration', 0)) if pd.notna(row.get('sleep_duration')) else None,
                    sleep_quality=float(row.get('sleep_quality', 0)) if pd.notna(row.get('sleep_quality')) else None,
                    stress_level=float(row.get('stress_level', 0)) if pd.notna(row.get('stress_level')) else None,
                    heart_rate=int(row.get('heart_rate', 0)) if pd.notna(row.get('heart_rate')) else None,
                    health_status=row.get('health_status', None) if pd.notna(row.get('health_status')) else None
                )
                db.session.add(health_data)
                count += 1
            
            db.session.commit()
            
            # 删除临时文件
            os.remove(filepath)
            
            return jsonify({
                'success': True,
                'message': f'成功导入 {count} 条记录'
            })
        
        except Exception as e:
            db.session.rollback()
            if os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({'success': False, 'message': f'导入失败: {str(e)}'}), 500
    
    return jsonify({'success': False, 'message': '不支持的文件格式'}), 400

@bp.route('/list', methods=['GET'])
@login_required
def list_data():
    """获取数据列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    if current_user.role == 'admin':
        query = HealthData.query
    else:
        query = HealthData.query.filter_by(user_id=current_user.id)
    
    query = query.order_by(HealthData.date.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    data = [item.to_dict() for item in pagination.items]
    
    return jsonify({
        'success': True,
        'data': data,
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    })

@bp.route('/add', methods=['POST'])
@login_required
def add():
    """添加单条记录"""
    try:
        data = request.get_json()
        
        health_data = HealthData(
            user_id=current_user.id,
            date=datetime.strptime(data['date'], '%Y-%m-%d').date(),
            physical_activity=data.get('physical_activity'),
            steps=data.get('steps'),
            nutrition_score=data.get('nutrition_score'),
            calories=data.get('calories'),
            sleep_duration=data.get('sleep_duration'),
            sleep_quality=data.get('sleep_quality'),
            stress_level=data.get('stress_level'),
            heart_rate=data.get('heart_rate'),
            health_status=data.get('health_status')
        )
        
        db.session.add(health_data)
        db.session.commit()
        
        return jsonify({'success': True, 'message': '添加成功', 'data': health_data.to_dict()})
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 400

@bp.route('/update/<int:id>', methods=['PUT'])
@login_required
def update(id):
    """更新记录"""
    health_data = HealthData.query.get_or_404(id)
    
    # 权限检查
    if current_user.role != 'admin' and health_data.user_id != current_user.id:
        return jsonify({'success': False, 'message': '无权访问'}), 403
    
    try:
        data = request.get_json()
        
        if 'date' in data:
            health_data.date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        if 'physical_activity' in data:
            health_data.physical_activity = data['physical_activity']
        if 'steps' in data:
            health_data.steps = data['steps']
        if 'nutrition_score' in data:
            health_data.nutrition_score = data['nutrition_score']
        if 'calories' in data:
            health_data.calories = data['calories']
        if 'sleep_duration' in data:
            health_data.sleep_duration = data['sleep_duration']
        if 'sleep_quality' in data:
            health_data.sleep_quality = data['sleep_quality']
        if 'stress_level' in data:
            health_data.stress_level = data['stress_level']
        if 'heart_rate' in data:
            health_data.heart_rate = data['heart_rate']
        if 'health_status' in data:
            health_data.health_status = data['health_status']
        
        db.session.commit()
        
        return jsonify({'success': True, 'message': '更新成功', 'data': health_data.to_dict()})
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 400

@bp.route('/delete/<int:id>', methods=['DELETE'])
@login_required
def delete(id):
    """删除记录"""
    health_data = HealthData.query.get_or_404(id)
    
    # 权限检查
    if current_user.role != 'admin' and health_data.user_id != current_user.id:
        return jsonify({'success': False, 'message': '无权访问'}), 403
    
    try:
        db.session.delete(health_data)
        db.session.commit()
        return jsonify({'success': True, 'message': '删除成功'})
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 400


