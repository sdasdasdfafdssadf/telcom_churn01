from pyspark.ml import Pipeline
from pyspark.ml.classification import RandomForestClassifier, LogisticRegression, LinearSVC
from pyspark.ml.evaluation import BinaryClassificationEvaluator
from pyspark.ml.tuning import CrossValidator, ParamGridBuilder
import logging
import os
import pickle

from ..spark_core.spark_manager import get_spark_session
from ..spark_config.spark_config import get_spark_config
from ..feature_engineering.feature_pipeline import FeatureEngineeringPipeline
from ..shared_utils import clean_data, get_model_config, ensure_directory, save_model, load_model

logger = logging.getLogger(__name__)

class ModelTrainer:
    def __init__(self, spark=None):
        self.config = get_spark_config()
        # 检查HDFS是否可用
        self.hdfs_available = self._check_hdfs_availability()
        
        # 必须使用集群模式，无论HDFS是否可用
        logger.info("使用Spark集群模式")
        self.spark = spark or get_spark_session(app_name="TelcoChurnModelTrainer")
        
        self.model_config = self.config.get_model_config()
        self.hdfs_config = self.config.get_hdfs_config()
        logger.info(f"ModelTrainer初始化完成，HDFS可用: {self.hdfs_available}")
        logger.info(f"Spark Master: {self.spark.sparkContext.master}")
        logger.info(f"Spark UI: {self.spark.sparkContext.uiWebUrl}")
        logger.info(f"Spark 应用ID: {self.spark.sparkContext.applicationId}")
    
    def _check_hdfs_availability(self) -> bool:
        """
        检查HDFS是否可用
        
        Returns:
            bool: HDFS是否可用
        """
        temp_spark = None
        try:
            # 尝试访问HDFS文件系统
            from spark_processing.spark_manager import get_spark_session
            temp_spark = get_spark_session(app_name="HDFSCheck")
            namenode = self.config.get_hdfs_config()['namenode']
            logger.info(f"检查HDFS可用性: {namenode}")
            
            # 尝试创建一个简单的路径来测试连接
            from py4j.java_gateway import java_import
            jvm = temp_spark._jvm
            java_import(jvm, "org.apache.hadoop.fs.FileSystem")
            java_import(jvm, "org.apache.hadoop.conf.Configuration")
            
            conf = jvm.Configuration()
            fs = jvm.FileSystem.get(jvm.java.net.URI(namenode), conf)
            
            # 尝试列出根目录
            root_path = jvm.org.apache.hadoop.fs.Path("/")
            files = fs.listStatus(root_path)
            logger.info(f"HDFS可用，根目录文件数: {len(files)}")
            return True
        except Exception as e:
            logger.error(f"HDFS不可用: {str(e)}")
            return False
        finally:
            # 确保停止临时Spark会话
            if temp_spark:
                try:
                    temp_spark.stop()
                    logger.info("临时Spark会话已停止")
                except Exception as e:
                    logger.warning(f"停止临时Spark会话失败: {str(e)}")

    def load_data_from_hdfs(self, hdfs_path=None):
        # 必须使用HDFS加载数据，不允许切换到本地模式
        hdfs_path = hdfs_path or f"{self.hdfs_config['namenode']}{self.hdfs_config['data_path']}/Telco-Customer-Churn.csv"
        logger.info(f"从HDFS加载数据: {hdfs_path}")
        try:
            df = self.spark.read.csv(hdfs_path, header=True, inferSchema=True)
            logger.info("数据加载成功")
            return df
        except Exception as e:
            logger.error(f"HDFS加载失败: {str(e)}")
            raise Exception(f"HDFS加载失败: {str(e)}")

    def prepare_features(self, df):
        logger.info("开始特征准备")
        feature_pipeline = FeatureEngineeringPipeline(self.spark)
        feature_pipeline.fit(df)
        logger.info("特征准备完成")
        return feature_pipeline

    def clean_data(self, df):
        return clean_data(df)

    def _train_model(self, df, model, param_grid):
        df = self.clean_data(df)
        feature_pipeline = self.prepare_features(df)
        df_transformed = feature_pipeline.transform(df)
        evaluator = BinaryClassificationEvaluator()
        # 减少交叉验证折数，从5折减少到3折，加快训练速度
        cv = CrossValidator(estimator=model, estimatorParamMaps=param_grid, evaluator=evaluator, numFolds=3)
        model = cv.fit(df_transformed)
        return model, feature_pipeline

    def train_random_forest(self, df):
        logger.info("开始训练随机森林模型")
        rf = RandomForestClassifier(labelCol='label', featuresCol='features')
        # 简化参数网格，减少计算量
        param_grid = ParamGridBuilder()
        param_grid = param_grid.addGrid(rf.numTrees, [10])  # 只使用10棵树
        param_grid = param_grid.addGrid(rf.maxDepth, [5])   # 只使用深度5
        param_grid = param_grid.build()
        model, feature_pipeline = self._train_model(df, rf, param_grid)
        logger.info("随机森林模型训练完成")
        return model, feature_pipeline

    def train_logistic_regression(self, df):
        logger.info("开始训练逻辑回归模型")
        lr = LogisticRegression(labelCol='label', featuresCol='features')
        param_grid = ParamGridBuilder()
        param_grid = param_grid.addGrid(lr.regParam, [0.01, 0.1, 1.0])
        param_grid = param_grid.addGrid(lr.elasticNetParam, [0.0, 0.5, 1.0])
        param_grid = param_grid.build()
        model, feature_pipeline = self._train_model(df, lr, param_grid)
        logger.info("逻辑回归模型训练完成")
        return model, feature_pipeline

    def train_svm(self, df):
        logger.info("开始训练支持向量机模型")
        svm = LinearSVC(labelCol='label', featuresCol='features')
        param_grid = ParamGridBuilder()
        param_grid = param_grid.addGrid(svm.regParam, [0.01, 0.1, 1.0])
        param_grid = param_grid.addGrid(svm.maxIter, [100, 200, 300])
        param_grid = param_grid.build()
        model, feature_pipeline = self._train_model(df, svm, param_grid)
        logger.info("支持向量机模型训练完成")
        return model, feature_pipeline

    def train_xgboost(self, df):
        logger.info("开始训练XGBoost模型")
        try:
            from pyspark.ml.classification import XGBoostClassifier
            xgb = XGBoostClassifier(labelCol='label', featuresCol='features')
            param_grid = ParamGridBuilder()
            param_grid = param_grid.addGrid(xgb.maxDepth, [3, 5, 7])
            param_grid = param_grid.addGrid(xgb.n_estimators, [50, 100, 150])
            param_grid = param_grid.addGrid(xgb.learningRate, [0.01, 0.1, 0.3])
            param_grid = param_grid.build()
            model, feature_pipeline = self._train_model(df, xgb, param_grid)
            logger.info("XGBoost模型训练完成")
            return model, feature_pipeline
        except ImportError:
            logger.warning("XGBoost不可用，使用随机森林作为备选")
            return self.train_random_forest(df)

    def train_lightgbm(self, df):
        logger.info("开始训练LightGBM模型")
        try:
            from pyspark.ml.classification import LightGBMClassifier
            lgb = LightGBMClassifier(labelCol='label', featuresCol='features')
            # 简化参数组合，减少计算量
            param_grid = ParamGridBuilder()
            param_grid = param_grid.addGrid(lgb.maxDepth, [3, 5])  # 减少到2个值
            param_grid = param_grid.addGrid(lgb.numIterations, [50, 100])  # 减少到2个值
            param_grid = param_grid.addGrid(lgb.learningRate, [0.1])  # 只使用1个值
            param_grid = param_grid.build()
            model, feature_pipeline = self._train_model(df, lgb, param_grid)
            logger.info("LightGBM模型训练完成")
            return model, feature_pipeline
        except ImportError:
            logger.warning("LightGBM不可用，使用随机森林作为备选")
            return self.train_random_forest(df)

    def evaluate_model(self, model, test_df, feature_pipeline):
        logger.info("开始模型评估")
        test_df_transformed = feature_pipeline.transform(test_df)
        predictions = model.transform(test_df_transformed)
        evaluator = BinaryClassificationEvaluator()
        auc = evaluator.evaluate(predictions)
        logger.info(f"模型评估完成，AUC: {auc:.4f}")
        return auc

    def save_model(self, model, feature_pipeline, model_path=None, hdfs_path=None):
        # 必须保存到HDFS，不允许切换到本地模式
        hdfs_save_path = hdfs_path or f"{self.hdfs_config['namenode']}{self.hdfs_config['model_path']}/model"
        logger.info(f"开始保存模型到HDFS: {hdfs_save_path}")
        try:
            model.write().overwrite().save(hdfs_save_path)
            hdfs_pipeline_path = hdfs_save_path + "_pipeline"
            feature_pipeline.save(hdfs_pipeline_path)
            logger.info(f"模型和特征工程Pipeline已成功保存到HDFS")
        except Exception as e:
            logger.error(f"HDFS保存失败: {str(e)}")
            raise Exception(f"HDFS保存失败: {str(e)}")

    def load_model(self, model_path=None, hdfs_path=None):
        from ..feature_engineering.feature_pipeline import FeatureEngineeringPipeline
        from ..cache_manager import get_cache_manager
        
        # 必须从HDFS加载模型，不允许切换到本地模式
        hdfs_load_path = hdfs_path or f"{self.hdfs_config['namenode']}{self.hdfs_config['model_path']}/model"
        logger.info(f"从HDFS加载模型: {hdfs_load_path}")
        
        try:
            from pyspark.ml.pipeline import PipelineModel
            model = PipelineModel.load(hdfs_load_path)
            hdfs_pipeline_path = hdfs_load_path + "_pipeline"
            feature_pipeline = FeatureEngineeringPipeline(self.spark)
            feature_pipeline.load(hdfs_pipeline_path)
            logger.info(f"成功从HDFS加载模型和特征工程Pipeline")
            return model, feature_pipeline
        except Exception as e:
            logger.error(f"HDFS加载失败: {str(e)}")
            raise Exception(f"HDFS加载失败: {str(e)}")

    def train_and_save_model(self, df, model_type='random_forest', model_path=None, hdfs_path=None):
        logger.info(f"开始训练并保存{model_type}模型")
        if model_type == 'random_forest':
            model, feature_pipeline = self.train_random_forest(df)
        elif model_type == 'logistic_regression':
            model, feature_pipeline = self.train_logistic_regression(df)
        elif model_type == 'svm':
            model, feature_pipeline = self.train_svm(df)
        elif model_type == 'xgboost':
            model, feature_pipeline = self.train_xgboost(df)
        elif model_type == 'lightgbm':
            model, feature_pipeline = self.train_lightgbm(df)
        else:
            raise ValueError(f"不支持的模型类型: {model_type}")
        
        # 尝试保存模型，但不阻塞训练过程
        try:
            self.save_model(model, feature_pipeline, model_path, hdfs_path)
            logger.info(f"{model_type}模型训练和保存完成")
        except Exception as e:
            logger.error(f"模型保存失败: {str(e)}")
            logger.warning("模型保存失败，但训练已完成。预测功能将使用内存中的模型。")
        
        return model, feature_pipeline