from flask import Blueprint, request, jsonify, render_template, flash, redirect, url_for
from flask_login import login_required, current_user
import pandas as pd
import os
from datetime import datetime, timedelta
from werkzeug.utils import secure_filename
from app import db
from app.models import HealthData, User
from app.utils import admin_required
from config import Config

def calculate_comprehensive_score(record_data):
    """计算综合评分（使用公式计算）"""
    # Health Score = 0.2 × Physical_Activity + 5 × Nutrition_Score + 3 × Sleep_Hours 
    #                + 5 × Hydration + 2 × Mindfulness - 2 × Stress_Level 
    #                - 1.5 × Alcohol - 1.5 × Smoking - 1.2 × (BMI - 22)
    
    overall_score = 0.0
    
    # 1. Physical_Activity (分钟) - 系数: 0.2
    physical_activity = record_data.get('physical_activity')
    if physical_activity is not None and physical_activity != '':
        overall_score += 0.2 * float(physical_activity)
    
    # 2. Nutrition_Score (0-10分) - 系数: 5
    # 数据库存储0-100，需要转换为0-10
    nutrition_score = record_data.get('nutrition_score')
    if nutrition_score is not None and nutrition_score != '':
        nutrition_score_normalized = float(nutrition_score) / 10.0
        overall_score += 5 * nutrition_score_normalized
    
    # 3. Sleep_Hours (小时) - 系数: 3
    sleep_duration = record_data.get('sleep_duration')
    if sleep_duration is not None and sleep_duration != '':
        overall_score += 3 * float(sleep_duration)
    
    # 4. Hydration (升) - 系数: 5
    water_intake = record_data.get('water_intake')
    if water_intake is not None and water_intake != '':
        overall_score += 5 * float(water_intake)
    
    # 5. Mindfulness (分钟) - 系数: 2
    # 数据库存储0-100，需要转换为0-60分钟
    mindfulness = record_data.get('mindfulness')
    if mindfulness is not None and mindfulness != '':
        mindfulness_minutes = float(mindfulness) * 0.6
        overall_score += 2 * mindfulness_minutes
    
    # 6. Stress_Level (1-10分) - 系数: -2 (负值)
    # 数据库存储0-100，需要转换为1-10
    stress_level = record_data.get('stress_level')
    if stress_level is not None and stress_level != '':
        stress_level_normalized = (float(stress_level) / 100.0 * 9) + 1
        overall_score -= 2 * stress_level_normalized
    
    # 7. Alcohol (单位/周) - 系数: -1.5 (负值)
    # 数据库存储单位/天，需要转换为单位/周
    alcohol = record_data.get('alcohol')
    if alcohol is not None and alcohol != '':
        alcohol_weekly = float(alcohol) * 7
        overall_score -= 1.5 * alcohol_weekly
    
    # 8. Smoking (支/天) - 系数: -1.5 (负值)
    smoking = record_data.get('smoking')
    if smoking is not None and smoking != '':
        overall_score -= 1.5 * float(smoking)
    
    # 9. BMI - 系数: -1.2 × (BMI - 22) (负值)
    bmi = record_data.get('bmi')
    if bmi is not None and bmi != '':
        overall_score -= 1.2 * (float(bmi) - 22)
    
    # 四舍五入到1位小数
    overall_score = round(overall_score, 1)
    
    # 确定健康等级（根据分数范围）
    if overall_score >= 80:
        health_status = 'Good'
    elif overall_score >= 60:
        health_status = 'Average'
    elif overall_score >= 40:
        health_status = 'Average'
    else:
        health_status = 'Poor'
    
    return overall_score, health_status

bp = Blueprint('data', __name__, url_prefix='/data')

def allowed_file(filename):
    """检查文件扩展名是否允许"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

@bp.route('/')
@login_required
@admin_required
def index():
    """数据管理页面（仅管理员）"""
    return render_template('data/index.html')

@bp.route('/upload', methods=['POST'])
@login_required
@admin_required
def upload():
    """上传Excel文件（仅管理员，可指定用户ID）"""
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
            # 根据文件扩展名选择读取方式
            file_ext = filename.rsplit('.', 1)[1].lower()
            if file_ext == 'csv':
                # 尝试不同的编码方式读取CSV
                try:
                    df = pd.read_csv(filepath, encoding='utf-8')
                except UnicodeDecodeError:
                    try:
                        df = pd.read_csv(filepath, encoding='gbk')
                    except UnicodeDecodeError:
                        df = pd.read_csv(filepath, encoding='latin-1')
            else:
                df = pd.read_excel(filepath)
            
            # 列名映射（支持常见的列名变体，包括Kaggle数据集格式）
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
            
            # 标准化列名（去除前后空格和特殊字符）
            df.columns = df.columns.str.strip()
            original_columns = df.columns.tolist()
            column_map = {}
            
            # 辅助函数：标准化列名用于匹配
            def normalize_name(name):
                """标准化列名，用于模糊匹配"""
                if pd.isna(name):
                    return ""
                name_str = str(name).lower()
                # 移除所有空格、下划线、横线、括号、标点等
                replacements = {
                    ' ': '', '_': '', '-': '', '（': '', '）': '', '(': '', ')': '',
                    '[': '', ']': '', '{': '', '}': '', '.': '', ',': '', ':': '',
                    ';': '', '!': '', '?': '', '/': '', '\\': ''
                }
                for old, new in replacements.items():
                    name_str = name_str.replace(old, new)
                return name_str
            
            # 第一步：精确匹配（完全匹配）
            for standard_name, variants in column_mapping.items():
                for variant in variants:
                    if variant in df.columns:
                        column_map[variant] = standard_name
                        df.rename(columns={variant: standard_name}, inplace=True)
                        break
            
            # 第二步：模糊匹配（忽略大小写、空格、特殊字符）
            for col in original_columns:
                if col in column_map:
                    continue  # 已经匹配过了
                
                col_normalized = normalize_name(col)
                if not col_normalized:
                    continue
                
                for standard_name, variants in column_mapping.items():
                    if col in column_map:
                        break
                    for variant in variants:
                        variant_normalized = normalize_name(variant)
                        if col_normalized == variant_normalized:
                            column_map[col] = standard_name
                            df.rename(columns={col: standard_name}, inplace=True)
                            print(f"列名模糊匹配: '{col}' -> '{standard_name}'")
                            break
                    if col in column_map:
                        break
            
            # 第三步：部分匹配（列名包含关键词）
            for col in original_columns:
                if col in column_map:
                    continue
                
                col_lower = str(col).lower()
                
                # 关键词映射
                keyword_mapping = {
                    'physical_activity': ['physical', 'activity', '运动', '体力', 'exercise'],
                    'steps': ['step', '步'],
                    'aerobic_exercise': ['aerobic', '有氧'],
                    'strength_training': ['strength', '力量', '训练'],
                    'nutrition_score': ['nutrition', '营养', '评分'],
                    'calories': ['calorie', '卡路里'],
                    'protein': ['protein', '蛋白质'],
                    'glucose': ['glucose', 'gluc', '葡萄糖', '血糖'],
                    'vitamins': ['vitamin', '维生素'],
                    'dietary_fiber': ['fiber', 'fibre', '膳食', '纤维'],
                    'sleep_duration': ['sleep', '睡眠', 'duration', '小时', 'hour'],
                    'sleep_quality': ['sleep', '睡眠', 'quality', '质量'],
                    'stress_level': ['stress', '压力', 'level', '水平'],
                    'heart_rate': ['heart', '心率', 'rate', 'heartrate'],
                    'mindfulness': ['mindfulness', 'mindful', '正念'],
                    'water_intake': ['water', '水分', '水', 'intake', '摄入', 'hydration', 'hydrat', '饮水', '喝水', '液体', 'liquid', 'consumption', 'consum'],
                    'bmi': ['bmi', '体重指数', '身体质量', 'mass', 'index'],
                    'alcohol': ['alcohol', '酒精'],
                    'smoking': ['smoking', 'smoke', '吸烟', '烟'],
                    'overall_health_score': ['overall', '总体', '总体健康', '总评', 'health', 'score', '评分'],
                    'health_status': ['health', 'status', '健康状态', '状态', '健康状况']
                }
                
                for standard_name, keywords in keyword_mapping.items():
                    if col in column_map:
                        break
                    # 检查列名是否包含任何关键词
                    for keyword in keywords:
                        if keyword in col_lower:
                            # 确保这个标准名称还没有被映射
                            if standard_name not in column_map.values():
                                column_map[col] = standard_name
                                df.rename(columns={col: standard_name}, inplace=True)
                                print(f"列名关键词匹配: '{col}' -> '{standard_name}' (关键词: {keyword})")
                                break
                    if col in column_map:
                        break
            
            # 打印列名映射信息（用于调试）
            print(f"\n=== CSV文件导入信息 ===")
            print(f"原始CSV列名 ({len(original_columns)}列): {original_columns}")
            print(f"成功映射的列 ({len(column_map)}列): {column_map}")
            print(f"映射后的标准列名: {list(df.columns)}")
            
            # 检查哪些标准列名没有被映射
            mapped_standard_names = set(column_map.values())
            missing_columns = []
            for standard_name in column_mapping.keys():
                if standard_name not in mapped_standard_names and standard_name != 'date':
                    missing_columns.append(standard_name)
            
            if missing_columns:
                print(f"⚠️ 警告: 以下字段在CSV中未找到: {missing_columns}")
                print(f"   这些字段将在导入时留空")
                # 为缺失的列创建空列，确保后续处理时不会出错
                for col_name in missing_columns:
                    if col_name not in df.columns:
                        df[col_name] = None
                        print(f"   ✅ 已为缺失字段 '{col_name}' 创建空列")
            
            # 特别检查水分摄入字段
            if 'water_intake' not in df.columns:
                print(f"⚠️ 警告: 'water_intake' 字段未找到，已创建空列")
                df['water_intake'] = None
            else:
                # 检查water_intake列是否有非空值
                non_null_count = df['water_intake'].notna().sum()
                print(f"✅ 水分摄入字段找到，有效数据行数: {non_null_count}/{len(df)}")
                if non_null_count == 0:
                    print(f"   ⚠️ 注意: 虽然找到了water_intake列，但所有值都为空")
            
            # 检查是否有未映射的列
            unmapped = [col for col in df.columns if col not in column_mapping.keys() and col != 'date']
            if unmapped:
                print(f"ℹ️ 信息: 以下CSV列未被使用（将忽略）: {unmapped}")
            print("=" * 50)
            
            # 确保所有标准列名都存在（为缺失的列创建空列）
            for standard_name in column_mapping.keys():
                if standard_name not in df.columns:
                    df[standard_name] = None
            
            # 处理日期列（如果没有日期列，自动生成基于当前日期的序列）
            if 'date' not in df.columns or df['date'].isna().all():
                print("⚠️ 警告: 未找到有效的日期列，将自动生成日期")
                start_date = datetime.now() - timedelta(days=len(df)-1)
                df['date'] = pd.date_range(start=start_date, periods=len(df), freq='D')
            else:
                df['date'] = pd.to_datetime(df['date'], errors='coerce')
            
            # 辅助函数：安全转换数值
            def safe_float(value, default=None):
                """安全地将值转换为float"""
                if pd.isna(value) or value is None or value == '':
                    return default
                try:
                    return float(value)
                except (ValueError, TypeError):
                    return default
            
            def safe_int(value, default=None):
                """安全地将值转换为int"""
                if pd.isna(value) or value is None or value == '':
                    return default
                try:
                    return int(float(value))  # 先转float再转int，处理 "5.0" 这种情况
                except (ValueError, TypeError):
                    return default
            
            def safe_str(value, default=None):
                """安全地将值转换为字符串"""
                if pd.isna(value) or value is None or value == '':
                    return default
                try:
                    return str(value).strip()
                except:
                    return default
            
            # 获取目标用户ID（管理员可以指定，普通用户只能使用自己的ID）
            target_user_id = request.form.get('user_id', type=int)
            if target_user_id:
                # 管理员可以指定用户ID，需要验证用户是否存在
                target_user = User.query.get(target_user_id)
                if not target_user:
                    return jsonify({'success': False, 'message': '指定的用户不存在'}), 400
                final_user_id = target_user_id
            else:
                # 未指定用户ID，使用当前用户ID
                final_user_id = current_user.id
            
            # 批量插入数据 - 优化性能
            total_rows = len(df)
            print(f"开始导入数据，共 {total_rows} 行，目标用户ID: {final_user_id}...")
            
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
                    # 检查日期
                    if pd.isna(row_dict.get('date')):
                        error_count += 1
                        errors.append(f"第 {idx+1} 行: 日期为空，跳过")
                        id_index += 1
                        continue
                    
                    # 安全转换日期
                    try:
                        date_val = row_dict.get('date')
                        if hasattr(date_val, 'date'):
                            date_value = date_val.date()
                        elif isinstance(date_val, str):
                            dt = pd.to_datetime(date_val, errors='coerce')
                            if pd.isna(dt) or pd.isnull(dt):
                                error_count += 1
                                errors.append(f"第 {idx+1} 行: 日期格式错误，跳过")
                                id_index += 1
                                continue
                            date_value = dt.date()
                        elif isinstance(date_val, pd.Timestamp):
                            date_value = date_val.date()
                        else:
                            dt = pd.to_datetime(date_val, errors='coerce')
                            if pd.isna(dt) or pd.isnull(dt):
                                error_count += 1
                                errors.append(f"第 {idx+1} 行: 日期格式错误，跳过")
                                id_index += 1
                                continue
                            date_value = dt.date()
                    except Exception as e:
                        error_count += 1
                        errors.append(f"第 {idx+1} 行: 日期转换错误 ({str(e)})，跳过")
                        id_index += 1
                        continue
                    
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
                    error_msg = f"第 {idx+1} 行: {str(e)}"
                    errors.append(error_msg)
                    # 跳过错误行，但继续使用ID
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
                        print(f"已导入 {min(i + batch_size, len(records_to_insert))} 条记录...")
                    
                    count = len(records_to_insert)
                    print(f"导入完成！成功: {count} 条，失败: {error_count} 条")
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
                if len(errors) <= 10:  # 只显示前10个错误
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
            # 记录详细错误信息
            print(f"Upload error: {error_detail}")
            print(traceback.format_exc())
            # 确保返回JSON格式
            return jsonify({'success': False, 'message': f'导入失败: {error_detail}'}), 500
    
    return jsonify({'success': False, 'message': '不支持的文件格式'}), 400

@bp.route('/list', methods=['GET'])
@login_required
@admin_required
def list_data():
    """获取数据列表（仅管理员，可查看所有用户数据）"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    # 管理员可以查看所有数据
    query = HealthData.query
    
    # 可选：按用户ID筛选
    user_id_filter = request.args.get('user_id', type=int)
    if user_id_filter:
        query = query.filter_by(user_id=user_id_filter)
    
    query = query.order_by(HealthData.date.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    # 获取用户信息并添加到数据中
    data = []
    for item in pagination.items:
        item_dict = item.to_dict()
        # 添加用户信息
        user = User.query.get(item.user_id)
        if user:
            item_dict['user_id'] = user.id
            item_dict['username'] = user.username
            item_dict['user_email'] = user.email
        else:
            item_dict['user_id'] = item.user_id
            item_dict['username'] = f'用户#{item.user_id}'
            item_dict['user_email'] = ''
        data.append(item_dict)
    
    return jsonify({
        'success': True,
        'data': data,
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    })

@bp.route('/users', methods=['GET'])
@login_required
@admin_required
def get_users():
    """获取所有用户列表（仅管理员）"""
    try:
        users = User.query.order_by(User.username).all()
        users_data = [{
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role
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

@bp.route('/add', methods=['POST'])
@login_required
@admin_required
def add():
    """添加单条记录（仅管理员，可指定用户ID）"""
    try:
        data = request.get_json()
        
        # 获取目标用户ID（管理员可以指定）
        target_user_id = data.get('user_id')
        if target_user_id:
            target_user = User.query.get(target_user_id)
            if not target_user:
                return jsonify({'success': False, 'message': '指定的用户不存在'}), 400
            final_user_id = target_user_id
        else:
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
            steps=safe_int(data.get('steps')),  # 整数类型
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
            heart_rate=safe_int(data.get('heart_rate')),  # 整数类型
            mindfulness=safe_float(data.get('mindfulness')),
            water_intake=safe_float(data.get('water_intake')),
            bmi=safe_float(data.get('bmi')),
            alcohol=safe_float(data.get('alcohol')),
            smoking=safe_int(data.get('smoking')),  # 整数类型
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

@bp.route('/update/<int:id>', methods=['PUT'])
@login_required
@admin_required
def update(id):
    """更新记录（仅管理员）"""
    health_data = HealthData.query.get_or_404(id)
    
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

@bp.route('/delete/<int:id>', methods=['DELETE'])
@login_required
@admin_required
def delete(id):
    """删除记录（仅管理员）"""
    health_data = HealthData.query.get_or_404(id)
    
    try:
        db.session.delete(health_data)
        db.session.commit()
        return jsonify({'success': True, 'message': '删除成功'})
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 400

@bp.route('/get_all_ids', methods=['GET'])
@login_required
@admin_required
def get_all_ids():
    """获取所有数据的ID列表（仅管理员）"""
    try:
        # 管理员可以获取所有数据的ID
        records = HealthData.query.with_entities(HealthData.id).all()
        
        ids = [record.id for record in records]
        total = len(ids)
        
        return jsonify({
            'success': True,
            'ids': ids,
            'total': total
        })
    except Exception as e:
        import traceback
        print(f"获取所有ID错误: {e}")
        print(traceback.format_exc())
        return jsonify({'success': False, 'message': f'获取ID列表失败: {str(e)}'}), 500

@bp.route('/delete_all', methods=['POST'])
@login_required
@admin_required
def delete_all():
    """删除所有数据（仅管理员，危险操作，需要确认）"""
    try:
        # 管理员可以删除所有记录
        records = HealthData.query.all()
        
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

@bp.route('/batch_delete', methods=['POST'])
@login_required
@admin_required
def batch_delete():
    """批量删除记录（仅管理员）"""
    try:
        data = request.get_json()
        ids = data.get('ids', [])
        
        if not ids or not isinstance(ids, list):
            return jsonify({'success': False, 'message': '请提供有效的记录ID列表'}), 400
        
        if len(ids) == 0:
            return jsonify({'success': False, 'message': '请至少选择一条记录'}), 400
        
        # 管理员可以删除所有记录
        records = HealthData.query.filter(HealthData.id.in_(ids)).all()
        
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


