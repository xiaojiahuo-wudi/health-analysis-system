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
            'physical_activity', 'steps', 'nutrition_score', 'calories',
            'sleep_duration', 'sleep_quality', 'stress_level', 'heart_rate'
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
        
        # 运动评分 (0-25分)
        if data.get('physical_activity', 0) >= 0.5:
            score += 25
        elif data.get('physical_activity', 0) >= 0.3:
            score += 15
        elif data.get('physical_activity', 0) > 0:
            score += 5
        
        # 营养评分 (0-25分)
        nutrition = data.get('nutrition_score', 0)
        if nutrition >= 80:
            score += 25
        elif nutrition >= 60:
            score += 15
        elif nutrition >= 40:
            score += 5
        
        # 睡眠评分 (0-25分)
        sleep_duration = data.get('sleep_duration', 0)
        sleep_quality = data.get('sleep_quality', 0)
        if 7 <= sleep_duration <= 9 and sleep_quality >= 70:
            score += 25
        elif 6 <= sleep_duration <= 10 and sleep_quality >= 50:
            score += 15
        elif sleep_duration > 0:
            score += 5
        
        # 压力评分 (0-25分)
        stress = data.get('stress_level', 50)
        if stress <= 30:
            score += 25
        elif stress <= 50:
            score += 15
        elif stress <= 70:
            score += 5
        
        # 根据总分判断
        if score >= 75:
            return 'Good'
        elif score >= 40:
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
            except Exception as e:
                print(f"加载模型失败: {e}")
                self.model = None


