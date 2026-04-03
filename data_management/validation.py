from pyspark.sql import DataFrame
from pyspark.sql.functions import col, count, isnan, when
import json
from datetime import datetime

class DataValidator:
    """数据验证器"""
    
    def __init__(self, df):
        self.df = df
        self.columns = df.columns
        self.total_records = df.count()
    
    def validate_completeness(self):
        """验证数据完整性"""
        completeness_report = {}
        
        for col_name in self.columns:
            # 计算非空值数量
            non_null_count = self.df.filter(col(col_name).isNotNull()).count()
            # 计算空值数量
            null_count = self.total_records - non_null_count
            # 计算完整性百分比
            completeness = (non_null_count / self.total_records * 100) if self.total_records > 0 else 0
            
            completeness_report[col_name] = {
                'non_null_count': non_null_count,
                'null_count': null_count,
                'completeness': round(completeness, 2)
            }
        
        return completeness_report
    
    def validate_uniqueness(self):
        """验证数据唯一性"""
        uniqueness_report = {}
        
        # 检查每列的唯一值数量
        for col_name in self.columns:
            unique_count = self.df.select(col_name).distinct().count()
            uniqueness = (unique_count / self.total_records * 100) if self.total_records > 0 else 0
            
            uniqueness_report[col_name] = {
                'unique_count': unique_count,
                'uniqueness': round(uniqueness, 2)
            }
        
        return uniqueness_report
    
    def validate_format(self):
        """验证数据格式"""
        format_report = {}
        
        # 检查常见字段的格式
        for col_name in self.columns:
            col_type = str(self.df.schema[col_name].dataType)
            format_report[col_name] = {
                'type': col_type,
                'valid': True,  # 默认假设有效
                'issues': []
            }
        
        return format_report
    
    def validate_range(self):
        """验证数据范围"""
        range_report = {}
        
        # 检查数值类型字段的范围
        for col_name in self.columns:
            col_type = str(self.df.schema[col_name].dataType)
            if 'int' in col_type.lower() or 'double' in col_type.lower() or 'float' in col_type.lower():
                try:
                    min_val = self.df.select(col(col_name)).filter(col(col_name).isNotNull()).agg({col_name: 'min'}).collect()[0][0]
                    max_val = self.df.select(col(col_name)).filter(col(col_name).isNotNull()).agg({col_name: 'max'}).collect()[0][0]
                    mean_val = self.df.select(col(col_name)).filter(col(col_name).isNotNull()).agg({col_name: 'avg'}).collect()[0][0]
                    
                    range_report[col_name] = {
                        'min': float(min_val) if min_val is not None else None,
                        'max': float(max_val) if max_val is not None else None,
                        'mean': float(mean_val) if mean_val is not None else None
                    }
                except:
                    range_report[col_name] = {
                        'min': None,
                        'max': None,
                        'mean': None
                    }
        
        return range_report
    
    def generate_validation_report(self):
        """生成完整的验证报告"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'total_records': self.total_records,
            'total_columns': len(self.columns),
            'completeness': self.validate_completeness(),
            'uniqueness': self.validate_uniqueness(),
            'format': self.validate_format(),
            'range': self.validate_range()
        }
        return report

class DataQualityMonitor:
    """数据质量监控器"""
    
    def __init__(self, df):
        self.df = df
        self.validator = DataValidator(df)
    
    def calculate_quality_score(self):
        """计算数据质量分数"""
        report = self.validator.generate_validation_report()
        
        # 计算完整性分数（占60%）
        completeness_scores = [v['completeness'] for v in report['completeness'].values()]
        avg_completeness = sum(completeness_scores) / len(completeness_scores) if completeness_scores else 0
        
        # 计算唯一性分数（占20%）
        uniqueness_scores = [v['uniqueness'] for v in report['uniqueness'].values()]
        avg_uniqueness = sum(uniqueness_scores) / len(uniqueness_scores) if uniqueness_scores else 0
        
        # 计算格式分数（占20%）
        format_valid_count = sum(1 for v in report['format'].values() if v['valid'])
        format_score = (format_valid_count / len(report['format'])) * 100 if report['format'] else 0
        
        # 综合分数
        quality_score = (avg_completeness * 0.6) + (avg_uniqueness * 0.2) + (format_score * 0.2)
        
        return round(quality_score, 2)
    
    def identify_issues(self):
        """识别数据质量问题"""
        report = self.validator.generate_validation_report()
        issues = []
        
        # 检查完整性问题
        for col_name, data in report['completeness'].items():
            if data['completeness'] < 90:
                issues.append({
                    'type': 'completeness',
                    'column': col_name,
                    'severity': 'high' if data['completeness'] < 50 else 'medium',
                    'message': f'列 {col_name} 的完整性仅为 {data["completeness"]}%'
                })
        
        # 检查唯一性问题
        for col_name, data in report['uniqueness'].items():
            if data['uniqueness'] < 10 and col_name not in ['gender', 'SeniorCitizen', 'Partner', 'Dependents', 'PhoneService']:
                issues.append({
                    'type': 'uniqueness',
                    'column': col_name,
                    'severity': 'medium',
                    'message': f'列 {col_name} 的唯一性较低，仅为 {data["uniqueness"]}%'
                })
        
        return issues
    
    def generate_quality_report(self):
        """生成质量监控报告"""
        validation_report = self.validator.generate_validation_report()
        quality_score = self.calculate_quality_score()
        issues = self.identify_issues()
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'quality_score': quality_score,
            'validation_report': validation_report,
            'issues': issues,
            'recommendations': self.generate_recommendations(issues)
        }
        return report
    
    def generate_recommendations(self, issues):
        """生成改进建议"""
        recommendations = []
        
        if not issues:
            recommendations.append('数据质量良好，无需特殊处理')
            return recommendations
        
        # 针对完整性问题的建议
        completeness_issues = [issue for issue in issues if issue['type'] == 'completeness']
        if completeness_issues:
            recommendations.append('对于完整性问题，建议：1. 填充缺失值 2. 检查数据收集过程 3. 考虑删除缺失严重的列')
        
        # 针对唯一性问题的建议
        uniqueness_issues = [issue for issue in issues if issue['type'] == 'uniqueness']
        if uniqueness_issues:
            recommendations.append('对于唯一性问题，建议：1. 检查是否存在重复记录 2. 确认字段是否应该具有唯一性')
        
        return recommendations
