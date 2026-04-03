#!/usr/bin/env python3
"""
智能建议引擎模块
基于业务规则生成个性化的客户挽留策略
"""

import pandas as pd
from typing import List, Dict, Any

class RecommendationEngine:
    def __init__(self):
        # 初始化业务规则库
        self.rules = {
            'call_duration': {
                'condition': lambda x: x < 100,  # 月均通话时长低于100分钟
                'recommendations': [
                    {
                        'id': 1,
                        'action': 'Offer contract renewal discount',
                        'description': '提供20%的合约续订折扣',
                        'cost': 50,
                        'expected_impact': -0.25,
                        'priority': 'high'
                    },
                    {
                        'id': 2,
                        'action': 'Provide free call minutes',
                        'description': '赠送100分钟通话时长',
                        'cost': 20,
                        'expected_impact': -0.15,
                        'priority': 'medium'
                    }
                ]
            },
            'complaint_count': {
                'condition': lambda x: x > 2,  # 近3个月投诉次数超过2次
                'recommendations': [
                    {
                        'id': 3,
                        'action': 'Trigger VIP customer service',
                        'description': '触发VIP客服优先跟进流程',
                        'cost': 100,
                        'expected_impact': -0.30,
                        'priority': 'high'
                    },
                    {
                        'id': 4,
                        'action': 'Provide compensation',
                        'description': '提供50元话费补偿',
                        'cost': 50,
                        'expected_impact': -0.20,
                        'priority': 'medium'
                    }
                ]
            },
            'tenure': {
                'condition': lambda x: x < 6,  # 网龄少于6个月
                'recommendations': [
                    {
                        'id': 5,
                        'action': 'Launch new user care program',
                        'description': '启动新用户专属关怀计划',
                        'cost': 80,
                        'expected_impact': -0.25,
                        'priority': 'high'
                    },
                    {
                        'id': 6,
                        'action': 'Offer first month discount',
                        'description': '首月套餐费用5折',
                        'cost': 40,
                        'expected_impact': -0.15,
                        'priority': 'medium'
                    }
                ]
            },
            'monthly_charges': {
                'condition': lambda x: x > 100,  # 月消费金额超过100元
                'recommendations': [
                    {
                        'id': 7,
                        'action': 'Offer personalized promotion',
                        'description': '推送个性化专属优惠活动',
                        'cost': 60,
                        'expected_impact': -0.20,
                        'priority': 'medium'
                    },
                    {
                        'id': 8,
                        'action': 'Upgrade service package',
                        'description': '免费升级至更高档次套餐',
                        'cost': 70,
                        'expected_impact': -0.25,
                        'priority': 'high'
                    }
                ]
            },
            'internet_service': {
                'condition': lambda x: x == 'Fiber optic',  # 使用光纤网络服务
                'recommendations': [
                    {
                        'id': 9,
                        'action': 'Upgrade internet speed',
                        'description': '免费升级网速至100Mbps',
                        'cost': 40,
                        'expected_impact': -0.15,
                        'priority': 'medium'
                    }
                ]
            },
            'tech_support': {
                'condition': lambda x: x == 'No',  # 未使用技术支持服务
                'recommendations': [
                    {
                        'id': 10,
                        'action': 'Provide free tech support',
                        'description': '免费提供3个月技术支持',
                        'cost': 30,
                        'expected_impact': -0.10,
                        'priority': 'low'
                    }
                ]
            }
        }
    
    def generate_recommendations(self, customer_data: Dict[str, Any], top_factors: pd.DataFrame = None) -> List[Dict[str, Any]]:
        """
        生成个性化的客户挽留策略
        
        Args:
            customer_data: 客户数据字典
            top_factors: 影响流失的Top因素DataFrame
            
        Returns:
            推荐的干预措施列表
        """
        recommendations = []
        
        # 基于业务规则生成建议
        for feature, rule in self.rules.items():
            if feature in customer_data:
                value = customer_data[feature]
                if rule['condition'](value):
                    recommendations.extend(rule['recommendations'])
        
        # 如果提供了Top因素，根据因素调整建议优先级
        if top_factors is not None:
            # 提取Top因素的特征名称
            top_feature_names = top_factors['feature'].tolist()
            
            # 调整建议优先级
            for rec in recommendations:
                # 检查建议是否与Top因素相关
                for feature in top_feature_names:
                    if feature in rec['action'] or feature in rec['description']:
                        # 提高与Top因素相关的建议优先级
                        if rec['priority'] == 'medium':
                            rec['priority'] = 'high'
                        elif rec['priority'] == 'low':
                            rec['priority'] = 'medium'
                        break
        
        # 去重并按优先级排序
        unique_recommendations = []
        seen_actions = set()
        
        for rec in recommendations:
            if rec['action'] not in seen_actions:
                seen_actions.add(rec['action'])
                unique_recommendations.append(rec)
        
        # 按优先级排序
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        unique_recommendations.sort(key=lambda x: priority_order[x['priority']])
        
        return unique_recommendations
    
    def get_recommendation_by_id(self, recommendation_id: int) -> Dict[str, Any]:
        """
        根据ID获取推荐措施
        
        Args:
            recommendation_id: 推荐措施ID
            
        Returns:
            推荐措施字典
        """
        for rule in self.rules.values():
            for rec in rule['recommendations']:
                if rec['id'] == recommendation_id:
                    return rec
        return None
    
    def evaluate_recommendation(self, recommendation: Dict[str, Any], customer_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        评估推荐措施的效果
        
        Args:
            recommendation: 推荐措施
            customer_data: 客户数据
            
        Returns:
            评估结果
        """
        # 基于推荐措施的预期影响和成本计算ROI
        expected_impact = recommendation['expected_impact']
        cost = recommendation['cost']
        
        # 假设客户终身价值为2000元
        customer_lifetime_value = 2000
        
        # 计算风险降低
        risk_reduction = abs(expected_impact)
        
        # 计算预期收益
        expected_benefit = risk_reduction * customer_lifetime_value
        
        # 计算ROI
        roi = (expected_benefit - cost) / cost
        
        return {
            'recommendation': recommendation,
            'expected_impact': expected_impact,
            'cost': cost,
            'expected_benefit': expected_benefit,
            'roi': roi,
            'customer_lifetime_value': customer_lifetime_value
        }
