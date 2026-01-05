from flask import Blueprint, request, jsonify, render_template
from flask_login import login_required, current_user
import pandas as pd
from datetime import datetime, timedelta
from app import db
from app.models import HealthData, User
from app.utils import HealthAssessmentModel

bp = Blueprint('analysis', __name__, url_prefix='/analysis')

@bp.route('/')
@login_required
def index():
    """分析页面"""
    return render_template('analysis/index.html')

@bp.route('/my_data_page')
@login_required
def my_data_page():
    """我的数据页面（独立页面）"""
    return render_template('analysis/my_data.html')

@bp.route('/single_indicator', methods=['GET'])
@login_required
def single_indicator():
    """单指标趋势分析"""
    indicator = request.args.get('indicator', 'sleep_duration')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    # 构建查询
    query = HealthData.query.filter_by(user_id=current_user.id)
    
    # 如果没有指定日期范围，默认查询最近7天的数据
    if not start_date or not end_date:
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=6)  # 最近7天
        query = query.filter(HealthData.date >= start_date, HealthData.date <= end_date)
    else:
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        query = query.filter(HealthData.date >= start_date, HealthData.date <= end_date)
    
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
    
    # 如果没有指定日期范围，默认查询最近7天的数据
    if not start_date or not end_date:
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=6)  # 最近7天
        query = query.filter(HealthData.date >= start_date, HealthData.date <= end_date)
    else:
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        query = query.filter(HealthData.date >= start_date, HealthData.date <= end_date)
    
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

@bp.route('/assessment')
@login_required
def assessment():
    """智能健康评估页面"""
    return render_template('analysis/assessment.html')

@bp.route('/user_records', methods=['GET'])
@login_required
def user_records():
    """获取用户的历史健康数据记录列表"""
    try:
        # 获取日期范围参数
        start_date_param = request.args.get('start_date')
        end_date_param = request.args.get('end_date')
        
        query = HealthData.query.filter_by(user_id=current_user.id)
        
        # 如果指定了日期范围
        if start_date_param and end_date_param:
            start_date = datetime.strptime(start_date_param, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_param, '%Y-%m-%d').date()
            query = query.filter(HealthData.date >= start_date, HealthData.date <= end_date)
        else:
            # 默认获取最近30天的记录
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=30)
            query = query.filter(HealthData.date >= start_date)
        
        records = query.order_by(HealthData.date.desc()).limit(200).all()
        
        # 转换为列表
        records_list = []
        for record in records:
            records_list.append({
                'id': record.id,
                'date': record.date.isoformat() if record.date else None,
                'health_status': record.health_status,
                'overall_health_score': record.overall_health_score,
                'data': record.to_dict()
            })
        
        return jsonify({
            'success': True,
            'records': records_list
        })
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@bp.route('/batch_assess', methods=['POST'])
@login_required
def batch_assess():
    """批量综合评分"""
    try:
        data = request.get_json()
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        assess_all = data.get('assess_all', False)  # 是否评估所有数据
        
        # 查询数据
        # 管理员可以评估所有用户的数据，普通用户只能评估自己的
        user_id_filter = data.get('user_id')
        if current_user.role == 'admin':
            query = HealthData.query
            if user_id_filter:
                query = query.filter_by(user_id=user_id_filter)
        else:
            query = HealthData.query.filter_by(user_id=current_user.id)
        
        # 如果是一键评分所有数据，不限制日期范围
        if assess_all:
            records = query.order_by(HealthData.date).all()
            if records:
                # 自动获取日期范围用于返回结果
                dates = [r.date for r in records if r.date]
                if dates:
                    start_date = min(dates).isoformat()
                    end_date = max(dates).isoformat()
        else:
            # 需要日期范围
            if not start_date or not end_date:
                return jsonify({'success': False, 'message': '请提供开始日期和结束日期'}), 400
            
            # 解析日期
            start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            records = query.filter(HealthData.date >= start_date_obj, HealthData.date <= end_date_obj)\
                .order_by(HealthData.date)\
                .all()
        
        if not records:
            return jsonify({'success': False, 'message': '所选时间段内没有数据'}), 400
        
        # 使用公式计算综合评分
        # Health Score = 0.2 × Physical_Activity + 5 × Nutrition_Score + 3 × Sleep_Hours 
        #                + 5 × Hydration + 2 × Mindfulness - 2 × Stress_Level 
        #                - 1.5 × Alcohol - 1.5 × Smoking - 1.2 × (BMI - 22)
        
        results = []
        total_scores = []
        level_counts = {'优秀': 0, '良好': 0, '一般': 0, '较差': 0}
        
        for record in records:
            record_data = record.to_dict()
            
            # 使用公式计算综合评分
            overall_score = 0.0
            score_details = []
            
            # 1. Physical_Activity (分钟) - 系数: 0.2
            physical_activity = record_data.get('physical_activity')
            if physical_activity is not None and physical_activity != '':
                physical_activity = float(physical_activity)
                contribution = 0.2 * physical_activity
                overall_score += contribution
                score_details.append({
                    'indicator': '体力活动时长',
                    'value': physical_activity,
                    'score': round(contribution, 1)
                })
            
            # 2. Nutrition_Score (0-10分) - 系数: 5
            # 数据库存储0-100，需要转换为0-10
            nutrition_score = record_data.get('nutrition_score')
            if nutrition_score is not None and nutrition_score != '':
                nutrition_score = float(nutrition_score)
                nutrition_score_normalized = nutrition_score / 10.0  # 转换为0-10
                contribution = 5 * nutrition_score_normalized
                overall_score += contribution
                score_details.append({
                    'indicator': '营养评分',
                    'value': nutrition_score,
                    'score': round(contribution, 1)
                })
            
            # 3. Sleep_Hours (小时) - 系数: 3
            sleep_duration = record_data.get('sleep_duration')
            if sleep_duration is not None and sleep_duration != '':
                sleep_duration = float(sleep_duration)
                contribution = 3 * sleep_duration
                overall_score += contribution
                score_details.append({
                    'indicator': '睡眠时长',
                    'value': sleep_duration,
                    'score': round(contribution, 1)
                })
            
            # 4. Hydration (升) - 系数: 5
            water_intake = record_data.get('water_intake')
            if water_intake is not None and water_intake != '':
                water_intake = float(water_intake)
                contribution = 5 * water_intake
                overall_score += contribution
                score_details.append({
                    'indicator': '水分摄入',
                    'value': water_intake,
                    'score': round(contribution, 1)
                })
            
            # 5. Mindfulness (分钟) - 系数: 2
            # 数据库存储0-100，需要转换为0-60分钟
            mindfulness = record_data.get('mindfulness')
            if mindfulness is not None and mindfulness != '':
                mindfulness = float(mindfulness)
                mindfulness_minutes = mindfulness * 0.6  # 转换为0-60分钟
                contribution = 2 * mindfulness_minutes
                overall_score += contribution
                score_details.append({
                    'indicator': '正念',
                    'value': mindfulness,
                    'score': round(contribution, 1)
                })
            
            # 6. Stress_Level (1-10分) - 系数: -2 (负值)
            # 数据库存储0-100，需要转换为1-10
            stress_level = record_data.get('stress_level')
            if stress_level is not None and stress_level != '':
                stress_level = float(stress_level)
                stress_level_normalized = (stress_level / 100.0 * 9) + 1  # 转换为1-10
                contribution = -2 * stress_level_normalized
                overall_score += contribution
                score_details.append({
                    'indicator': '压力水平',
                    'value': stress_level,
                    'score': round(contribution, 1)
                })
            
            # 7. Alcohol (单位/周) - 系数: -1.5 (负值)
            # 数据库存储单位/天，需要转换为单位/周
            alcohol = record_data.get('alcohol')
            if alcohol is not None and alcohol != '':
                alcohol = float(alcohol)
                alcohol_weekly = alcohol * 7  # 转换为单位/周
                contribution = -1.5 * alcohol_weekly
                overall_score += contribution
                score_details.append({
                    'indicator': '酒精',
                    'value': alcohol,
                    'score': round(contribution, 1)
                })
            
            # 8. Smoking (支/天) - 系数: -1.5 (负值)
            smoking = record_data.get('smoking')
            if smoking is not None and smoking != '':
                smoking = float(smoking)
                contribution = -1.5 * smoking
                overall_score += contribution
                score_details.append({
                    'indicator': '吸烟',
                    'value': smoking,
                    'score': round(contribution, 1)
                })
            
            # 9. BMI - 系数: -1.2 × (BMI - 22) (负值)
            bmi = record_data.get('bmi')
            if bmi is not None and bmi != '':
                bmi = float(bmi)
                contribution = -1.2 * (bmi - 22)
                overall_score += contribution
                score_details.append({
                    'indicator': 'BMI',
                    'value': bmi,
                    'score': round(contribution, 1)
                })
            
            # 四舍五入到1位小数
            overall_score = round(overall_score, 1)
            total_scores.append(overall_score)
            
            # 确定健康等级
            if overall_score >= 80:
                health_level = '优秀'
                health_status = 'Good'
            elif overall_score >= 60:
                health_level = '良好'
                health_status = 'Average'
            elif overall_score >= 40:
                health_level = '一般'
                health_status = 'Average'
            else:
                health_level = '较差'
                health_status = 'Poor'
            
            level_counts[health_level] += 1
            
            # 保存综合评分到数据库
            record.comprehensive_score = overall_score
            record.health_status = health_status  # 同时更新健康状态
            
            results.append({
                'id': record.id,
                'date': record.date.isoformat() if record.date else None,
                'overall_score': overall_score,
                'health_level': health_level,
                'health_status': health_status,
                'original_status': record.health_status,
                'data': record_data,
                'score_details': score_details
            })
        
        # 批量提交所有评分到数据库（提高效率）
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            print(f"保存评分到数据库失败: {e}")
            return jsonify({'success': False, 'message': f'保存评分失败: {str(e)}'}), 500
        
        # 计算平均分
        avg_score = round(sum(total_scores) / len(total_scores), 1) if total_scores else 0
        
        # 如果没有日期范围（assess_all模式），从记录中获取
        if not start_date or not end_date:
            if records:
                dates = [r.date for r in records if r.date]
                if dates:
                    start_date = min(dates).isoformat()
                    end_date = max(dates).isoformat()
        
        return jsonify({
            'success': True,
            'results': results,
            'total': len(results),
            'level_count': level_counts,
            'avg_score': avg_score,
            'start_date': start_date if start_date else '',
            'end_date': end_date if end_date else ''
        })
    
    except Exception as e:
        import traceback
        print(f"批量评估错误: {e}")
        print(traceback.format_exc())
        return jsonify({'success': False, 'message': str(e)}), 400

@bp.route('/assess', methods=['POST'])
@login_required
def assess():
    """综合健康评分"""
    try:
        data = request.get_json()
        save_to_db = data.get('save_to_db', False)  # 是否保存到数据库
        record_date = data.get('date')  # 记录日期
        
        # 使用公式计算健康评分
        # Health Score = 0.2 × Physical_Activity + 5 × Nutrition_Score + 3 × Sleep_Hours 
        #                + 5 × Hydration + 2 × Mindfulness - 2 × Stress_Level 
        #                - 1.5 × Alcohol - 1.5 × Smoking - 1.2 × (BMI - 22)
        
        score_details = []
        overall_score = 0.0
        
        # 指标名称映射
        indicator_names = {
            'physical_activity': '体力活动时长',
            'nutrition_score': '营养评分',
            'sleep_duration': '睡眠时长',
            'stress_level': '压力水平',
            'mindfulness': '正念',
            'water_intake': '水分摄入',
            'bmi': 'BMI',
            'alcohol': '酒精',
            'smoking': '吸烟'
        }
        
        # 1. Physical_Activity (分钟) - 系数: 0.2
        physical_activity = data.get('physical_activity')
        if physical_activity is not None and physical_activity != '':
            physical_activity = float(physical_activity)
            contribution = 0.2 * physical_activity
            overall_score += contribution
            score_details.append({
                'indicator': indicator_names.get('physical_activity', '体力活动时长'),
                'value': physical_activity,
                'score': round(contribution, 1),
                'max_score': None,
                'level': '优秀' if physical_activity >= 30 else ('良好' if physical_activity >= 18 else '一般'),
                'standard': 'WHO建议每天至少30分钟中等强度运动',
                'unit': '分钟/天'
            })
        
        # 2. Nutrition_Score (0-10分) - 系数: 5
        # 数据库存储0-100，需要转换为0-10
        nutrition_score = data.get('nutrition_score')
        if nutrition_score is not None and nutrition_score != '':
            nutrition_score = float(nutrition_score)
            nutrition_score_normalized = nutrition_score / 10.0  # 转换为0-10
            contribution = 5 * nutrition_score_normalized
            overall_score += contribution
            score_details.append({
                'indicator': indicator_names.get('nutrition_score', '营养评分'),
                'value': nutrition_score,
                'score': round(contribution, 1),
                'max_score': None,
                'level': '优秀' if nutrition_score >= 80 else ('良好' if nutrition_score >= 60 else '一般'),
                'standard': '中国营养学会推荐营养评分标准',
                'unit': '分（0-100）'
            })
        
        # 3. Sleep_Hours (小时) - 系数: 3
        sleep_duration = data.get('sleep_duration')
        if sleep_duration is not None and sleep_duration != '':
            sleep_duration = float(sleep_duration)
            contribution = 3 * sleep_duration
            overall_score += contribution
            score_details.append({
                'indicator': indicator_names.get('sleep_duration', '睡眠时长'),
                'value': sleep_duration,
                'score': round(contribution, 1),
                'max_score': None,
                'level': '优秀' if 7 <= sleep_duration <= 9 else ('良好' if 6 <= sleep_duration <= 10 else '一般'),
                'standard': 'WHO建议成人每天睡眠7-9小时',
                'unit': '小时/天'
            })
        
        # 4. Hydration (升) - 系数: 5
        water_intake = data.get('water_intake')
        if water_intake is not None and water_intake != '':
            water_intake = float(water_intake)
            contribution = 5 * water_intake
            overall_score += contribution
            score_details.append({
                'indicator': indicator_names.get('water_intake', '水分摄入'),
                'value': water_intake,
                'score': round(contribution, 1),
                'max_score': None,
                'level': '优秀' if water_intake >= 2.0 else ('良好' if water_intake >= 1.5 else '一般'),
                'standard': '中国营养学会建议成人每天饮水1.5-2.0升',
                'unit': '升/天'
            })
        
        # 5. Mindfulness (分钟) - 系数: 2
        # 数据库存储0-100，需要转换为0-60分钟
        mindfulness = data.get('mindfulness')
        if mindfulness is not None and mindfulness != '':
            mindfulness = float(mindfulness)
            mindfulness_minutes = mindfulness * 0.6  # 转换为分钟
            contribution = 2 * mindfulness_minutes
            overall_score += contribution
            score_details.append({
                'indicator': indicator_names.get('mindfulness', '正念'),
                'value': mindfulness,
                'score': round(contribution, 1),
                'max_score': None,
                'level': '优秀' if mindfulness >= 80 else ('良好' if mindfulness >= 60 else '一般'),
                'standard': '正念评分标准',
                'unit': '分（0-100）'
            })
        
        # 6. Stress_Level (1-10分) - 系数: -2 (负值，越低越好)
        # 数据库存储0-100，需要转换为1-10
        stress_level = data.get('stress_level')
        if stress_level is not None and stress_level != '':
            stress_level = float(stress_level)
            stress_level_normalized = (stress_level / 100.0 * 9) + 1  # 转换为1-10
            contribution = -2 * stress_level_normalized
            overall_score += contribution
            score_details.append({
                'indicator': indicator_names.get('stress_level', '压力水平'),
                'value': stress_level,
                'score': round(contribution, 1),
                'max_score': None,
                'level': '优秀' if stress_level <= 30 else ('良好' if stress_level <= 50 else '一般'),
                'standard': '压力水平越低越好（0-100分）',
                'unit': '分（0-100）'
            })
        
        # 7. Alcohol (单位/周) - 系数: -1.5 (负值，越少越好)
        # 数据库存储单位/天，需要转换为单位/周
        alcohol = data.get('alcohol')
        if alcohol is not None and alcohol != '':
            alcohol = float(alcohol)
            alcohol_weekly = alcohol * 7  # 转换为单位/周
            contribution = -1.5 * alcohol_weekly
            overall_score += contribution
            score_details.append({
                'indicator': indicator_names.get('alcohol', '酒精'),
                'value': alcohol,
                'score': round(contribution, 1),
                'max_score': None,
                'level': '优秀' if alcohol == 0 else ('良好' if alcohol <= 1 else '一般'),
                'standard': 'WHO建议限制酒精摄入，最好不饮酒',
                'unit': '单位/天'
            })
        
        # 8. Smoking (支/天) - 系数: -1.5 (负值，越少越好)
        smoking = data.get('smoking')
        if smoking is not None and smoking != '':
            smoking = float(smoking)
            contribution = -1.5 * smoking
            overall_score += contribution
            score_details.append({
                'indicator': indicator_names.get('smoking', '吸烟'),
                'value': smoking,
                'score': round(contribution, 1),
                'max_score': None,
                'level': '优秀' if smoking == 0 else ('良好' if smoking <= 1 else '一般'),
                'standard': 'WHO建议完全戒烟',
                'unit': '支/天'
            })
        
        # 9. BMI - 系数: -1.2 × (BMI - 22) (负值，偏离22越多扣分越多)
        bmi = data.get('bmi')
        if bmi is not None and bmi != '':
            bmi = float(bmi)
            contribution = -1.2 * (bmi - 22)
            overall_score += contribution
            score_details.append({
                'indicator': indicator_names.get('bmi', 'BMI'),
                'value': bmi,
                'score': round(contribution, 1),
                'max_score': None,
                'level': '优秀' if 18.5 <= bmi <= 24.9 else ('良好' if 16 <= bmi <= 30 else '一般'),
                'standard': 'WHO BMI标准：18.5-24.9为正常范围',
                'unit': ''
            })
        
        # 四舍五入到1位小数
        overall_score = round(overall_score, 1)
        
        # 确定健康等级
        if overall_score >= 80:
            health_level = '优秀'
            health_status = 'Good'
            message = '恭喜！您的综合健康评分优秀，请继续保持良好的生活习惯。'
        elif overall_score >= 60:
            health_level = '良好'
            health_status = 'Average'
            message = '您的综合健康评分良好，建议继续改善，争取达到优秀水平。'
        elif overall_score >= 40:
            health_level = '一般'
            health_status = 'Average'
            message = '您的综合健康评分一般，建议改善生活习惯，提升健康水平。'
        else:
            health_level = '较差'
            health_status = 'Poor'
            message = '您的综合健康评分需要关注，建议咨询专业医生并积极改善生活习惯。'
        
        # 如果请求保存到数据库
        saved_record_id = None
        save_to_db = data.get('save_to_db', False)
        record_date = data.get('date')
        
        if save_to_db and record_date:
            try:
                from datetime import datetime as dt
                date_obj = dt.strptime(record_date, '%Y-%m-%d').date()
                
                # 查找或创建该日期的健康记录
                record = HealthData.query.filter_by(
                    user_id=current_user.id,
                    date=date_obj
                ).first()
                
                if record:
                    # 更新现有记录的综合评分和健康状态
                    record.comprehensive_score = overall_score
                    record.health_status = health_status
                else:
                    # 创建新记录
                    from app.models import generate_user_health_id
                    record = HealthData(
                        user_id=current_user.id,
                        user_health_id=generate_user_health_id(),
                        date=date_obj,
                        comprehensive_score=overall_score,
                        health_status=health_status,
                        physical_activity=float(data.get('physical_activity', 0)) if data.get('physical_activity') else None,
                        nutrition_score=float(data.get('nutrition_score', 0)) if data.get('nutrition_score') else None,
                        sleep_duration=float(data.get('sleep_duration', 0)) if data.get('sleep_duration') else None,
                        stress_level=float(data.get('stress_level', 0)) if data.get('stress_level') else None,
                        mindfulness=float(data.get('mindfulness', 0)) if data.get('mindfulness') else None,
                        water_intake=float(data.get('water_intake', 0)) if data.get('water_intake') else None,
                        bmi=float(data.get('bmi', 0)) if data.get('bmi') else None,
                        alcohol=float(data.get('alcohol', 0)) if data.get('alcohol') else None,
                        smoking=int(data.get('smoking', 0)) if data.get('smoking') else None
                    )
                    db.session.add(record)
                
                db.session.commit()
                saved_record_id = record.id
                print(f"✅ 成功保存综合评分到数据库: 用户ID={current_user.id}, 日期={record_date}, 评分={overall_score}, 状态={health_status}")
            except Exception as e:
                db.session.rollback()
                import traceback
                print(f"❌ 保存评分到数据库失败: {e}")
                print(traceback.format_exc())
        
        return jsonify({
            'success': True,
            'overall_score': overall_score,
            'total_score': overall_score,  # 使用新公式，total_score就是overall_score
            'max_total_score': None,  # 新公式没有最大分
            'health_level': health_level,
            'health_status': health_status,
            'message': message,
            'score_details': score_details,
            'input_data': data,
            'saved': save_to_db and saved_record_id is not None,
            'record_id': saved_record_id
        })
    
    except Exception as e:
        import traceback
        print(f"评估错误: {e}")
        print(traceback.format_exc())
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

@bp.route('/batch_predict', methods=['POST'])
@login_required
def batch_predict():
    """批量模型预测（仅管理员）"""
    if current_user.role != 'admin':
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    try:
        data = request.get_json() or {}
        # 获取参数：是否覆盖已有预测、日期范围、用户ID
        overwrite = data.get('overwrite', False)  # 是否覆盖已有预测
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        user_id = data.get('user_id')
        
        # 构建查询
        query = HealthData.query
        
        # 如果指定了用户ID，只查询该用户的数据
        if user_id:
            query = query.filter_by(user_id=user_id)
        
        # 如果指定了日期范围
        if start_date and end_date:
            start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(HealthData.date >= start_date_obj, HealthData.date <= end_date_obj)
        
        # 如果不需要覆盖，只查询没有健康状态的记录
        if not overwrite:
            query = query.filter(
                (HealthData.health_status.is_(None)) | (HealthData.health_status == '')
            )
        
        records = query.all()
        
        if len(records) == 0:
            if overwrite:
                return jsonify({
                    'success': False,
                    'message': '所选范围内没有数据'
                }), 400
            else:
                return jsonify({
                    'success': False,
                    'message': '没有需要预测的数据（所有数据都已评估）。如需重新预测，请选择"覆盖已有预测"选项。'
                }), 400
        
        # 加载模型
        model = HealthAssessmentModel()
        if not model.load_model():
            return jsonify({
                'success': False,
                'message': '模型未训练，请先训练模型'
            }), 400
        
        # 批量预测
        predicted_count = 0
        skipped_count = 0
        for record in records:
            try:
                # 准备数据
                data_dict = record.to_dict()
                # 预测健康状态
                predicted_status = model.predict(data_dict)
                if predicted_status:
                    record.health_status = predicted_status
                    predicted_count += 1
                else:
                    skipped_count += 1
            except Exception as e:
                print(f"预测记录 {record.id} 时出错: {e}")
                skipped_count += 1
                continue
        
        # 提交更改
        db.session.commit()
        
        message = f'批量预测完成，共预测 {predicted_count} 条记录'
        if skipped_count > 0:
            message += f'，跳过 {skipped_count} 条记录'
        
        return jsonify({
            'success': True,
            'message': message,
            'count': predicted_count,
            'skipped': skipped_count,
            'total': len(records)
        })
    
    except Exception as e:
        db.session.rollback()
        import traceback
        print(f"批量预测错误: {e}")
        print(traceback.format_exc())
        return jsonify({'success': False, 'message': str(e)}), 500

@bp.route('/statistics', methods=['GET'])
@login_required
def statistics():
    """统计分析"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = HealthData.query.filter_by(user_id=current_user.id)
    
    # 如果没有指定日期范围，默认查询最近7天的数据
    if not start_date or not end_date:
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=6)  # 最近7天
        query = query.filter(HealthData.date >= start_date, HealthData.date <= end_date)
    else:
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        query = query.filter(HealthData.date >= start_date, HealthData.date <= end_date)
    
    records = query.all()
    
    if not records:
        return jsonify({
            'success': True,
            'statistics': {}
        })
    
    # 转换为DataFrame
    data_list = [record.to_dict() for record in records]
    df = pd.DataFrame(data_list)
    
    # 计算统计信息（仅包含数据表格中显示的字段）
    stats = {}
    numeric_columns = [
        # 运动指标
        'physical_activity',
        # 营养指标
        'nutrition_score',
        # 睡眠指标
        'sleep_duration',
        # 其他健康指标
        'stress_level', 'mindfulness', 'water_intake',
        'bmi', 'alcohol', 'smoking', 'overall_health_score'
    ]
    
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

# ========== 用户数据管理功能（普通用户管理自己的数据） ==========

@bp.route('/my_data', methods=['GET'])
@login_required
def my_data_list():
    """获取数据列表（管理员可查看所有用户，普通用户只能查看自己的）"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    user_id = request.args.get('user_id', type=int)
    user_health_id = request.args.get('user_health_id', type=str)  # 新增：用户健康ID搜索
    
    # 构建查询
    if current_user.role == 'admin':
        # 管理员可以查看所有用户的数据
        if user_id:
            query = HealthData.query.filter_by(user_id=user_id)
        elif user_health_id:
            # 按用户健康ID搜索（支持部分匹配）
            query = HealthData.query.filter(HealthData.user_health_id.like(f'%{user_health_id}%'))
        else:
            query = HealthData.query
    else:
        # 普通用户只能查看自己的数据
        query = HealthData.query.filter_by(user_id=current_user.id)
        # 普通用户也可以按用户健康ID搜索（但只能搜索自己的数据）
        if user_health_id:
            query = query.filter(HealthData.user_health_id.like(f'%{user_health_id}%'))
    
    query = query.order_by(HealthData.date.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    # 获取数据并包含用户名信息
    data = []
    try:
        for item in pagination.items:
            try:
                item_dict = item.to_dict()
                # 添加用户名信息
                if item.user:
                    item_dict['username'] = item.user.username
                else:
                    item_dict['username'] = f'用户#{item.user_id}'
                data.append(item_dict)
            except Exception as e:
                import traceback
                print(f"转换数据项失败 (ID: {item.id}): {e}")
                print(traceback.format_exc())
                # 跳过有问题的记录，继续处理其他记录
                continue
    except Exception as e:
        import traceback
        print(f"获取数据列表失败: {e}")
        print(traceback.format_exc())
        return jsonify({
            'success': False,
            'message': f'获取数据失败: {str(e)}'
        }), 500
    
    return jsonify({
        'success': True,
        'data': data,
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    })

@bp.route('/my_data/users', methods=['GET'])
@login_required
def get_users_for_data():
    """获取用户列表（管理员可查看所有用户，普通用户只能看到自己）"""
    try:
        if current_user.role == 'admin':
            users = User.query.order_by(User.username).all()
        else:
            users = [current_user]
        
        users_data = [{
            'id': user.id,
            'username': user.username,
            'email': user.email
        } for user in users]
        
        return jsonify({
            'success': True,
            'users': users_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@bp.route('/my_data/add', methods=['POST'])
@login_required
def my_data_add():
    """添加单条记录（管理员可指定用户，普通用户只能添加自己的数据）"""
    try:
        data = request.get_json()
        
        # 确定目标用户ID
        if current_user.role == 'admin':
            # 管理员可以指定用户ID
            target_user_id = data.get('user_id', current_user.id)
            target_user = User.query.get(target_user_id)
            if not target_user:
                return jsonify({'success': False, 'message': '指定的用户不存在'}), 400
            final_user_id = target_user_id
        else:
            # 普通用户只能添加自己的数据
            final_user_id = current_user.id
        
        # 辅助函数：安全转换数值
        def safe_float(value):
            if value is None or value == '':
                return None
            try:
                return float(value) if value is not None else None
            except (ValueError, TypeError):
                return None
        
        def safe_int(value):
            if value is None or value == '':
                return None
            try:
                return int(float(value)) if value is not None else None
            except (ValueError, TypeError):
                return None
        
        from app.models import generate_user_health_id
        health_data = HealthData(
            user_id=final_user_id,
            user_health_id=generate_user_health_id(),
            date=datetime.strptime(data['date'], '%Y-%m-%d').date(),
            # 运动指标
            physical_activity=safe_float(data.get('physical_activity')),
            steps=safe_int(data.get('steps')),
            aerobic_exercise=safe_float(data.get('aerobic_exercise')),
            strength_training=safe_float(data.get('strength_training')),
            # 营养指标 - 总体
            nutrition_score=safe_float(data.get('nutrition_score')),
            calories=safe_float(data.get('calories')),
            # 营养指标 - 细分
            protein=safe_float(data.get('protein')),
            glucose=safe_float(data.get('glucose')),
            vitamins=safe_float(data.get('vitamins')),
            dietary_fiber=safe_float(data.get('dietary_fiber')),
            # 睡眠指标
            sleep_duration=safe_float(data.get('sleep_duration')),
            sleep_quality=safe_float(data.get('sleep_quality')),
            # 其他健康指标
            stress_level=safe_float(data.get('stress_level')),
            heart_rate=safe_int(data.get('heart_rate')),
            mindfulness=safe_float(data.get('mindfulness')),
            water_intake=safe_float(data.get('water_intake')),
            bmi=safe_float(data.get('bmi')),
            alcohol=safe_float(data.get('alcohol')),
            smoking=safe_int(data.get('smoking')),
            # 健康评分和状态
            overall_health_score=safe_float(data.get('overall_health_score')),
            health_status=data.get('health_status') if data.get('health_status') else None
        )
        
        db.session.add(health_data)
        db.session.commit()
        
        return jsonify({'success': True, 'message': '添加成功', 'data': health_data.to_dict()})
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 400

@bp.route('/my_data/update/<int:id>', methods=['PUT'])
@login_required
def my_data_update(id):
    """更新记录（管理员可更新任何用户的数据，普通用户只能更新自己的数据）"""
    health_data = HealthData.query.get_or_404(id)
    
    # 权限检查
    if current_user.role != 'admin' and health_data.user_id != current_user.id:
        return jsonify({'success': False, 'message': '无权访问'}), 403
    
    try:
        data = request.get_json()
        
        if 'date' in data:
            health_data.date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        # 运动指标
        if 'physical_activity' in data:
            health_data.physical_activity = data['physical_activity']
        if 'steps' in data:
            health_data.steps = data['steps']
        if 'aerobic_exercise' in data:
            health_data.aerobic_exercise = data['aerobic_exercise']
        if 'strength_training' in data:
            health_data.strength_training = data['strength_training']
        # 营养指标 - 总体
        if 'nutrition_score' in data:
            health_data.nutrition_score = data['nutrition_score']
        if 'calories' in data:
            health_data.calories = data['calories']
        # 营养指标 - 细分
        if 'protein' in data:
            health_data.protein = data['protein']
        if 'glucose' in data:
            health_data.glucose = data['glucose']
        if 'vitamins' in data:
            health_data.vitamins = data['vitamins']
        if 'dietary_fiber' in data:
            health_data.dietary_fiber = data['dietary_fiber']
        # 睡眠指标
        if 'sleep_duration' in data:
            health_data.sleep_duration = data['sleep_duration']
        if 'sleep_quality' in data:
            health_data.sleep_quality = data['sleep_quality']
        # 其他健康指标
        if 'stress_level' in data:
            health_data.stress_level = data['stress_level']
        if 'heart_rate' in data:
            health_data.heart_rate = data['heart_rate']
        if 'mindfulness' in data:
            health_data.mindfulness = data['mindfulness']
        if 'water_intake' in data:
            health_data.water_intake = data['water_intake']
        if 'bmi' in data:
            health_data.bmi = data['bmi']
        if 'alcohol' in data:
            health_data.alcohol = data['alcohol']
        if 'smoking' in data:
            health_data.smoking = data['smoking']
        # 健康评分和状态
        if 'overall_health_score' in data:
            health_data.overall_health_score = data['overall_health_score']
        if 'health_status' in data:
            health_data.health_status = data['health_status']
        
        db.session.commit()
        
        return jsonify({'success': True, 'message': '更新成功', 'data': health_data.to_dict()})
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 400

@bp.route('/my_data/delete/<int:id>', methods=['DELETE'])
@login_required
def my_data_delete(id):
    """删除记录（管理员可删除任何用户的数据，普通用户只能删除自己的数据）"""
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

@bp.route('/my_data/upload', methods=['POST'])
@login_required
def my_data_upload():
    """上传Excel文件（管理员可指定用户，普通用户只能上传自己的数据）"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': '未选择文件'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': '未选择文件'}), 400
    
    # 导入必要的模块
    from config import Config
    from werkzeug.utils import secure_filename
    import os
    
    def allowed_file(filename):
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{filename}"
        filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        try:
            # 读取文件
            file_ext = filename.rsplit('.', 1)[1].lower()
            if file_ext == 'csv':
                try:
                    df = pd.read_csv(filepath, encoding='utf-8')
                except UnicodeDecodeError:
                    try:
                        df = pd.read_csv(filepath, encoding='gbk')
                    except UnicodeDecodeError:
                        df = pd.read_csv(filepath, encoding='latin-1')
            else:
                df = pd.read_excel(filepath)
            
            # 列名映射（与data.py保持一致）
            column_mapping = {
                'date': ['date', '日期', 'Date', 'DATE'],
                'physical_activity': ['physical_activity', 'Physical_Activity', '运动时长', '运动', 'activity', 'Activity', '体力活动'],
                'steps': ['steps', 'Steps', 'STEPS', '步数'],
                'aerobic_exercise': ['aerobic_exercise', 'Aerobic_Exercise', '有氧运动', '有氧运动时长'],
                'strength_training': ['strength_training', 'Strength_Training', '力量训练', '力量训练时长'],
                'nutrition_score': ['nutrition_score', 'Nutrition_Score', '营养评分', '营养', 'nutrition', 'Nutrition'],
                'calories': ['calories', 'Calories', 'CALORIES', '卡路里'],
                'protein': ['protein', 'Protein', '蛋白质', '蛋白质摄入'],
                'glucose': ['glucose', 'Glucose', '葡萄糖', '血糖'],
                'vitamins': ['vitamins', 'Vitamins', '维生素', '维生素摄入'],
                'dietary_fiber': ['dietary_fiber', 'Dietary_Fiber', '膳食纤维', '纤维'],
                'sleep_duration': ['sleep_duration', 'Sleep_Hours', 'Sleep_Hours', 'sleep_hours', '睡眠时长', '睡眠', 'sleep', 'Sleep', '睡眠时间'],
                'sleep_quality': ['sleep_quality', 'Sleep_Quality', 'sleep_quality_score', '睡眠质量'],
                'stress_level': ['stress_level', 'Stress_Level', '压力水平', '压力', 'stress', 'Stress'],
                'heart_rate': ['heart_rate', 'Heart_Rate', 'heartrate', '心率'],
                'mindfulness': ['mindfulness', 'Mindfulness', '正念', '正念评分'],
                'water_intake': ['water_intake', 'Water_Intake', '水分摄入', '水摄入', 'water', 'Water', 'hydration', 'Hydration', 'water_consumption', 'Water_Consumption', '饮水量', '喝水', '液体摄入', '液体', 'liquid', 'Liquid'],
                'bmi': ['bmi', 'BMI', '体重指数', '身体质量指数', 'Body_Mass_Index'],
                'alcohol': ['alcohol', 'Alcohol', '酒精', '酒精摄入'],
                'smoking': ['smoking', 'Smoking', '吸烟', '吸烟量', '吸烟支数'],
                'overall_health_score': ['overall_health_score', 'Overall_Health_Score', '总体健康评分', '健康评分', '总体评分'],
                'health_status': ['health_status', 'Health_Status', '健康状态', '状态', 'status', 'Status', '健康状况']
            }
            
            # 标准化列名
            df.columns = df.columns.str.strip()
            for standard_name, variants in column_mapping.items():
                for variant in variants:
                    if variant in df.columns:
                        df.rename(columns={variant: standard_name}, inplace=True)
                        break
            
            # 确保所有标准列名都存在
            for standard_name in column_mapping.keys():
                if standard_name not in df.columns:
                    df[standard_name] = None
            
            # 处理日期列
            if 'date' not in df.columns or df['date'].isna().all():
                start_date = datetime.now() - timedelta(days=len(df)-1)
                df['date'] = pd.date_range(start=start_date, periods=len(df), freq='D')
            else:
                df['date'] = pd.to_datetime(df['date'], errors='coerce')
            
            # 辅助函数：安全转换数值
            def safe_float(value, default=None):
                if pd.isna(value) or value is None or value == '':
                    return default
                try:
                    return float(value)
                except (ValueError, TypeError):
                    return default
            
            def safe_int(value, default=None):
                if pd.isna(value) or value == '':
                    return default
                try:
                    return int(float(value))
                except (ValueError, TypeError):
                    return default
            
            def safe_str(value, default=None):
                if pd.isna(value) or value is None or value == '':
                    return default
                try:
                    return str(value).strip()
                except:
                    return default
            
            # 确定目标用户ID
            target_user_id = request.form.get('user_id', type=int)
            if current_user.role == 'admin' and target_user_id:
                # 管理员可以指定用户ID
                target_user = User.query.get(target_user_id)
                if not target_user:
                    return jsonify({'success': False, 'message': '指定的用户不存在'}), 400
                final_user_id = target_user_id
            else:
                # 普通用户只能上传到自己的账户
                final_user_id = current_user.id
            
            # 批量插入数据 - 优化性能
            total_rows = len(df)
            
            # 批量生成所有需要的ID（一次性查询，避免重复查询数据库）
            from app.models import generate_user_health_ids
            health_ids = generate_user_health_ids(total_rows)
            id_index = 0
            
            # 预处理数据，转换为字典列表（使用to_dict更快）
            records_to_insert = []
            error_count = 0
            errors = []
            
            # 将DataFrame转换为字典列表（比iterrows快得多）
            df_dict = df.to_dict('records')
            
            for idx, row_dict in enumerate(df_dict):
                try:
                    if pd.isna(row_dict.get('date')):
                        error_count += 1
                        errors.append(f"第 {idx+1} 行: 日期为空，跳过")
                        id_index += 1
                        continue
                    
                    date_val = row_dict.get('date')
                    if hasattr(date_val, 'date'):
                        date_value = date_val.date()
                    elif isinstance(date_val, str):
                        dt = pd.to_datetime(date_val, errors='coerce')
                        if pd.isna(dt):
                            error_count += 1
                            errors.append(f"第 {idx+1} 行: 日期格式错误，跳过")
                            id_index += 1
                            continue
                        date_value = dt.date()
                    elif isinstance(date_val, pd.Timestamp):
                        date_value = date_val.date()
                    else:
                        dt = pd.to_datetime(date_val, errors='coerce')
                        if pd.isna(dt):
                            error_count += 1
                            errors.append(f"第 {idx+1} 行: 日期格式错误，跳过")
                            id_index += 1
                            continue
                        date_value = dt.date()
                    
                    # 获取原始值并进行单位转换（Excel数据可能是新格式，需要转换为数据库存储格式）
                    nutrition_score_raw = safe_float(row_dict.get('nutrition_score'))
                    stress_level_raw = safe_float(row_dict.get('stress_level'))
                    mindfulness_raw = safe_float(row_dict.get('mindfulness'))
                    alcohol_raw = safe_float(row_dict.get('alcohol'))
                    
                    # 单位转换逻辑（智能检测格式并转换）：
                    # 1. nutrition_score: 如果 <= 10，说明是新格式(0-10)，需要*10转换为数据库格式(0-100)
                    #    如果 > 10 且 <= 100，说明已经是数据库格式，直接使用
                    nutrition_score = nutrition_score_raw
                    if nutrition_score is not None:
                        if nutrition_score <= 10:
                            # 新格式：0-10，转换为0-100
                            nutrition_score = nutrition_score * 10
                        elif nutrition_score > 100:
                            # 超出范围，可能是错误数据，保持原值但记录警告
                            print(f"警告: 第 {idx+1} 行营养评分 {nutrition_score} 超出正常范围(0-100)")
                    
                    # 2. stress_level: 如果 <= 10，说明是新格式(1-10)，需要转换为数据库格式(0-100)
                    #    如果 > 10 且 <= 100，说明已经是数据库格式，直接使用
                    #    映射：1->10, 10->100
                    stress_level = stress_level_raw
                    if stress_level is not None:
                        if stress_level <= 10:
                            # 新格式：1-10，转换为0-100
                            stress_level = ((stress_level - 1) / 9) * 100
                        elif stress_level > 100:
                            # 超出范围，可能是错误数据，保持原值但记录警告
                            print(f"警告: 第 {idx+1} 行压力水平 {stress_level} 超出正常范围(0-100)")
                    
                    # 3. mindfulness: 如果 <= 60，说明是新格式(0-60分钟)，需要转换为数据库格式(0-100)
                    #    如果 > 60 且 <= 100，说明已经是数据库格式，直接使用
                    mindfulness = mindfulness_raw
                    if mindfulness is not None:
                        if mindfulness <= 60:
                            # 新格式：0-60分钟，转换为0-100
                            mindfulness = mindfulness / 0.6
                        elif mindfulness > 100:
                            # 超出范围，可能是错误数据，保持原值但记录警告
                            print(f"警告: 第 {idx+1} 行正念 {mindfulness} 超出正常范围(0-100)")
                    
                    # 4. alcohol: 智能判断格式
                    #    如果 <= 20 且 > 0，可能是新格式(单位/周)，需要转换为数据库格式(单位/天)
                    #    如果 > 20，可能是旧格式(单位/天)，直接使用
                    alcohol = alcohol_raw
                    if alcohol is not None and alcohol > 0:
                        if alcohol <= 20:
                            # 可能是新格式：单位/周，转换为单位/天
                            alcohol = alcohol / 7
                        # 如果 > 20，假设已经是单位/天格式，直接使用
                    
                    # 构建记录字典
                    record_dict = {
                        'user_id': final_user_id,
                        'user_health_id': health_ids[id_index],
                        'date': date_value,
                        'physical_activity': safe_float(row_dict.get('physical_activity')),  # 已经是分钟，不需要转换
                        'steps': safe_int(row_dict.get('steps')),
                        'aerobic_exercise': safe_float(row_dict.get('aerobic_exercise')),
                        'strength_training': safe_float(row_dict.get('strength_training')),
                        'nutrition_score': nutrition_score,
                        'calories': safe_float(row_dict.get('calories')),
                        'protein': safe_float(row_dict.get('protein')),
                        'glucose': safe_float(row_dict.get('glucose')),
                        'vitamins': safe_float(row_dict.get('vitamins')),
                        'dietary_fiber': safe_float(row_dict.get('dietary_fiber')),
                        'sleep_duration': safe_float(row_dict.get('sleep_duration')),  # 已经是小时，不需要转换
                        'sleep_quality': safe_float(row_dict.get('sleep_quality')),
                        'stress_level': stress_level,
                        'heart_rate': safe_int(row_dict.get('heart_rate')),
                        'mindfulness': mindfulness,
                        'water_intake': safe_float(row_dict.get('water_intake')),  # 已经是升，不需要转换
                        'bmi': safe_float(row_dict.get('bmi')),  # 已经是BMI值，不需要转换
                        'alcohol': alcohol,
                        'smoking': safe_int(row_dict.get('smoking')),  # 已经是支/天，不需要转换
                        'overall_health_score': safe_float(row_dict.get('overall_health_score')),
                        'health_status': safe_str(row_dict.get('health_status'))
                    }
                    
                    records_to_insert.append(record_dict)
                    id_index += 1
                
                except Exception as e:
                    error_count += 1
                    errors.append(f"第 {idx+1} 行: {str(e)}")
                    id_index += 1
                    continue
            
            # 使用bulk_insert_mappings批量插入（比逐条add快得多）
            if records_to_insert:
                try:
                    # 分批插入，每批5000条
                    batch_size = 5000
                    for i in range(0, len(records_to_insert), batch_size):
                        batch = records_to_insert[i:i + batch_size]
                        db.session.bulk_insert_mappings(HealthData, batch)
                        db.session.commit()
                    
                    count = len(records_to_insert)
                except Exception as e:
                    db.session.rollback()
                    raise e
            else:
                count = 0
            
            # 删除临时文件
            try:
                os.remove(filepath)
            except:
                pass
            
            # 构建返回消息
            if error_count == 0:
                message = f'成功导入 {count} 条记录'
            else:
                message = f'成功导入 {count} 条记录，{error_count} 条记录导入失败'
                if len(errors) <= 10:
                    message += f'。错误详情: {"; ".join(errors[:10])}'
                else:
                    message += f'。前10个错误: {"; ".join(errors[:10])}...'
            
            return jsonify({
                'success': True,
                'message': message,
                'imported_count': count,
                'error_count': error_count
            })
        
        except Exception as e:
            import traceback
            db.session.rollback()
            if os.path.exists(filepath):
                try:
                    os.remove(filepath)
                except:
                    pass
            error_detail = str(e)
            print(f"Upload error: {error_detail}")
            print(traceback.format_exc())
            return jsonify({'success': False, 'message': f'导入失败: {error_detail}'}), 500
    
    return jsonify({'success': False, 'message': '不支持的文件格式'}), 400

@bp.route('/my_data/batch_delete', methods=['POST'])
@login_required
def my_data_batch_delete():
    """批量删除记录（管理员可删除任何用户的数据，普通用户只能删除自己的数据）"""
    try:
        data = request.get_json()
        ids = data.get('ids', [])
        
        if not ids or not isinstance(ids, list):
            return jsonify({'success': False, 'message': '请提供有效的记录ID列表'}), 400
        
        if len(ids) == 0:
            return jsonify({'success': False, 'message': '请至少选择一条记录'}), 400
        
        # 查询要删除的记录
        if current_user.role == 'admin':
            # 管理员可以删除任何用户的数据
            records = HealthData.query.filter(HealthData.id.in_(ids)).all()
        else:
            # 普通用户只能删除自己的数据
            records = HealthData.query.filter(
                HealthData.id.in_(ids),
                HealthData.user_id == current_user.id
            ).all()
        
        if not records:
            return jsonify({'success': False, 'message': '未找到要删除的记录或无权限删除'}), 404
        
        # 批量删除
        deleted_count = 0
        for record in records:
            db.session.delete(record)
            deleted_count += 1
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'成功删除 {deleted_count} 条记录',
            'deleted_count': deleted_count
        })
    
    except Exception as e:
        db.session.rollback()
        import traceback
        print(f"批量删除错误: {e}")
        print(traceback.format_exc())
        return jsonify({'success': False, 'message': f'批量删除失败: {str(e)}'}), 500

@bp.route('/my_data/delete_all', methods=['POST'])
@login_required
def my_data_delete_all():
    """删除数据（管理员可删除所有用户的数据，普通用户只能删除自己的数据）"""
    try:
        data = request.get_json() or {}
        target_user_id = data.get('user_id')
        if target_user_id:
            try:
                target_user_id = int(target_user_id)
            except (ValueError, TypeError):
                target_user_id = None
        else:
            target_user_id = None
        
        if current_user.role == 'admin' and target_user_id:
            # 管理员可以删除指定用户的所有数据
            records = HealthData.query.filter_by(user_id=target_user_id).all()
        else:
            # 普通用户只能删除自己的数据
            records = HealthData.query.filter_by(user_id=current_user.id).all()
        
        if not records:
            return jsonify({'success': False, 'message': '没有可删除的数据'}), 404
        
        total_count = len(records)
        
        # 批量删除
        for record in records:
            db.session.delete(record)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'成功删除全部 {total_count} 条记录',
            'deleted_count': total_count
        })
    
    except Exception as e:
        db.session.rollback()
        import traceback
        print(f"删除全部数据错误: {e}")
        print(traceback.format_exc())
        return jsonify({'success': False, 'message': f'删除失败: {str(e)}'}), 500


