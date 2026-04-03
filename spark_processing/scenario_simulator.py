import pandas as pd
import numpy as np
from typing import List, Dict, Any

class ScenarioSimulator:
    def __init__(self):
        pass
    
    def simulate_single_factor(self, model, predictor, customer_data, factor_name, factor_values):
        """单因素调整模拟"""
        results = []
        
        for value in factor_values:
            # 创建修改后的客户数据
            modified_data = customer_data.copy()
            modified_data[factor_name] = value
            
            # 预测
            prediction = predictor.predict_single(model, modified_data)
            probability = predictor.get_prediction_probability(prediction)
            
            results.append({
                'factor': factor_name,
                'value': value,
                'churn_probability': probability
            })
        
        return pd.DataFrame(results)
    
    def simulate_multi_factor(self, model, predictor, customer_data, factor_changes):
        """多因素组合模拟"""
        # 创建修改后的客户数据
        modified_data = customer_data.copy()
        
        # 应用所有因素变化
        for factor_name, value in factor_changes.items():
            modified_data[factor_name] = value
        
        # 预测
        prediction = predictor.predict_single(model, modified_data)
        probability = predictor.get_prediction_probability(prediction)
        
        return {
            'modified_factors': factor_changes,
            'churn_probability': probability
        }
    
    def sensitivity_analysis(self, model, predictor, customer_data, factors, value_ranges):
        """敏感度分析"""
        results = []
        
        for factor_name in factors:
            if factor_name in value_ranges:
                values = value_ranges[factor_name]
                
                for value in values:
                    # 创建修改后的客户数据
                    modified_data = customer_data.copy()
                    modified_data[factor_name] = value
                    
                    # 预测
                    prediction = predictor.predict_single(model, modified_data)
                    probability = predictor.get_prediction_probability(prediction)
                    
                    results.append({
                        'factor': factor_name,
                        'value': value,
                        'churn_probability': probability
                    })
        
        return pd.DataFrame(results)
    
    def calculate_roi(self, intervention_cost, churn_probability_before, churn_probability_after, customer_lifetime_value):
        """计算干预措施的ROI"""
        # 计算干预前后的流失概率差
        risk_reduction = churn_probability_before - churn_probability_after
        
        # 计算预期收益
        expected_benefit = risk_reduction * customer_lifetime_value
        
        # 计算ROI
        roi = (expected_benefit - intervention_cost) / intervention_cost
        
        return {
            'intervention_cost': intervention_cost,
            'expected_benefit': expected_benefit,
            'roi': roi
        }
