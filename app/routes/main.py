from flask import Blueprint, render_template, jsonify, redirect, url_for
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from app import db
from app.models import HealthData
import pandas as pd
import numpy as np

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
    """首页"""
    return render_template('index.html')

@bp.route('/dashboard')
@login_required
def dashboard_redirect():
    """仪表板重定向到数据分析"""
    from flask import url_for
    return redirect(url_for('analysis.index'))

@bp.route('/bigscreen')
@login_required
def bigscreen():
    """可视化大屏"""
    return render_template('bigscreen.html')

@bp.route('/api/bigscreen/overall')
@login_required
def get_overall_bigscreen_data():
    """获取大屏整体数据集统计（所有用户数据），支持筛选"""
    try:
        from flask import request
        
        # 获取筛选参数
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        health_status = request.args.get('health_status')
        
        # 构建查询
        query = HealthData.query
        
        # 日期筛选
        if start_date_str:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            query = query.filter(HealthData.date >= start_date)
        
        if end_date_str:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            query = query.filter(HealthData.date <= end_date)
        
        # 健康状态筛选
        if health_status:
            query = query.filter(HealthData.health_status == health_status)
        
        # 查询所有用户的数据（整体数据集统计）
        records = query.order_by(HealthData.date.desc()).all()
        
        print(f"=== 大屏数据查询 ===")
        print(f"查询到的记录数: {len(records)}")
        
        if not records:
            print("没有找到任何健康数据记录")
            return jsonify({
                'success': True,
                'data': {
                    'overall_stats': {},
                    'distribution': {},
                    'correlation': {},
                    'correlation_matrix': {},
                    'trends': {},
                    'health_status_distribution': {},
                    'total_records': 0,
                    'total_users': 0
                },
                'has_data': False
            })
        
        # 转换为DataFrame
        data_list = []
        for record in records:
            record_dict = record.to_dict()
            record_dict['user_id'] = record.user_id  # 添加user_id
            data_list.append(record_dict)
        df = pd.DataFrame(data_list)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # 整体统计信息
        numeric_columns = [
            # 运动指标
            'physical_activity', 'steps', 'aerobic_exercise', 'strength_training',
            # 营养指标
            'nutrition_score', 'calories', 'protein', 'glucose', 'vitamins', 'dietary_fiber',
            # 睡眠指标
            'sleep_duration', 'sleep_quality',
            # 其他健康指标
            'stress_level', 'heart_rate', 'mindfulness', 'water_intake',
            'bmi', 'alcohol', 'smoking', 'overall_health_score'
        ]
        overall_stats = {}
        
        for col in numeric_columns:
            if col in df.columns and df[col].notna().any():
                col_data = df[col].dropna()
                if len(col_data) > 0:
                    try:
                        overall_stats[col] = {
                            'mean': float(col_data.mean()) if not pd.isna(col_data.mean()) else 0.0,
                            'median': float(col_data.median()) if not pd.isna(col_data.median()) else 0.0,
                            'std': float(col_data.std()) if not pd.isna(col_data.std()) else 0.0,
                            'min': float(col_data.min()) if not pd.isna(col_data.min()) else 0.0,
                            'max': float(col_data.max()) if not pd.isna(col_data.max()) else 0.0,
                            'count': int(len(col_data))
                        }
                    except Exception as e:
                        print(f"处理 {col} 统计时出错: {e}")
                        continue
        
        # 健康状态分布
        health_status_distribution = {}
        if 'health_status' in df.columns and df['health_status'].notna().any():
            status_counts = df['health_status'].value_counts().to_dict()
            health_status_distribution = {str(k): int(v) for k, v in status_counts.items()}
            print(f"[DEBUG] 健康状态分布: {health_status_distribution}")
        else:
            print("[DEBUG] 数据中没有health_status字段或所有值都为空")
            if 'health_status' in df.columns:
                print(f"[DEBUG] health_status列存在，但所有值都为空。非空值数量: {df['health_status'].notna().sum()}")
            else:
                print("[DEBUG] DataFrame中没有health_status列")
        
        # 单指标分布（用于柱状图）
        distribution = {}
        # 四个模块的主要指标分布
        for col in ['physical_activity', 'nutrition_score', 'bmi', 'alcohol']:
            if col in df.columns and df[col].notna().any():
                col_data = df[col].dropna()
                # 创建分布区间
                if len(col_data) > 0:
                    try:
                        min_val = float(col_data.min())
                        max_val = float(col_data.max())
                        
                        # 处理单一值或极小范围的情况
                        if min_val == max_val or pd.isna(min_val) or pd.isna(max_val):
                            # 单一值，创建一个简单的分布
                            distribution[col] = {
                                'bins': [f"{min_val:.1f}"],
                                'counts': [len(col_data)]
                            }
                        else:
                            bins = min(10, len(col_data))  # 不超过数据点数量
                            bin_width = (max_val - min_val) / bins if max_val > min_val else 1
                            
                            # 确保至少有2个bin边界
                            if bin_width <= 0:
                                bin_width = 1
                            
                            bins_list = [min_val + i * bin_width for i in range(bins + 1)]
                            
                            # 确保bins_list有效
                            if len(bins_list) < 2:
                                bins_list = [min_val, max_val + 0.1]
                            
                            try:
                                hist, bin_edges = pd.cut(col_data, bins=bins_list, include_lowest=True, retbins=True)
                                hist_counts = hist.value_counts().sort_index()
                                
                                # 确保bin_edges有效
                                if len(bin_edges) < 2:
                                    distribution[col] = {
                                        'bins': [f"{min_val:.1f}"],
                                        'counts': [len(col_data)]
                                    }
                                else:
                                    distribution[col] = {
                                        'bins': [f"{bin_edges[i]:.1f}-{bin_edges[i+1]:.1f}" for i in range(len(bin_edges)-1)],
                                        'counts': [int(hist_counts.get(cat, 0)) for cat in hist.cat.categories]
                                    }
                            except Exception as e:
                                print(f"处理 {col} 分布时出错（pd.cut）: {e}")
                                # 降级处理：使用单一区间
                                distribution[col] = {
                                    'bins': [f"{min_val:.1f}-{max_val:.1f}"],
                                    'counts': [len(col_data)]
                                }
                    except Exception as e:
                        print(f"处理 {col} 分布时出错: {e}")
                        continue
        
        # 多指标关联分析（相关性散点图数据）
        correlation = {}
        # 重点关注运动、睡眠、营养三个指标之间的关联
        indicator_pairs = [
            # 运动与睡眠关联
            ('physical_activity', 'sleep_duration', '体力活动', '睡眠时长'),
            ('aerobic_exercise', 'sleep_duration', '有氧运动', '睡眠时长'),
            ('strength_training', 'sleep_quality', '力量训练', '睡眠质量'),
            # 营养与睡眠关联
            ('nutrition_score', 'sleep_duration', '营养评分', '睡眠时长'),
            ('protein', 'sleep_quality', '蛋白质', '睡眠质量'),
            # 运动与营养关联
            ('physical_activity', 'nutrition_score', '体力活动', '营养评分'),
            ('steps', 'physical_activity', '步数', '体力活动'),
            # 压力与健康关联
            ('stress_level', 'sleep_quality', '压力水平', '睡眠质量'),
            ('stress_level', 'mindfulness', '压力水平', '正念'),
            # 水分摄入关联
            ('water_intake', 'sleep_duration', '水分摄入', '睡眠时长'),
            ('water_intake', 'physical_activity', '水分摄入', '体力活动'),
            # BMI与健康关联
            ('bmi', 'nutrition_score', 'BMI', '营养评分'),
            ('bmi', 'physical_activity', 'BMI', '体力活动'),
            # 生活方式关联
            ('alcohol', 'sleep_quality', '酒精', '睡眠质量'),
            ('smoking', 'stress_level', '吸烟', '压力水平'),
            # 总体健康评分关联
            ('overall_health_score', 'sleep_duration', '总体健康评分', '睡眠时长'),
            ('overall_health_score', 'physical_activity', '总体健康评分', '体力活动'),
            ('overall_health_score', 'nutrition_score', '总体健康评分', '营养评分')
        ]
        
        def analyze_correlation(corr_value, label1, label2):
            """分析相关性并生成副标题"""
            abs_corr = abs(corr_value)
            
            # 判断相关强度
            if abs_corr >= 0.7:
                strength = '强'
            elif abs_corr >= 0.4:
                strength = '中等'
            elif abs_corr >= 0.2:
                strength = '弱'
            else:
                strength = '极弱'
            
            # 判断方向
            direction = '正' if corr_value > 0 else '负'
            
            # 生成分析结论和副标题
            if abs_corr >= 0.7:
                if direction == '正':
                    subtitle = f'{label1}与{label2}呈{strength}正相关，两者呈现同向变化趋势'
                    conclusion = f'{label1}越高，{label2}也倾向于越高，两者相互促进'
                else:
                    subtitle = f'{label1}与{label2}呈{strength}负相关，两者呈现反向变化趋势'
                    conclusion = f'{label1}越高，{label2}倾向于越低，两者相互制约'
            elif abs_corr >= 0.4:
                if direction == '正':
                    subtitle = f'{label1}与{label2}存在{strength}正相关关系'
                    conclusion = f'{label1}和{label2}存在一定程度的同向关联'
                else:
                    subtitle = f'{label1}与{label2}存在{strength}负相关关系'
                    conclusion = f'{label1}和{label2}存在一定程度的反向关联'
            elif abs_corr >= 0.2:
                subtitle = f'{label1}与{label2}存在{strength}相关性，关联性不明显'
                conclusion = f'{label1}和{label2}之间存在较弱的线性关系'
            else:
                subtitle = f'{label1}与{label2}几乎无线性相关性'
                conclusion = f'{label1}和{label2}之间没有明显的线性关系，可能存在其他复杂因素影响'
            
            return {
                'strength': strength,
                'direction': direction,
                'subtitle': subtitle,
                'conclusion': conclusion
            }
        
        # 收集所有关联数据，记录最大相关系数
        all_correlations = []
        max_abs_corr = 0
        
        print(f"开始计算关联性，数据总量: {len(df)} 条")
        
        for ind1, ind2, label1, label2 in indicator_pairs:
            if ind1 not in df.columns:
                print(f"警告: 字段 {ind1} 不存在于数据中")
                continue
            if ind2 not in df.columns:
                print(f"警告: 字段 {ind2} 不存在于数据中")
                continue
            
            # 获取有效数据对 - 只删除两个字段都为 NaN 的行
            # 使用 subset 只检查这两个字段，不要删除其他字段为 NaN 的行
            pair_df = df[[ind1, ind2]].dropna(subset=[ind1, ind2])
            print(f"计算 {label1} 和 {label2} 的关联性: 原始数据 {len(df)} 条, 有效数据对 {len(pair_df)} 条")
            
            # 降低最小数据点要求，至少需要2个数据点，但也可以放宽一点
            min_data_points = 2
            if len(pair_df) < min_data_points:
                print(f"跳过 {label1} 和 {label2}: 有效数据点不足 ({len(pair_df)} < {min_data_points})")
                # 即使数据点不足，也尝试添加到弱关联中，让前端决定是否显示
                # 不跳过，而是继续处理
                if len(pair_df) == 0:
                    continue  # 完全没有数据才跳过
                # 如果只有1个数据点，无法计算相关性，但可以显示这个点
                # 这里我们跳过，因为散点图至少需要2个点
                if len(pair_df) < min_data_points:
                    print(f"  数据点不足，无法计算相关性，跳过")
                    continue
            
            try:
                corr_value = float(pair_df[ind1].corr(pair_df[ind2]))
                if pd.isna(corr_value) or np.isnan(corr_value):
                    print(f"跳过 {label1} 和 {label2}: 相关系数为 NaN")
                    continue
                
                abs_corr = abs(corr_value)
                print(f"{label1} 和 {label2}: 相关系数 = {corr_value:.3f}, 绝对值 = {abs_corr:.3f}")
                
                all_correlations.append({
                    'key': f"{ind1}_{ind2}",
                    'corr_value': corr_value,
                    'abs_corr': abs_corr,
                    'label1': label1,
                    'label2': label2,
                    'pair_df': pair_df,
                    'ind1': ind1,
                    'ind2': ind2
                })
                if abs_corr > max_abs_corr:
                    max_abs_corr = abs_corr
            except Exception as e:
                import traceback
                print(f"计算 {ind1} 和 {ind2} 相关性时出错: {e}")
                print(traceback.format_exc())
                continue
        
        print(f"共收集到 {len(all_correlations)} 个有效的关联数据")
        
        # 返回所有有数据的关联（如果所有关联都很弱，至少返回最强的2-3个）
        correlation = {}
        strong_correlations = []  # 存储强关联（abs >= 0.2）
        weak_correlations = []    # 存储弱关联（abs < 0.2）
        
        for item in all_correlations:
            abs_corr = item['abs_corr']
            
            # 收集强关联和弱关联
            if abs_corr >= 0.2:
                strong_correlations.append(item)
            else:
                weak_correlations.append(item)
        
        # 策略：无论关联强度如何，都返回所有有数据的关联
        # 这样可以确保前端总能显示散点图（只要数据足够）
        correlations_to_process = []
        
        if len(all_correlations) == 0:
            print("警告: 没有任何关联数据被收集到！")
        else:
            # 优先返回强关联，如果没有强关联或强关联较少，则返回所有关联
            if len(strong_correlations) > 0:
                # 有强关联，返回所有强关联，同时补充一些弱关联以确保有足够的图表显示
                correlations_to_process = strong_correlations.copy()
                # 如果强关联少于5个，补充一些弱关联（最多补充到总共5个）
                if len(correlations_to_process) < 5 and len(weak_correlations) > 0:
                    weak_correlations.sort(key=lambda x: x['abs_corr'], reverse=True)
                    remaining_slots = 5 - len(correlations_to_process)
                    correlations_to_process.extend(weak_correlations[:remaining_slots])
                print(f"返回 {len(strong_correlations)} 个强关联，总计 {len(correlations_to_process)} 个关联")
            else:
                # 没有强关联，返回所有弱关联（按强度排序）
                weak_correlations.sort(key=lambda x: x['abs_corr'], reverse=True)
                # 返回所有有数据的弱关联，确保所有定义的关联对都能显示
                correlations_to_process = weak_correlations
                print(f"没有强关联，返回所有 {len(weak_correlations)} 个弱关联")
        
        # 最终保障：确保至少返回一些数据（即使相关性很弱）
        if len(correlations_to_process) == 0 and len(all_correlations) > 0:
            # 如果仍然没有数据，至少返回所有关联中按强度排序的前5个
            all_correlations.sort(key=lambda x: x['abs_corr'], reverse=True)
            correlations_to_process = all_correlations[:min(5, len(all_correlations))]
            print(f"使用最终保障方案，返回 {len(correlations_to_process)} 个关联")
        
        print(f"最终准备处理 {len(correlations_to_process)} 个关联，强关联: {len(strong_correlations)}, 弱关联: {len(weak_correlations)}")
        
        if len(correlations_to_process) == 0:
            print("警告: 没有要处理的关联数据！")
            print(f"  - 总关联数: {len(all_correlations)}")
            print(f"  - 强关联数: {len(strong_correlations)}")
            print(f"  - 弱关联数: {len(weak_correlations)}")
        
        # 处理要返回的关联
        for item in correlations_to_process:
            print(f"处理关联: {item['key']} ({item['label1']} vs {item['label2']}), 数据点: {len(item['pair_df'])}")
            abs_corr = item['abs_corr']
            analysis = analyze_correlation(item['corr_value'], item['label1'], item['label2'])
            
            # 计算线性回归趋势线数据
            x_values = item['pair_df'][item['ind1']].values
            y_values = item['pair_df'][item['ind2']].values
            
            # 使用numpy计算线性回归
            trend_x = []
            trend_y = []
            if len(x_values) > 1:
                try:
                    # 计算回归系数 y = ax + b
                    coeffs = np.polyfit(x_values, y_values, 1)
                    a, b = coeffs[0], coeffs[1]
                    
                    # 生成趋势线的x和y值
                    x_min, x_max = float(x_values.min()), float(x_values.max())
                    trend_x = [x_min, x_max]
                    trend_y = [a * x_min + b, a * x_max + b]
                except Exception as e:
                    # 如果计算失败，使用空数组
                    trend_x = []
                    trend_y = []
            
            # 获取健康状态信息（用于散点图着色）
            health_statuses = []
            try:
                if 'health_status' in df.columns:
                    # 通过索引对齐健康状态
                    pair_indices = item['pair_df'].index
                    pair_df_with_status = df.loc[pair_indices, [item['ind1'], item['ind2'], 'health_status']].dropna(subset=[item['ind1'], item['ind2']])
                    
                    if len(pair_df_with_status) > 0 and 'health_status' in pair_df_with_status.columns:
                        # 按照pair_df的顺序获取健康状态
                        health_statuses = []
                        for idx in item['pair_df'].index:
                            if idx in pair_df_with_status.index:
                                status = pair_df_with_status.loc[idx, 'health_status']
                                health_statuses.append(str(status) if pd.notna(status) else None)
                            else:
                                health_statuses.append(None)
                    else:
                        health_statuses = [None] * len(item['pair_df'])
                else:
                    health_statuses = [None] * len(item['pair_df'])
            except Exception as e:
                print(f"获取健康状态时出错: {e}")
                health_statuses = [None] * len(item['pair_df'])
            
            # 确保健康状态数组长度与数据点一致
            data_length = len(item['pair_df'])
            while len(health_statuses) < data_length:
                health_statuses.append(None)
            health_statuses = health_statuses[:data_length]
            
            # 安全地转换数据 - 只保留有效的数据点，不要将NaN转换为0
            try:
                x_values = item['pair_df'][item['ind1']].values
                y_values = item['pair_df'][item['ind2']].values
                
                # 过滤掉无效值（NaN、None、Inf等），只保留有效的数据点
                x_data = []
                y_data = []
                valid_health_statuses = []
                
                for i in range(len(x_values)):
                    x_val = x_values[i]
                    y_val = y_values[i]
                    
                    # 检查是否是有效数值
                    if pd.notna(x_val) and not np.isnan(x_val) and pd.notna(y_val) and not np.isnan(y_val):
                        try:
                            x_float = float(x_val)
                            y_float = float(y_val)
                            # 检查是否是有限数（不是inf或-inf）
                            if np.isfinite(x_float) and np.isfinite(y_float):
                                x_data.append(x_float)
                                y_data.append(y_float)
                                # 对应的健康状态（确保索引不越界）
                                if i < len(health_statuses):
                                    valid_health_statuses.append(health_statuses[i])
                                else:
                                    valid_health_statuses.append(None)
                        except (ValueError, TypeError, OverflowError):
                            # 无法转换为float或数值溢出，跳过这个点
                            continue
                
                # 确保至少有一些有效数据点
                if len(x_data) < 2 or len(y_data) < 2:
                    print(f"警告: {item['key']} 过滤后有效数据点不足: x={len(x_data)}, y={len(y_data)}, 原始数据点: {len(item['pair_df'])}")
                    # 如果数据点不足2个，无法绘制有意义的散点图，跳过
                    if len(x_data) < 2:
                        print(f"跳过 {item['key']}: 有效数据点不足 ({len(x_data)} < 2)")
                        continue
                    
                # 重新计算相关性（基于过滤后的有效数据）
                if len(x_data) >= 2 and len(y_data) >= 2:
                    try:
                        # 使用过滤后的数据重新计算相关性，确保准确性
                        filtered_corr = np.corrcoef(x_data, y_data)[0, 1]
                        if not np.isnan(filtered_corr) and np.isfinite(filtered_corr):
                            # 更新相关系数（使用过滤后的数据计算）
                            item['corr_value'] = float(filtered_corr)
                            item['abs_corr'] = abs(float(filtered_corr))
                            # 重新生成分析
                            analysis = analyze_correlation(item['corr_value'], item['label1'], item['label2'])
                            # 重新计算趋势线
                            if len(x_data) > 1:
                                try:
                                    coeffs = np.polyfit(x_data, y_data, 1)
                                    a, b = coeffs[0], coeffs[1]
                                    x_min, x_max = min(x_data), max(x_data)
                                    trend_x = [x_min, x_max]
                                    trend_y = [a * x_min + b, a * x_max + b]
                                except:
                                    trend_x = []
                                    trend_y = []
                    except Exception as e:
                        print(f"重新计算 {item['key']} 相关性时出错: {e}")
                        # 继续使用原始的相关性值
                
                # 确保数据完整性后再添加
                if len(x_data) >= 2 and len(y_data) >= 2 and len(x_data) == len(y_data):
                    correlation[item['key']] = {
                        'x': x_data,
                        'y': y_data,
                        'correlation': float(item['corr_value']),
                        'x_label': item['label1'],
                        'y_label': item['label2'],
                        'analysis': analysis,
                        'trend_x': trend_x,
                        'trend_y': trend_y,
                        'health_status': valid_health_statuses[:len(x_data)]  # 确保长度一致
                    }
                    print(f"[OK] 成功添加关联数据: {item['key']} ({item['label1']} vs {item['label2']}), 有效数据点: {len(x_data)}, 相关系数: {item['corr_value']:.3f}")
                else:
                    print(f"[SKIP] 跳过 {item['key']}: 数据不完整 (x={len(x_data)}, y={len(y_data)})")
            except Exception as e:
                import traceback
                print(f"处理 {item['key']} 关联数据时出错: {e}")
                print(traceback.format_exc())
                continue
        
        # 处理完成后的总结
        print(f"\n=== 关联数据处理完成 ===")
        print(f"处理了 {len(correlations_to_process)} 个关联，成功返回 {len(correlation)} 个关联数据")
        print(f"返回的关联键: {list(correlation.keys())}")
        if len(correlation) == 0:
            print("⚠️  警告: 没有返回任何关联数据！这可能是因为:")
            print("   1. 数据中某些字段完全缺失")
            print("   2. 数据点不足（至少需要2个有效数据点）")
            print("   3. 数据转换失败")
        else:
            for key in correlation.keys():
                data_points = len(correlation[key]['x'])
                corr_val = correlation[key]['correlation']
                print(f"   [OK] {key}: {data_points} 个数据点, 相关系数: {corr_val:.3f}")
        print("=" * 50 + "\n")
        
        # 时间趋势（最近30天，或使用筛选后的日期范围）
        trends = {}
        try:
            if start_date_str and end_date_str:
                trend_start = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                trend_end = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            else:
                trend_end = datetime.now().date()
                trend_start = trend_end - timedelta(days=29)
            
            trend_df = df[df['date'] >= pd.Timestamp(trend_start)]
            trend_df = trend_df[trend_df['date'] <= pd.Timestamp(trend_end)]
            
            # 四个模块的主要指标，优先包含整体健康评分
            trend_columns = ['overall_health_score', 'physical_activity', 'nutrition_score', 'bmi', 'alcohol']
            for col in trend_columns:
                if col not in trend_df.columns:
                    print(f"趋势数据: 字段 {col} 不存在")
                    continue
                
                # 确保有数据
                col_data = trend_df[col].dropna()
                if len(col_data) == 0:
                    print(f"趋势数据: 字段 {col} 没有有效数据")
                    continue
                
                try:
                    # 按日期分组计算平均值
                    daily_avg = trend_df.groupby(trend_df['date'].dt.date)[col].mean()
                    if len(daily_avg) > 0:
                        # 确保日期和值都是有效的
                        valid_dates = []
                        valid_values = []
                        for date_idx, val in daily_avg.items():
                            try:
                                if pd.notna(val) and not np.isnan(val) and np.isfinite(val):
                                    valid_dates.append(date_idx.strftime('%m-%d'))
                                    valid_values.append(float(val))
                            except:
                                continue
                        
                        if len(valid_dates) > 0 and len(valid_values) > 0:
                            trends[col] = {
                                'dates': valid_dates,
                                'values': valid_values
                            }
                            print(f"趋势数据: {col} 成功生成 {len(valid_dates)} 个数据点")
                        else:
                            print(f"趋势数据: {col} 过滤后没有有效数据")
                    else:
                        print(f"趋势数据: {col} 按日期分组后没有数据")
                except Exception as e:
                    print(f"处理 {col} 趋势数据时出错: {e}")
                    import traceback
                    print(traceback.format_exc())
                    continue
            
            print(f"最终返回 {len(trends)} 个趋势数据: {list(trends.keys())}")
        except Exception as e:
            print(f"处理趋势数据时出错: {e}")
            import traceback
            print(traceback.format_exc())
            trends = {}
        
        # 计算相关性矩阵（用于热力图）
        correlation_matrix = {}
        try:
            numeric_columns = [
                # 运动指标
                'physical_activity', 'steps', 'aerobic_exercise', 'strength_training',
                # 营养指标
                'nutrition_score', 'calories', 'protein', 'glucose', 'vitamins', 'dietary_fiber',
                # 睡眠指标
                'sleep_duration', 'sleep_quality',
                # 其他健康指标
                'stress_level', 'heart_rate', 'mindfulness', 'water_intake',
                'bmi', 'alcohol', 'smoking', 'overall_health_score'
            ]
            indicator_labels = {
                # 运动指标
                'physical_activity': '体力活动',
                'steps': '步数',
                'aerobic_exercise': '有氧运动',
                'strength_training': '力量训练',
                # 营养指标
                'nutrition_score': '营养评分',
                'calories': '卡路里',
                'protein': '蛋白质',
                'glucose': '葡萄糖',
                'vitamins': '维生素',
                'dietary_fiber': '膳食纤维',
                # 睡眠指标
                'sleep_duration': '睡眠时长',
                'sleep_quality': '睡眠质量',
                # 其他健康指标
                'stress_level': '压力水平',
                'heart_rate': '心率',
                'mindfulness': '正念',
                'water_intake': '水分摄入',
                'bmi': 'BMI',
                'alcohol': '酒精',
                'smoking': '吸烟',
                'overall_health_score': '总体健康评分'
            }
            
            # 构建相关性矩阵数据
            matrix_data = []
            matrix_labels = []
            
            # 先找出有足够数据的列
            valid_columns = []
            for col in numeric_columns:
                if col in df.columns:
                    valid_count = df[col].notna().sum()
                    if valid_count >= 2:  # 至少需要2个数据点才能计算相关性
                        valid_columns.append(col)
            
            # 构建矩阵
            for col1 in valid_columns:
                matrix_labels.append(indicator_labels.get(col1, col1))
                row_data = []
                for col2 in valid_columns:
                    if col1 == col2:
                        # 对角线设为1.0（自己与自己的相关系数为1）
                        row_data.append(1.0)
                        continue
                    
                    try:
                        pair_df = df[[col1, col2]].dropna()
                        if len(pair_df) > 1:
                            corr_val = pair_df[col1].corr(pair_df[col2])
                            if pd.isna(corr_val) or np.isnan(corr_val):
                                row_data.append(0.0)
                            else:
                                # 确保值在-1到1之间
                                corr_val = max(-1.0, min(1.0, float(corr_val)))
                                row_data.append(corr_val)
                        else:
                            row_data.append(0.0)
                    except Exception as e:
                        print(f"计算 {col1} 和 {col2} 相关性矩阵时出错: {e}")
                        row_data.append(0.0)
                
                # 确保行数据长度正确
                if len(row_data) == len(valid_columns):
                    matrix_data.append(row_data)
                else:
                    # 如果长度不匹配，重新构建这一行
                    row_data = []
                    for col2 in valid_columns:
                        if col1 == col2:
                            row_data.append(1.0)  # 对角线设为1.0
                        else:
                            row_data.append(0.0)
                    matrix_data.append(row_data)
            
            correlation_matrix = {
                'data': matrix_data,
                'labels': matrix_labels
            }
        except Exception as e:
            print(f"构建相关性矩阵时出错: {e}")
            import traceback
            print(traceback.format_exc())
            correlation_matrix = {
                'data': [],
                'labels': []
            }
        
        # 计算体力活动达标率（每天至少30分钟）
        physical_activity_compliance_rate = 0.0
        if 'physical_activity' in df.columns and df['physical_activity'].notna().any():
            physical_activity_data = df['physical_activity'].dropna()
            if len(physical_activity_data) > 0:
                # 统计达标记录数（>= 30分钟）
                compliant_count = (physical_activity_data >= 30).sum()
                physical_activity_compliance_rate = (compliant_count / len(physical_activity_data)) * 100.0
        
        response_data = {
            'overall_stats': overall_stats,
            'health_status_distribution': health_status_distribution,
            'distribution': distribution,
            'correlation': correlation,
            'correlation_matrix': correlation_matrix,
            'trends': trends,
            'total_records': len(records),
            'total_users': len(df['user_id'].unique()) if 'user_id' in df.columns else 0,
            'physical_activity_compliance_rate': round(physical_activity_compliance_rate, 1)
        }
        
        print(f"返回API响应: 关联数据数量 = {len(correlation)}, 关联键 = {list(correlation.keys())}")
        print(f"总记录数: {response_data['total_records']}, 总用户数: {response_data['total_users']}")
        print(f"统计信息字段数: {len(response_data['overall_stats'])}")
        if response_data['overall_stats']:
            print(f"统计信息示例: {list(response_data['overall_stats'].keys())[:5]}")
        
        return jsonify({
            'success': True,
            'data': response_data,
            'has_data': True
        })
    except Exception as e:
        import traceback
        import sys
        error_trace = traceback.format_exc()
        # 安全地打印错误信息，避免编码问题
        try:
            print(f"获取大屏数据错误: {str(e)}")
            print(f"错误追踪: {error_trace}")
        except UnicodeEncodeError:
            # 如果打印失败，使用安全的错误信息
            error_msg = str(e).encode('ascii', 'ignore').decode('ascii')
            print(f"获取大屏数据错误: {error_msg}")
        
        return jsonify({
            'success': False, 
            'message': str(e),
            'error_detail': error_trace
        }), 500


