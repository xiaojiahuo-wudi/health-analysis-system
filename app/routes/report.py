from flask import Blueprint, request, jsonify, render_template, make_response
from flask_login import login_required, current_user
import pandas as pd
from datetime import datetime, timedelta
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from io import BytesIO
import os
import sys
from app import db
from app.models import HealthData
from app.utils import HealthAssessmentModel

bp = Blueprint('report', __name__, url_prefix='/report')

# 注册中文字体
def register_chinese_fonts():
    """注册中文字体"""
    try:
        # Windows系统常见中文字体路径
        if sys.platform == 'win32':
            font_paths = [
                'C:/Windows/Fonts/simsun.ttc',  # 宋体
                'C:/Windows/Fonts/simhei.ttf',  # 黑体
                'C:/Windows/Fonts/msyh.ttc',    # 微软雅黑
                'C:/Windows/Fonts/simkai.ttf',  # 楷体
            ]
        else:
            # Linux/Mac系统字体路径
            font_paths = [
                '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',  # 文泉驿微米黑
                '/System/Library/Fonts/PingFang.ttc',  # macOS 苹方
            ]
        
        # 尝试注册字体
        chinese_font_registered = False
        for font_path in font_paths:
            if os.path.exists(font_path):
                try:
                    pdfmetrics.registerFont(TTFont('ChineseFont', font_path))
                    chinese_font_registered = True
                    break
                except Exception as e:
                    continue
        
        # 如果没有找到系统字体，使用默认字体（可能不支持中文）
        if not chinese_font_registered:
            return 'Helvetica'
        
        return 'ChineseFont'
    except Exception:
        # 如果注册失败，返回默认字体
        return 'Helvetica'

# 全局注册字体
CHINESE_FONT = register_chinese_fonts()

@bp.route('/')
@login_required
def index():
    """报告页面"""
    return render_template('report/index.html')

@bp.route('/generate', methods=['POST'])
@login_required
def generate():
    """生成健康分析报告"""
    try:
        data = request.get_json()
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        
        # 查询数据
        query = HealthData.query.filter_by(user_id=current_user.id)
        
        if start_date:
            query = query.filter(HealthData.date >= datetime.strptime(start_date, '%Y-%m-%d').date())
        if end_date:
            query = query.filter(HealthData.date <= datetime.strptime(end_date, '%Y-%m-%d').date())
        
        records = query.order_by(HealthData.date).all()
        
        if not records:
            return jsonify({'success': False, 'message': '所选时间段内没有数据'}), 400
        
        # 转换为DataFrame
        data_list = [record.to_dict() for record in records]
        df = pd.DataFrame(data_list)
        
        # 确保日期列是datetime类型
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
        
        # 生成PDF报告
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        elements = []
        
        # 样式
        styles = getSampleStyleSheet()
        
        # 创建支持中文的样式
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontName=CHINESE_FONT,
            fontSize=24,
            textColor=colors.HexColor('#2c3e50'),
            spaceAfter=30,
            alignment=1  # 居中
        )
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontName=CHINESE_FONT,
            fontSize=16,
            textColor=colors.HexColor('#34495e'),
            spaceAfter=12,
            spaceBefore=12
        )
        
        # 创建支持中文的普通样式
        normal_style = ParagraphStyle(
            'ChineseNormal',
            parent=styles['Normal'],
            fontName=CHINESE_FONT,
            fontSize=10
        )
        
        # 创建支持中文的表格样式
        table_header_style = ParagraphStyle(
            'TableHeader',
            fontName=CHINESE_FONT,
            fontSize=12,
            textColor=colors.whitesmoke,
            alignment=1
        )
        
        table_body_style = ParagraphStyle(
            'TableBody',
            fontName=CHINESE_FONT,
            fontSize=9,
            alignment=1
        )
        
        # 标题
        elements.append(Paragraph('健康分析报告', title_style))
        elements.append(Spacer(1, 0.2*inch))
        
        # 报告信息
        info_data = [
            ['生成日期', datetime.now().strftime('%Y年%m月%d日')],
            ['用户', current_user.username],
            ['数据范围', f"{start_date or '最早'} 至 {end_date or '最新'}"],
            ['记录数量', str(len(records))]
        ]
        
        # 将表格数据转换为Paragraph以支持中文
        info_data_paragraphs = []
        for row in info_data:
            info_data_paragraphs.append([
                Paragraph(str(row[0]), normal_style),
                Paragraph(str(row[1]), normal_style)
            ])
        
        info_table = Table(info_data_paragraphs, colWidths=[2*inch, 4*inch])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#ecf0f1')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('TOPPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey)
        ]))
        elements.append(info_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # 统计分析
        elements.append(Paragraph('1. 数据统计分析', heading_style))
        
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
        
        column_names = {
            # 运动指标
            'physical_activity': '体力活动(小时)',
            'steps': '步数',
            'aerobic_exercise': '有氧运动(小时)',
            'strength_training': '力量训练(小时)',
            # 营养指标
            'nutrition_score': '营养评分',
            'calories': '卡路里',
            'protein': '蛋白质(克)',
            'glucose': '葡萄糖',
            'vitamins': '维生素',
            'dietary_fiber': '膳食纤维(克)',
            # 睡眠指标
            'sleep_duration': '睡眠时长(小时)',
            'sleep_quality': '睡眠质量',
            # 其他健康指标
            'stress_level': '压力水平',
            'heart_rate': '心率',
            'mindfulness': '正念',
            'water_intake': '水分摄入(升)',
            'bmi': '体重指数(BMI)',
            'alcohol': '酒精(单位)',
            'smoking': '吸烟(支)',
            'overall_health_score': '总体健康评分'
        }
        
        # 根据数据量决定显示哪些统计信息
        data_count = len(df)
        if data_count == 1:
            # 只有一条数据，显示实际值
            stats_data = [[
                Paragraph('指标', table_header_style),
                Paragraph('数值', table_header_style)
            ]]
            for col in numeric_columns:
                if col in df.columns and df[col].notna().any():
                    value = df[col].iloc[0]
                    stats_data.append([
                        Paragraph(column_names.get(col, col), table_body_style),
                        Paragraph(f"{value:.2f}", table_body_style)
                    ])
            
            if len(stats_data) > 1:
                stats_table = Table(stats_data, colWidths=[3*inch, 3*inch])
                stats_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                    ('FONTSIZE', (0, 1), (-1, -1), 9)
                ]))
                elements.append(stats_table)
                elements.append(Spacer(1, 0.3*inch))
        else:
            # 多条数据，显示统计信息
            stats_data = [[
                Paragraph('指标', table_header_style),
                Paragraph('平均值', table_header_style),
                Paragraph('中位数', table_header_style),
                Paragraph('最小值', table_header_style),
                Paragraph('最大值', table_header_style)
            ]]
            for col in numeric_columns:
                if col in df.columns and df[col].notna().any():
                    stats_data.append([
                        Paragraph(column_names.get(col, col), table_body_style),
                        Paragraph(f"{df[col].mean():.2f}", table_body_style),
                        Paragraph(f"{df[col].median():.2f}", table_body_style),
                        Paragraph(f"{df[col].min():.2f}", table_body_style),
                        Paragraph(f"{df[col].max():.2f}", table_body_style)
                    ])
            
            if len(stats_data) > 1:
                stats_table = Table(stats_data, colWidths=[1.5*inch, 1*inch, 1*inch, 1*inch, 1*inch])
                stats_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                    ('FONTSIZE', (0, 1), (-1, -1), 9)
                ]))
                elements.append(stats_table)
                elements.append(Spacer(1, 0.3*inch))
        
        # 健康状态分布
        if 'health_status' in df.columns and df['health_status'].notna().any():
            elements.append(Paragraph('2. 健康状态分布', heading_style))
            status_counts = df['health_status'].value_counts()
            
            status_data = [[
                Paragraph('健康状态', table_header_style),
                Paragraph('记录数', table_header_style),
                Paragraph('占比', table_header_style)
            ]]
            total = len(df[df['health_status'].notna()])
            for status, count in status_counts.items():
                percentage = (count / total) * 100
                status_data.append([
                    Paragraph(str(status), table_body_style),
                    Paragraph(str(count), table_body_style),
                    Paragraph(f"{percentage:.1f}%", table_body_style)
                ])
            
            status_table = Table(status_data, colWidths=[2*inch, 2*inch, 2*inch])
            status_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2ecc71')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey)
            ]))
            elements.append(status_table)
            elements.append(Spacer(1, 0.3*inch))
        
        # 建议
        elements.append(Paragraph('3. 健康建议', heading_style))
        
        suggestions = []
        
        # 基于数据的建议
        if 'sleep_duration' in df.columns and df['sleep_duration'].mean() < 7:
            suggestions.append("您的平均睡眠时长偏少，建议每天保持7-9小时的睡眠时间。")
        
        if 'nutrition_score' in df.columns and df['nutrition_score'].mean() < 60:
            suggestions.append("您的营养评分偏低，建议改善饮食习惯，增加营养摄入。")
        
        if 'physical_activity' in df.columns and df['physical_activity'].mean() < 30:
            suggestions.append("您的运动量偏少，建议每天至少进行30分钟的中等强度运动。")
        
        if 'stress_level' in df.columns and df['stress_level'].mean() > 60:
            suggestions.append("您的压力水平较高，建议采取放松措施，如冥想、瑜伽等。")
        
        if not suggestions:
            suggestions.append("您的健康数据整体良好，请继续保持健康的生活方式。")
        
        for suggestion in suggestions:
            elements.append(Paragraph(f"• {suggestion}", normal_style))
            elements.append(Spacer(1, 0.1*inch))
        
        # 构建PDF
        doc.build(elements)
        buffer.seek(0)
        
        # 返回PDF响应
        response = make_response(buffer.getvalue())
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename=health_report_{datetime.now().strftime("%Y%m%d")}.pdf'
        
        return response
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@bp.route('/weekly', methods=['POST'])
@login_required
def generate_weekly():
    """生成周报（自动分析最近一周的身体表现）"""
    try:
        data = request.get_json() or {}
        base_date_str = data.get('base_date')  # 可选的基准日期，默认为今天
        
        if base_date_str:
            base_date = datetime.strptime(base_date_str, '%Y-%m-%d').date()
        else:
            base_date = datetime.now().date()
        
        # 计算一周的开始和结束日期（最近7天）
        end_date = base_date
        start_date = end_date - timedelta(days=6)  # 包含今天，所以是6天前
        
        # 查询数据
        query = HealthData.query.filter_by(user_id=current_user.id)
        query = query.filter(HealthData.date >= start_date, HealthData.date <= end_date)
        records = query.order_by(HealthData.date).all()
        
        if not records:
            return jsonify({'success': False, 'message': f'{start_date} 至 {end_date} 期间没有数据记录'}), 400
        
        # 转换为DataFrame
        data_list = [record.to_dict() for record in records]
        df = pd.DataFrame(data_list)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # 生成PDF报告
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        elements = []
        
        # 样式（复用前面的样式定义）
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontName=CHINESE_FONT,
            fontSize=24,
            textColor=colors.HexColor('#2c3e50'),
            spaceAfter=30,
            alignment=1
        )
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontName=CHINESE_FONT,
            fontSize=16,
            textColor=colors.HexColor('#34495e'),
            spaceAfter=12,
            spaceBefore=12
        )
        normal_style = ParagraphStyle(
            'ChineseNormal',
            parent=styles['Normal'],
            fontName=CHINESE_FONT,
            fontSize=10
        )
        table_header_style = ParagraphStyle(
            'TableHeader',
            fontName=CHINESE_FONT,
            fontSize=12,
            textColor=colors.whitesmoke,
            alignment=1
        )
        table_body_style = ParagraphStyle(
            'TableBody',
            fontName=CHINESE_FONT,
            fontSize=9,
            alignment=1
        )
        
        # 标题
        elements.append(Paragraph('周度健康报告', title_style))
        elements.append(Spacer(1, 0.2*inch))
        
        # 报告信息
        week_label = f"{start_date.strftime('%Y年%m月%d日')} 至 {end_date.strftime('%Y年%m月%d日')}"
        info_data = [
            ['生成日期', datetime.now().strftime('%Y年%m月%d日')],
            ['用户', current_user.username],
            ['报告周期', week_label],
            ['记录天数', f"{len(df)} 天"]
        ]
        
        info_data_paragraphs = []
        for row in info_data:
            info_data_paragraphs.append([
                Paragraph(str(row[0]), normal_style),
                Paragraph(str(row[1]), normal_style)
            ])
        
        info_table = Table(info_data_paragraphs, colWidths=[2*inch, 4*inch])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#ecf0f1')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('TOPPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey)
        ]))
        elements.append(info_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # 1. 本周身体表现总结
        elements.append(Paragraph('1. 本周身体表现总结', heading_style))
        
        column_names = {
            # 运动指标
            'physical_activity': '体力活动(小时)',
            'steps': '步数',
            'aerobic_exercise': '有氧运动(小时)',
            'strength_training': '力量训练(小时)',
            # 营养指标
            'nutrition_score': '营养评分',
            'calories': '卡路里',
            'protein': '蛋白质(克)',
            'glucose': '葡萄糖',
            'vitamins': '维生素',
            'dietary_fiber': '膳食纤维(克)',
            # 睡眠指标
            'sleep_duration': '睡眠时长(小时)',
            'sleep_quality': '睡眠质量',
            # 其他健康指标
            'stress_level': '压力水平',
            'heart_rate': '心率',
            'mindfulness': '正念',
            'water_intake': '水分摄入(升)',
            'bmi': '体重指数(BMI)',
            'alcohol': '酒精(单位)',
            'smoking': '吸烟(支)',
            'overall_health_score': '总体健康评分'
        }
        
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
        
        if len(df) == 1:
            # 只有一天数据
            elements.append(Paragraph(f"本周您记录了 {len(df)} 天的数据。以下是您的健康指标：", normal_style))
            elements.append(Spacer(1, 0.1*inch))
            
            daily_data = [[
                Paragraph('指标', table_header_style),
                Paragraph('数值', table_header_style)
            ]]
            for col in numeric_columns:
                if col in df.columns and df[col].notna().any():
                    value = df[col].iloc[0]
                    daily_data.append([
                        Paragraph(column_names.get(col, col), table_body_style),
                        Paragraph(f"{value:.2f}", table_body_style)
                    ])
            
            if len(daily_data) > 1:
                daily_table = Table(daily_data, colWidths=[3*inch, 3*inch])
                daily_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                    ('FONTSIZE', (0, 1), (-1, -1), 9)
                ]))
                elements.append(daily_table)
                elements.append(Spacer(1, 0.2*inch))
                elements.append(Paragraph("提示：持续记录一周的数据，系统将为您提供更详细的身体表现分析和趋势对比。", 
                                        ParagraphStyle('Hint', parent=normal_style, textColor=colors.HexColor('#7f8c8d'), fontSize=9)))
        else:
            # 多天数据，显示统计和趋势
            elements.append(Paragraph(f"本周您记录了 {len(df)} 天的数据，以下是本周的平均表现：", normal_style))
            elements.append(Spacer(1, 0.1*inch))
            
            stats_data = [[
                Paragraph('指标', table_header_style),
                Paragraph('本周平均', table_header_style),
                Paragraph('最高值', table_header_style),
                Paragraph('最低值', table_header_style),
                Paragraph('变化趋势', table_header_style)
            ]]
            
            for col in numeric_columns:
                if col in df.columns and df[col].notna().any():
                    col_data = df[col].dropna()
                    if len(col_data) >= 2:
                        # 计算趋势（简单线性回归斜率）
                        first_half = col_data.iloc[:len(col_data)//2].mean()
                        second_half = col_data.iloc[len(col_data)//2:].mean()
                        trend = "↑ 上升" if second_half > first_half * 1.05 else ("↓ 下降" if second_half < first_half * 0.95 else "→ 稳定")
                    else:
                        trend = "数据不足"
                    
                    stats_data.append([
                        Paragraph(column_names.get(col, col), table_body_style),
                        Paragraph(f"{col_data.mean():.2f}", table_body_style),
                        Paragraph(f"{col_data.max():.2f}", table_body_style),
                        Paragraph(f"{col_data.min():.2f}", table_body_style),
                        Paragraph(trend, table_body_style)
                    ])
            
            if len(stats_data) > 1:
                stats_table = Table(stats_data, colWidths=[1.2*inch, 1*inch, 1*inch, 1*inch, 1.2*inch])
                stats_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                    ('FONTSIZE', (0, 1), (-1, -1), 9)
                ]))
                elements.append(stats_table)
        
        elements.append(Spacer(1, 0.3*inch))
        
        # 2. 每日数据明细（如果有2天以上数据）
        if len(df) > 1:
            elements.append(Paragraph('2. 每日数据明细', heading_style))
            
            # 选择关键指标展示
            key_columns = ['date', 'sleep_duration', 'physical_activity', 'nutrition_score', 'steps']
            available_columns = [col for col in key_columns if col in df.columns]
            
            daily_data = [[Paragraph('日期', table_header_style)]]
            for col in available_columns[1:]:  # 跳过date列
                daily_data[0].append(Paragraph(column_names.get(col, col), table_header_style))
            
            for _, row in df.iterrows():
                date_str = row['date'].strftime('%m月%d日')
                row_data = [Paragraph(date_str, table_body_style)]
                for col in available_columns[1:]:
                    value = row.get(col)
                    if pd.notna(value):
                        row_data.append(Paragraph(f"{value:.2f}", table_body_style))
                    else:
                        row_data.append(Paragraph("-", table_body_style))
                daily_data.append(row_data)
            
            if len(daily_data) > 1:
                col_widths = [1.5*inch] + [1.3*inch] * (len(daily_data[0]) - 1)
                daily_table = Table(daily_data, colWidths=col_widths)
                daily_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2ecc71')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('FONTSIZE', (0, 0), (-1, 0), 11),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                    ('TOPPADDING', (0, 0), (-1, 0), 10),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                    ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')])
                ]))
                elements.append(daily_table)
                elements.append(Spacer(1, 0.3*inch))
        
        # 3. 健康状态评估
        if 'health_status' in df.columns and df['health_status'].notna().any():
            elements.append(Paragraph('3. 健康状态评估', heading_style))
            status_counts = df['health_status'].value_counts()
            
            status_data = [[
                Paragraph('健康状态', table_header_style),
                Paragraph('出现次数', table_header_style),
                Paragraph('占比', table_header_style)
            ]]
            total = len(df[df['health_status'].notna()])
            for status, count in status_counts.items():
                percentage = (count / total) * 100
                status_data.append([
                    Paragraph(str(status), table_body_style),
                    Paragraph(str(count), table_body_style),
                    Paragraph(f"{percentage:.1f}%", table_body_style)
                ])
            
            status_table = Table(status_data, colWidths=[2*inch, 2*inch, 2*inch])
            status_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e74c3c')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey)
            ]))
            elements.append(status_table)
            elements.append(Spacer(1, 0.3*inch))
        
        # 4. 数据趋势分析（变好/变坏）
        if len(df) >= 2:
            elements.append(Paragraph('4. 数据趋势分析', heading_style))
            
            # 分析关键指标的变化趋势
            key_indicators_for_trend = [
                ('sleep_duration', '睡眠时长', '小时', True),  # True表示越高越好
                ('sleep_quality', '睡眠质量', '分', True),
                ('physical_activity', '运动时长', '小时', True),
                ('nutrition_score', '营养评分', '分', True),
                ('stress_level', '压力水平', '分', False),  # False表示越低越好
                ('overall_health_score', '总体健康评分', '分', True),
            ]
            
            trend_analysis = []
            for col, label, unit, higher_is_better in key_indicators_for_trend:
                if col in df.columns and df[col].notna().any():
                    col_data = df[col].dropna()
                    if len(col_data) >= 2:
                        # 计算前半周和后半周的平均值
                        mid_point = len(col_data) // 2
                        first_half = col_data.iloc[:mid_point].mean()
                        second_half = col_data.iloc[mid_point:].mean()
                        
                        # 计算变化百分比
                        if first_half != 0:
                            change_pct = ((second_half - first_half) / abs(first_half)) * 100
                        else:
                            change_pct = 0
                        
                        # 判断趋势
                        if higher_is_better:
                            if change_pct > 5:
                                trend = "↑ 变好"
                                trend_color = colors.HexColor('#2ecc71')
                            elif change_pct < -5:
                                trend = "↓ 变差"
                                trend_color = colors.HexColor('#e74c3c')
                            else:
                                trend = "→ 稳定"
                                trend_color = colors.HexColor('#7f8c8d')
                        else:
                            # 对于压力等越低越好的指标，逻辑相反
                            if change_pct < -5:
                                trend = "↑ 变好"
                                trend_color = colors.HexColor('#2ecc71')
                            elif change_pct > 5:
                                trend = "↓ 变差"
                                trend_color = colors.HexColor('#e74c3c')
                            else:
                                trend = "→ 稳定"
                                trend_color = colors.HexColor('#7f8c8d')
                        
                        avg_value = col_data.mean()
                        trend_analysis.append({
                            'label': label,
                            'avg': avg_value,
                            'unit': unit,
                            'trend': trend,
                            'change_pct': abs(change_pct),
                            'color': trend_color
                        })
            
            if trend_analysis:
                trend_data = [[
                    Paragraph('指标', table_header_style),
                    Paragraph('本周平均', table_header_style),
                    Paragraph('变化趋势', table_header_style)
                ]]
                
                for item in trend_analysis:
                    trend_style = ParagraphStyle(
                        'Trend',
                        parent=table_body_style,
                        textColor=item['color'],
                        fontName=CHINESE_FONT
                    )
                    trend_data.append([
                        Paragraph(item['label'], table_body_style),
                        Paragraph(f"{item['avg']:.1f} {item['unit']}", table_body_style),
                        Paragraph(item['trend'], trend_style)
                    ])
                
                trend_table = Table(trend_data, colWidths=[2.5*inch, 2*inch, 1.5*inch])
                trend_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                    ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                    ('FONTSIZE', (0, 1), (-1, -1), 10)
                ]))
                elements.append(trend_table)
                elements.append(Spacer(1, 0.3*inch))
        
        # 5. 健康建议
        elements.append(Paragraph('5. 健康建议', heading_style))
        
        suggestions = []
        improvements_needed = []
        
        # 基于数据的建议
        if 'sleep_duration' in df.columns and df['sleep_duration'].notna().any():
            avg_sleep = df['sleep_duration'].mean()
            col_data = df['sleep_duration'].dropna()
            if len(col_data) >= 2:
                mid_point = len(col_data) // 2
                first_half = col_data.iloc[:mid_point].mean()
                second_half = col_data.iloc[mid_point:].mean()
                is_improving = second_half > first_half * 1.05
                is_worsening = second_half < first_half * 0.95
                
                if avg_sleep < 6:
                    suggestions.append(f"本周平均睡眠时长仅{avg_sleep:.1f}小时，严重不足。")
                    improvements_needed.append(f"增加睡眠时间至每天7-9小时，建议晚上10点前准备休息。")
                    if is_worsening:
                        suggestions.append("⚠️ 睡眠时长呈下降趋势，需要立即改善。")
                elif avg_sleep < 7:
                    suggestions.append(f"本周平均睡眠时长为{avg_sleep:.1f}小时，略低于建议值。")
                    improvements_needed.append(f"建议增加睡眠时间至7-9小时，可以尝试提前30分钟上床。")
                    if is_improving:
                        suggestions.append("✓ 睡眠时长有改善趋势，请继续保持。")
                elif avg_sleep > 9:
                    suggestions.append(f"本周平均睡眠时长为{avg_sleep:.1f}小时，可能偏多。")
                    improvements_needed.append(f"建议保持在7-9小时的正常范围内，避免过度睡眠。")
        
        if 'nutrition_score' in df.columns and df['nutrition_score'].notna().any():
            avg_nutrition = df['nutrition_score'].mean()
            col_data = df['nutrition_score'].dropna()
            if len(col_data) >= 2:
                mid_point = len(col_data) // 2
                first_half = col_data.iloc[:mid_point].mean()
                second_half = col_data.iloc[mid_point:].mean()
                is_improving = second_half > first_half * 1.05
                is_worsening = second_half < first_half * 0.95
                
                if avg_nutrition < 60:
                    suggestions.append(f"本周平均营养评分为{avg_nutrition:.1f}分，偏低。")
                    improvements_needed.append(f"改善饮食习惯：增加蔬菜水果摄入（每天至少500g），增加优质蛋白质（鱼、蛋、豆类），减少高糖高脂食物。")
                    if is_worsening:
                        suggestions.append("⚠️ 营养评分呈下降趋势，需要关注饮食质量。")
                elif avg_nutrition >= 80:
                    suggestions.append(f"本周平均营养评分为{avg_nutrition:.1f}分，表现优秀！")
                    if is_improving:
                        suggestions.append("✓ 营养评分持续改善，请继续保持均衡的饮食。")
        
        if 'physical_activity' in df.columns and df['physical_activity'].notna().any():
            avg_activity = df['physical_activity'].mean()
            col_data = df['physical_activity'].dropna()
            if len(col_data) >= 2:
                mid_point = len(col_data) // 2
                first_half = col_data.iloc[:mid_point].mean()
                second_half = col_data.iloc[mid_point:].mean()
                is_improving = second_half > first_half * 1.05
                is_worsening = second_half < first_half * 0.95
                
                if avg_activity < 0.5:
                    suggestions.append(f"本周平均运动时长为{avg_activity:.1f}小时，偏少。")
                    improvements_needed.append(f"增加运动量：每天至少进行30分钟的中等强度运动，如快走、慢跑、游泳、骑自行车等。可以尝试每天步行8000步以上。")
                    if is_worsening:
                        suggestions.append("⚠️ 运动量呈下降趋势，需要增加运动频率。")
                elif avg_activity >= 1:
                    suggestions.append(f"本周平均运动时长为{avg_activity:.1f}小时，表现良好！")
                    if is_improving:
                        suggestions.append("✓ 运动量持续增加，坚持运动有助于维持健康。")
        
        if 'stress_level' in df.columns and df['stress_level'].notna().any():
            avg_stress = df['stress_level'].mean()
            col_data = df['stress_level'].dropna()
            if len(col_data) >= 2:
                mid_point = len(col_data) // 2
                first_half = col_data.iloc[:mid_point].mean()
                second_half = col_data.iloc[mid_point:].mean()
                is_improving = second_half < first_half * 0.95  # 压力越低越好
                is_worsening = second_half > first_half * 1.05
                
                if avg_stress > 70:
                    suggestions.append(f"本周平均压力水平为{avg_stress:.1f}，较高。")
                    improvements_needed.append(f"缓解压力：每天进行10-15分钟的冥想或深呼吸练习，尝试瑜伽、太极等放松活动，保证充足的休息时间，必要时寻求专业帮助。")
                    if is_worsening:
                        suggestions.append("⚠️ 压力水平呈上升趋势，需要立即采取减压措施。")
                elif avg_stress > 60:
                    suggestions.append(f"本周平均压力水平为{avg_stress:.1f}，略高。")
                    improvements_needed.append(f"适当休息，参与一些轻松的活动，如听音乐、阅读、散步等。")
                    if is_improving:
                        suggestions.append("✓ 压力水平有改善，请继续保持放松状态。")
        
        if len(df) == 1:
            suggestions.append("本周您只记录了1天的数据。建议每天持续记录，这样系统可以为您提供更准确的趋势分析和健康建议。")
        
        if not suggestions:
            suggestions.append("本周您的健康数据整体良好，请继续保持健康的生活方式！")
        
        for suggestion in suggestions:
            elements.append(Paragraph(f"• {suggestion}", normal_style))
            elements.append(Spacer(1, 0.1*inch))
        
        elements.append(Spacer(1, 0.2*inch))
        
        # 6. 需要改变的内容
        if improvements_needed:
            elements.append(Paragraph('6. 需要改变的内容', heading_style))
            for improvement in improvements_needed:
                elements.append(Paragraph(f"• {improvement}", normal_style))
                elements.append(Spacer(1, 0.1*inch))
        
        # 构建PDF
        doc.build(elements)
        buffer.seek(0)
        
        # 返回PDF响应
        response = make_response(buffer.getvalue())
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename=weekly_report_{base_date.strftime("%Y%m%d")}.pdf'
        
        return response
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@bp.route('/daily', methods=['POST'])
@login_required
def generate_daily():
    """生成日报（简洁明了的单日报告）"""
    try:
        data = request.get_json() or {}
        date_str = data.get('date')
        
        if not date_str:
            date_str = datetime.now().strftime('%Y-%m-%d')
        
        target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        # 查询当天的数据
        query = HealthData.query.filter_by(user_id=current_user.id)
        query = query.filter(HealthData.date == target_date)
        records = query.all()
        
        if not records:
            return jsonify({'success': False, 'message': f'{target_date} 没有数据记录'}), 400
        
        # 取第一条记录（通常一天只有一条）
        record = records[0]
        record_dict = record.to_dict()
        
        # 生成PDF报告
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        elements = []
        
        # 样式
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontName=CHINESE_FONT,
            fontSize=20,
            textColor=colors.HexColor('#2c3e50'),
            spaceAfter=20,
            alignment=1
        )
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontName=CHINESE_FONT,
            fontSize=14,
            textColor=colors.HexColor('#34495e'),
            spaceAfter=10,
            spaceBefore=10
        )
        normal_style = ParagraphStyle(
            'ChineseNormal',
            parent=styles['Normal'],
            fontName=CHINESE_FONT,
            fontSize=11
        )
        highlight_style = ParagraphStyle(
            'Highlight',
            parent=normal_style,
            fontSize=12,
            textColor=colors.HexColor('#3498db'),
            fontName=CHINESE_FONT
        )
        
        # 标题
        elements.append(Paragraph('健康日报', title_style))
        elements.append(Spacer(1, 0.2*inch))
        
        # 报告信息（简洁）
        info_text = f"日期：{target_date.strftime('%Y年%m月%d日')} | 用户：{current_user.username}"
        elements.append(Paragraph(info_text, normal_style))
        elements.append(Spacer(1, 0.3*inch))
        
        # 核心指标（只显示最重要的几个）
        elements.append(Paragraph('核心指标', heading_style))
        
        key_indicators = [
            ('睡眠时长', 'sleep_duration', '小时', 7, 9),
            ('睡眠质量', 'sleep_quality', '分', 70, 100),
            ('运动时长', 'physical_activity', '小时', 0.5, None),
            ('步数', 'steps', '步', 8000, None),
            ('营养评分', 'nutrition_score', '分', 70, 100),
            ('压力水平', 'stress_level', '分', None, 50),
            ('总体健康评分', 'overall_health_score', '分', 70, 100),
        ]
        
        key_data = []
        for label, field, unit, min_val, max_val in key_indicators:
            value = record_dict.get(field)
            if value is not None and pd.notna(value):
                value = float(value)
                status = ""
                if min_val is not None and value < min_val:
                    status = "⚠️ 偏低"
                elif max_val is not None and value > max_val:
                    status = "⚠️ 偏高"
                else:
                    status = "✓ 正常"
                
                key_data.append([
                    Paragraph(label, normal_style),
                    Paragraph(f"{value:.1f} {unit}", highlight_style),
                    Paragraph(status, normal_style)
                ])
        
        if key_data:
            key_table = Table(key_data, colWidths=[2*inch, 2*inch, 2*inch])
            key_table.setStyle(TableStyle([
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('FONTSIZE', (0, 0), (-1, -1), 11),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
            ]))
            elements.append(key_table)
        
        elements.append(Spacer(1, 0.3*inch))
        
        # 健康状态
        if record_dict.get('health_status'):
            status = record_dict['health_status']
            status_text = {
                'Good': '良好',
                'Average': '一般',
                'Poor': '较差'
            }
            status_color = {
                'Good': colors.HexColor('#2ecc71'),
                'Average': colors.HexColor('#f39c12'),
                'Poor': colors.HexColor('#e74c3c')
            }
            
            status_style = ParagraphStyle(
                'Status',
                parent=normal_style,
                fontSize=14,
                textColor=status_color.get(status, colors.black),
                fontName=CHINESE_FONT
            )
            
            elements.append(Paragraph('健康状态', heading_style))
            elements.append(Paragraph(f"今日健康状态：{status_text.get(status, status)}", status_style))
            elements.append(Spacer(1, 0.2*inch))
        
        # 简要建议（只显示最重要的1-2条）
        elements.append(Paragraph('今日建议', heading_style))
        
        suggestions = []
        
        # 睡眠建议
        sleep_duration = record_dict.get('sleep_duration')
        if sleep_duration is not None and pd.notna(sleep_duration):
            if sleep_duration < 6:
                suggestions.append("睡眠时长不足，建议今晚早点休息，保证7-9小时睡眠。")
            elif sleep_duration > 10:
                suggestions.append("睡眠时长偏多，建议保持规律作息。")
        
        # 运动建议
        physical_activity = record_dict.get('physical_activity')
        if physical_activity is not None and pd.notna(physical_activity):
            if physical_activity < 0.5:
                suggestions.append("今日运动量偏少，建议增加30分钟以上的运动。")
        
        # 压力建议
        stress_level = record_dict.get('stress_level')
        if stress_level is not None and pd.notna(stress_level):
            if stress_level > 70:
                suggestions.append("今日压力水平较高，建议适当放松，如深呼吸、听音乐等。")
        
        if not suggestions:
            suggestions.append("今日健康数据良好，请继续保持！")
        
        # 只显示前2条建议（保持简洁）
        for suggestion in suggestions[:2]:
            elements.append(Paragraph(f"• {suggestion}", normal_style))
            elements.append(Spacer(1, 0.1*inch))
        
        # 构建PDF
        doc.build(elements)
        buffer.seek(0)
        
        # 返回PDF响应
        response = make_response(buffer.getvalue())
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename=daily_report_{target_date.strftime("%Y%m%d")}.pdf'
        
        return response
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
