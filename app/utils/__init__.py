from .assessment_model import HealthAssessmentModel
from functools import wraps
from flask import jsonify, redirect, url_for, flash
from flask_login import current_user

def admin_required(f):
    """管理员权限装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('请先登录', 'warning')
            return redirect(url_for('auth.login'))
        if current_user.role != 'admin':
            flash('需要管理员权限', 'error')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

__all__ = ['HealthAssessmentModel', 'admin_required']






