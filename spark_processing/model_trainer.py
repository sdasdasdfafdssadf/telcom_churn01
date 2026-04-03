from pyspark.ml import Pipeline
from pyspark.ml.classification import RandomForestClassifier, LogisticRegression
from pyspark.ml.evaluation import BinaryClassificationEvaluator
from pyspark.ml.tuning import CrossValidator, ParamGridBuilder
import logging
import os
import pickle

from .spark_manager import get_spark_session
from .spark_config import get_spark_config
from .feature_pipeline import FeatureEngineeringPipeline
from .shared_utils import clean_data, get_model_config, ensure_directory, save_model, load_model

logger = logging.getLogger(__name__)

class ModelTrainer:
    def __init__(self, spark=None):
        self.spark = spark or get_spark_session(app_name="TelcoChurnModelTrainer", configs={"spark.master": "local[*]"})
        self.config = get_spark_config()
        self.model_config = self.config.get_model_config()
    
    def prepare_features(self, df):
        """准备特征向量"""
        logger.info("开始特征准备")
        
        # 使用统一的特征工程Pipeline
        feature_pipeline = FeatureEngineeringPipeline(self.spark)
        
        # 拟合Pipeline
        feature_pipeline.fit(df)
        
        logger.info("特征准备完成")
        return feature_pipeline
    
    def clean_data(self, df):
        """数据清洗"""
        return clean_data(df)
    
    def _train_model(self, df, model, param_grid):
        """通用模型训练方法"""
        # 数据清洗
        df = self.clean_data(df)
        
        # 获取特征工程Pipeline
        feature_pipeline = self.prepare_features(df)
        
        # 转换数据
        df_transformed = feature_pipeline.transform(df)
        
        # 交叉验证
        evaluator = BinaryClassificationEvaluator()
        cv = CrossValidator(estimator=model, estimatorParamMaps=param_grid, 
                          evaluator=evaluator, numFolds=5)
        
        model = cv.fit(df_transformed)
        return model, feature_pipeline
    
    def train_random_forest(self, df):
        """训练随机森林模型"""
        logger.info("开始训练随机森林模型")
        
        # 训练随机森林模型
        rf = RandomForestClassifier(labelCol='label', featuresCol='features')
        
        # 交叉验证参数
        param_grid = ParamGridBuilder()\
            .addGrid(rf.numTrees, [10, 20, 30])\
            .addGrid(rf.maxDepth, [5, 10, 15])\
            .build()
        
        model, feature_pipeline = self._train_model(df, rf, param_grid)
        logger.info("随机森林模型训练完成")
        return model, feature_pipeline
    
    def train_logistic_regression(self, df):
        """训练逻辑回归模型"""
        logger.info("开始训练逻辑回归模型")
        
        # 训练逻辑回归模型
        lr = LogisticRegression(labelCol='label', featuresCol='features')
        
        # 交叉验证参数
        param_grid = ParamGridBuilder()\
            .addGrid(lr.regParam, [0.01, 0.1, 1.0])\
            .addGrid(lr.elasticNetParam, [0.0, 0.5, 1.0])\
            .build()
        
        model, feature_pipeline = self._train_model(df, lr, param_grid)
        logger.info("逻辑回归模型训练完成")
        return model, feature_pipeline
    
    def evaluate_model(self, model, test_df, feature_pipeline):
        """评估模型性能"""
        logger.info("开始模型评估")
        
        # 转换数据
        test_df_transformed = feature_pipeline.transform(test_df)
        
        # 评估模型
        predictions = model.transform(test_df_transformed)
        evaluator = BinaryClassificationEvaluator()
        auc = evaluator.evaluate(predictions)
        logger.info(f"模型评估完成，AUC: {auc:.4f}")
        return auc
    
    def save_model(self, model, feature_pipeline, model_path=None):
        """保存模型和特征工程Pipeline"""
        model_path = model_path or self.model_config['local_save_path']
        logger.info(f"开始保存模型到: {model_path}")
        
        # 保存模型
        save_model(model, model_path)
        
        # 保存特征工程Pipeline
        feature_pipeline_path = model_path + "_pipeline"
        feature_pipeline.save(feature_pipeline_path)
        logger.info(f"特征工程Pipeline已保存到: {feature_pipeline_path}")
    
    def load_model(self, model_path=None):
        """加载模型和特征工程Pipeline"""
        from .feature_pipeline import FeatureEngineeringPipeline
        model_path = model_path or self.model_config['local_save_path']
        logger.info(f"开始加载模型从: {model_path}")
        
        # 加载模型
        model = load_model(model_path)
        
        # 加载特征工程Pipeline
        feature_pipeline_path = model_path + "_pipeline"
        feature_pipeline = FeatureEngineeringPipeline(self.spark)
        feature_pipeline.load(feature_pipeline_path)
        logger.info(f"特征工程Pipeline已加载从: {feature_pipeline_path}")
        
        return model, feature_pipeline
    
    def train_and_save_model(self, df, model_type='random_forest', model_path=None):
        """训练并保存模型"""
        logger.info(f"开始训练并保存{model_type}模型")
        
        # 训练模型
        if model_type == 'random_forest':
            model, feature_pipeline = self.train_random_forest(df)
        elif model_type == 'logistic_regression':
            model, feature_pipeline = self.train_logistic_regression(df)
        else:
            raise ValueError(f"不支持的模型类型: {model_type}")
        
        # 保存模型和特征工程Pipeline
        self.save_model(model, feature_pipeline, model_path)
        
        logger.info(f"{model_type}模型训练和保存完成")
        return model, feature_pipeline
