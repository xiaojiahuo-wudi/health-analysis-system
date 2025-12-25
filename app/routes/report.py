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
        
        numeric_columns = ['physical_activity', 'steps', 'nutrition_score', 'calories',
                          'sleep_duration', 'sleep_quality', 'stress_level', 'heart_rate']
        
        column_names = {
            'physical_activity': '运动时长(小时)',
            'steps': '步数',
            'nutrition_score': '营养评分',
            'calories': '卡路里',
            'sleep_duration': '睡眠时长(小时)',
            'sleep_quality': '睡眠质量',
            'stress_level': '压力水平',
            'heart_rate': '心率'
        }
        
        # 构建表格数据，使用Paragraph支持中文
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
        
        if 'physical_activity' in df.columns and df['physical_activity'].mean() < 0.5:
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
