from flask import Blueprint, request, jsonify, render_template
from flask_login import login_required, current_user
import pandas as pd
from datetime import datetime, timedelta
from app import db
from app.models import HealthData
from app.utils import HealthAssessmentModel

bp = Blueprint('analysis', __name__, url_prefix='/analysis')

@bp.route('/')
@login_required
def index():
    """分析页面"""
    return render_template('analysis/index.html')

@bp.route('/single_indicator', methods=['GET'])
@login_required
def single_indicator():
    """单指标趋势分析"""
    indicator = request.args.get('indicator', 'sleep_duration')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    # 构建查询
    query = HealthData.query.filter_by(user_id=current_user.id)
    
    if start_date:
        query = query.filter(HealthData.date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(HealthData.date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    query = query.order_by(HealthData.date)
    records = query.all()
    
    # 转换为DataFrame
    data = []
    for record in records:
        value = getattr(record, indicator, None)
        if value is not None:
            data.append({
                'date': record.date.isoformat(),
                'value': float(value)
            })
    
    return jsonify({
        'success': True,
        'data': data,
        'indicator': indicator
    })

@bp.route('/correlation', methods=['GET'])
@login_required
def correlation():
    """多指标关联分析"""
    indicator1 = request.args.get('indicator1', 'sleep_duration')
    indicator2 = request.args.get('indicator2', 'stress_level')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    # 构建查询
    query = HealthData.query.filter_by(user_id=current_user.id)
    
    if start_date:
        query = query.filter(HealthData.date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(HealthData.date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    records = query.all()
    
    # 准备数据
    data = []
    for record in records:
        val1 = getattr(record, indicator1, None)
        val2 = getattr(record, indicator2, None)
        if val1 is not None and val2 is not None:
            data.append({
                'x': float(val1),
                'y': float(val2),
                'date': record.date.isoformat(),
                'health_status': record.health_status
            })
    
    # 计算相关系数
    if len(data) > 1:
        df = pd.DataFrame(data)
        correlation = df['x'].corr(df['y'])
    else:
        correlation = None
    
    return jsonify({
        'success': True,
        'data': data,
        'indicator1': indicator1,
        'indicator2': indicator2,
        'correlation': correlation
    })

@bp.route('/assess', methods=['POST'])
@login_required
def assess():
    """智能健康评估"""
    try:
        data = request.get_json()
        
        # 使用评估模型
        model = HealthAssessmentModel()
        predicted_status = model.predict(data)
        
        return jsonify({
            'success': True,
            'predicted_status': predicted_status,
            'input_data': data
        })
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@bp.route('/train_model', methods=['POST'])
@login_required
def train_model():
    """训练评估模型（仅管理员）"""
    if current_user.role != 'admin':
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    try:
        # 获取所有带标签的数据
        records = HealthData.query.filter(
            HealthData.health_status.isnot(None),
            HealthData.health_status != ''
        ).all()
        
        if len(records) < 10:
            return jsonify({
                'success': False,
                'message': '训练数据不足，至少需要10条带标签的记录'
            }), 400
        
        # 转换为DataFrame
        data_list = [record.to_dict() for record in records]
        df = pd.DataFrame(data_list)
        
        # 训练模型
        model = HealthAssessmentModel()
        result = model.train(df)
        
        return jsonify({
            'success': True,
            'message': '模型训练成功',
            'train_accuracy': result['train_accuracy'],
            'test_accuracy': result['test_accuracy']
        })
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@bp.route('/statistics', methods=['GET'])
@login_required
def statistics():
    """统计分析"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = HealthData.query.filter_by(user_id=current_user.id)
    
    if start_date:
        query = query.filter(HealthData.date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(HealthData.date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    records = query.all()
    
    if not records:
        return jsonify({
            'success': True,
            'statistics': {}
        })
    
    # 转换为DataFrame
    data_list = [record.to_dict() for record in records]
    df = pd.DataFrame(data_list)
    
    # 计算统计信息
    stats = {}
    numeric_columns = ['physical_activity', 'steps', 'nutrition_score', 'calories',
                      'sleep_duration', 'sleep_quality', 'stress_level', 'heart_rate']
    
    for col in numeric_columns:
        if col in df.columns:
            stats[col] = {
                'mean': float(df[col].mean()) if pd.notna(df[col].mean()) else None,
                'median': float(df[col].median()) if pd.notna(df[col].median()) else None,
                'std': float(df[col].std()) if pd.notna(df[col].std()) else None,
                'min': float(df[col].min()) if pd.notna(df[col].min()) else None,
                'max': float(df[col].max()) if pd.notna(df[col].max()) else None
            }
    
    # 健康状态分布
    if 'health_status' in df.columns and df['health_status'].notna().any():
        status_counts = df['health_status'].value_counts().to_dict()
        stats['health_status_distribution'] = status_counts
    
    return jsonify({
        'success': True,
        'statistics': stats,
        'total_records': len(records)
    })


