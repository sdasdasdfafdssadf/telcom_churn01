import shap
import numpy as np
import pandas as pd
from pyspark.sql import DataFrame
from pyspark.ml import PipelineModel
from typing import List, Dict, Any

class ExplainabilityAnalyzer:
    def __init__(self):
        pass
    
    def explain_global(self, model, df: DataFrame, feature_names: List[str]):
        """全局特征重要性分析"""
        # 提取特征重要性
        if hasattr(model, 'stages'):
            # 对于PipelineModel，找到最后一个模型阶段
            for stage in reversed(model.stages):
                if hasattr(stage, 'featureImportances'):
                    feature_importances = stage.featureImportances.toArray()
                    break
        else:
            feature_importances = model.featureImportances.toArray()
        
        # 创建特征重要性DataFrame
        importance_df = pd.DataFrame({
            'feature': feature_names,
            'importance': feature_importances
        }).sort_values('importance', ascending=False)
        
        return importance_df
    
    def explain_local(self, model, df: DataFrame, feature_names: List[str], sample_index: int = 0):
        """个体客户特征贡献度分析"""
        # 对于Spark模型，我们使用SHAP的KernelExplainer
        # 首先，我们需要创建一个预测函数
        def predict_fn(X):
            # 将numpy数组转换为Spark DataFrame
            import pandas as pd
            from pyspark.sql import SparkSession
            spark = SparkSession.builder.getOrCreate()
            
            # 创建DataFrame
            df = spark.createDataFrame(pd.DataFrame(X, columns=feature_names))
            
            # 预测
            predictions = model.transform(df)
            
            # 提取预测概率
            probabilities = [row.probability[1] for row in predictions.collect()]
            return np.array(probabilities)
        
        # 准备背景数据
        background_data = df.select(feature_names).toPandas().values
        
        # 创建SHAP解释器
        explainer = shap.KernelExplainer(predict_fn, background_data)
        
        # 选择样本进行解释
        sample_data = df.select(feature_names).toPandas().iloc[sample_index].values.reshape(1, -1)
        
        # 计算SHAP值
        shap_values = explainer.shap_values(sample_data)
        
        # 创建解释DataFrame
        explanation = pd.DataFrame({
            'feature': feature_names,
            'shap_value': shap_values[0]
        }).sort_values('shap_value', ascending=False)
        
        return explanation
    
    def get_top_factors(self, explanation: pd.DataFrame, top_n: int = 3):
        """获取影响流失的Top因素"""
        # 按SHAP值绝对值排序，取绝对值最大的前N个
        explanation['abs_shap_value'] = explanation['shap_value'].abs()
        top_factors = explanation.sort_values('abs_shap_value', ascending=False).head(top_n)
        return top_factors
    
    def get_feature_names_from_model(self, model) -> List[str]:
        """从模型中提取特征名称"""
        # 这里需要根据实际的特征工程Pipeline来获取特征名称
        # 假设我们使用的是FeatureEngineeringPipeline
        return ['tenure', 'MonthlyCharges', 'TotalCharges', 'Contract', 'PaymentMethod',
                'InternetService', 'TechSupport', 'OnlineSecurity', 'DeviceProtection',
                'StreamingTV', 'StreamingMovies', 'MultipleLines', 'PhoneService',
                'PaperlessBilling', 'Dependents', 'Partner', 'gender']


class ModelExplainer:
    pass