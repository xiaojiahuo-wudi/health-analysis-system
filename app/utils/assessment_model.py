"""
智能健康评估模型
使用机器学习算法自动判断健康状态（Poor/Average/Good）
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import pickle
import os
from pathlib import Path

class HealthAssessmentModel:
    """健康状态评估模型"""
    
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.feature_columns = [
            # 运动指标
            'physical_activity', 'steps', 'aerobic_exercise', 'strength_training',
            # 营养指标 - 总体
            'nutrition_score', 'calories',
            # 营养指标 - 细分
            'protein', 'glucose', 'vitamins', 'dietary_fiber',
            # 睡眠指标
            'sleep_duration', 'sleep_quality',
            # 其他健康指标
            'stress_level', 'heart_rate', 'mindfulness', 'water_intake',
            'bmi', 'alcohol', 'smoking',
            # 健康评分
            'overall_health_score'
        ]
        self.model_path = Path(__file__).parent.parent.parent / 'database' / 'health_model.pkl'
        self.scaler_path = Path(__file__).parent.parent.parent / 'database' / 'health_scaler.pkl'
    
    def train(self, df):
        """
        训练模型
        df: 包含特征列和health_status标签的DataFrame
        """
        # 准备特征和标签
        X = df[self.feature_columns].fillna(0)
        y = df['health_status']
        
        # 数据标准化
        X_scaled = self.scaler.fit_transform(X)
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # 训练随机森林模型
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            class_weight='balanced'
        )
        self.model.fit(X_train, y_train)
        
        # 保存模型和scaler
        self.save_model()
        
        # 计算准确率
        train_score = self.model.score(X_train, y_train)
        test_score = self.model.score(X_test, y_test)
        
        return {
            'train_accuracy': train_score,
            'test_accuracy': test_score
        }
    
    def predict(self, data):
        """
        预测健康状态
        data: dict或DataFrame，包含特征值
        """
        if self.model is None:
            self.load_model()
        
        if self.model is None:
            # 如果模型不存在，使用规则基础的方法
            return self._rule_based_predict(data)
        
        # 转换为DataFrame
        if isinstance(data, dict):
            df = pd.DataFrame([data])
        else:
            df = data.copy()
        
        # 确保所有特征列存在
        for col in self.feature_columns:
            if col not in df.columns:
                df[col] = 0
        
        # 填充缺失值
        X = df[self.feature_columns].fillna(0)
        
        # 标准化
        X_scaled = self.scaler.transform(X)
        
        # 预测
        predictions = self.model.predict(X_scaled)
        
        if len(predictions) == 1:
            return predictions[0]
        return predictions
    
    def _rule_based_predict(self, data):
        """
        基于规则的预测方法（当模型未训练时使用）
        """
        score = 0
        
        # 运动评分 (0-20分)
        physical_activity = data.get('physical_activity', 0) or 0
        aerobic_exercise = data.get('aerobic_exercise', 0) or 0
        strength_training = data.get('strength_training', 0) or 0
        total_exercise = physical_activity + aerobic_exercise + strength_training
        if total_exercise >= 1.0:
            score += 20
        elif total_exercise >= 0.5:
            score += 12
        elif total_exercise > 0:
            score += 5
        
        # 营养评分 (0-20分)
        nutrition = data.get('nutrition_score', 0) or 0
        protein = data.get('protein', 0) or 0
        vitamins = data.get('vitamins', 0) or 0
        dietary_fiber = data.get('dietary_fiber', 0) or 0
        if nutrition >= 80 and protein >= 50 and vitamins >= 100 and dietary_fiber >= 25:
            score += 20
        elif nutrition >= 60:
            score += 12
        elif nutrition >= 40:
            score += 5
        
        # 睡眠评分 (0-15分)
        sleep_duration = data.get('sleep_duration', 0) or 0
        sleep_quality = data.get('sleep_quality', 0) or 0
        if 7 <= sleep_duration <= 9 and sleep_quality >= 70:
            score += 15
        elif 6 <= sleep_duration <= 10 and sleep_quality >= 50:
            score += 9
        elif sleep_duration > 0:
            score += 3
        
        # 压力和其他指标 (0-15分)
        stress = data.get('stress_level', 50) or 50
        mindfulness = data.get('mindfulness', 0) or 0
        if stress <= 30 and mindfulness >= 70:
            score += 15
        elif stress <= 50:
            score += 9
        elif stress <= 70:
            score += 3
        
        # 生活方式 (0-15分)
        water_intake = data.get('water_intake', 0) or 0
        alcohol = data.get('alcohol', 0) or 0
        smoking = data.get('smoking', 0) or 0
        bmi = data.get('bmi', 0) or 0
        lifestyle_score = 0
        if water_intake >= 1.5:  # 1.5升以上
            lifestyle_score += 5
        if 18.5 <= bmi <= 24.9:  # 正常BMI
            lifestyle_score += 5
        if alcohol <= 2 and smoking == 0:  # 低酒精，不吸烟
            lifestyle_score += 5
        score += lifestyle_score
        
        # 总体健康评分 (0-15分)
        overall = data.get('overall_health_score', 0) or 0
        if overall >= 80:
            score += 15
        elif overall >= 60:
            score += 9
        elif overall >= 40:
            score += 3
        
        # 根据总分判断
        if score >= 70:
            return 'Good'
        elif score >= 35:
            return 'Average'
        else:
            return 'Poor'
    
    def save_model(self):
        """保存模型"""
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.model_path, 'wb') as f:
            pickle.dump(self.model, f)
        with open(self.scaler_path, 'wb') as f:
            pickle.dump(self.scaler, f)
    
    def load_model(self):
        """加载模型"""
        if self.model_path.exists() and self.scaler_path.exists():
            try:
                with open(self.model_path, 'rb') as f:
                    self.model = pickle.load(f)
                with open(self.scaler_path, 'rb') as f:
                    self.scaler = pickle.load(f)
                return True
            except Exception as e:
                print(f"加载模型失败: {e}")
                self.model = None
                return False
        return False




