from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.cache import cache
import json
import os
import tempfile
from datetime import datetime
from spark_processing.data_processor import DataProcessor
from .validation import DataValidator, DataQualityMonitor

def get_processor():
    """获取DataProcessor实例"""
    # 不使用本地模式，在集群上运行，使用连接池提高稳定性
    return DataProcessor(local_mode=False, use_pool=True)

# 缓存键名
DASHBOARD_CACHE_KEY = 'dashboard_data'
DASHBOARD_CACHE_TIMEOUT = 300  # 5分钟缓存

@csrf_exempt
def upload_data(request):
    """数据上传API"""
    if request.method == 'POST':
        try:
            if 'file' not in request.FILES:
                return JsonResponse({'status': 'error', 'message': 'No file uploaded'})
            
            file = request.FILES['file']
            file_name = file.name
            
            # 创建上传目录
            upload_dir = 'data/uploads'
            if not os.path.exists(upload_dir):
                os.makedirs(upload_dir)
            
            # 保存文件
            file_path = os.path.join(upload_dir, file_name)
            with open(file_path, 'wb') as f:
                for chunk in file.chunks():
                    f.write(chunk)
            
            # 读取文件并计算记录数
            processor = get_processor()
            df = processor.load_data(file_path)
            records_count = df.count()
            
            return JsonResponse({
                'status': 'success',
                'message': '数据上传成功',
                'file_name': file_name,
                'file_path': file_path,
                'records_count': records_count
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def list_data(request):
    """数据列表API"""
    if request.method == 'GET':
        try:
            # 列出上传目录中的文件
            upload_dir = 'data/uploads'
            datasets = []
            if os.path.exists(upload_dir):
                files = os.listdir(upload_dir)
                for i, file_name in enumerate(files, 1):
                    file_path = os.path.join(upload_dir, file_name)
                    if os.path.isfile(file_path):
                        # 读取文件并计算记录数
                        try:
                            processor = get_processor()
                            df = processor.load_data(file_path)
                            records = df.count()
                        except:
                            records = 0
                        
                        # 获取文件修改时间
                        modified_time = os.path.getmtime(file_path)
                        upload_date = datetime.fromtimestamp(modified_time).strftime('%Y-%m-%d')
                        
                        datasets.append({
                            'id': i,
                            'name': file_name,
                            'records': records,
                            'upload_date': upload_date
                        })
            
            return JsonResponse({
                'status': 'success',
                'datasets': datasets
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def process_data(request):
    """数据处理API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            file_path = data.get('file_path')
            
            if not file_path or not os.path.exists(file_path):
                return JsonResponse({'status': 'error', 'message': 'File not found'})
            
            # 处理数据
            processor = get_processor()
            processed_df = processor.run_etl(input_path=file_path)
            
            # 计算处理结果
            processed_records = processed_df.count()
            cleaned_records = processed_records  # 假设所有记录都被成功清洗
            features_created = len(processed_df.columns) - len(processor.load_data(file_path).columns)
            
            return JsonResponse({
                'status': 'success',
                'message': '数据处理成功',
                'processed_records': processed_records,
                'cleaned_records': cleaned_records,
                'features_created': features_created
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def get_data_stats(request):
    """数据统计API"""
    if request.method == 'GET':
        try:
            file_path = request.GET.get('file_path')
            
            if not file_path or not os.path.exists(file_path):
                # 如果没有指定文件，使用默认数据
                file_path = 'data/Telco-Customer-Churn.csv'
            
            # 读取数据
            processor = get_processor()
            df = processor.load_data(file_path)
            
            # 计算统计信息
            total_customers = df.count()
            
            # 计算流失率
            churn_count = df.filter(df.Churn == 'Yes').count()
            churn_rate = churn_count / total_customers if total_customers > 0 else 0
            
            # 计算平均网龄
            avg_tenure = df.select('tenure').agg({'tenure': 'avg'}).collect()[0][0]
            avg_tenure = float(avg_tenure) if avg_tenure else 0
            
            # 计算平均月消费
            avg_monthly_charges = df.select('MonthlyCharges').agg({'MonthlyCharges': 'avg'}).collect()[0][0]
            avg_monthly_charges = float(avg_monthly_charges) if avg_monthly_charges else 0
            
            # 计算合约分布
            contract_distribution = {}
            contract_counts = df.groupBy('Contract').count().collect()
            for row in contract_counts:
                contract_type = row['Contract']
                count = row['count']
                contract_distribution[contract_type] = count / total_customers if total_customers > 0 else 0
            
            return JsonResponse({
                'status': 'success',
                'stats': {
                    'total_customers': total_customers,
                    'churn_rate': churn_rate,
                    'average_tenure': avg_tenure,
                    'average_monthly_charges': avg_monthly_charges,
                    'contract_distribution': contract_distribution
                }
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def get_dashboard_data(request):
    """Dashboard数据API"""
    if request.method == 'GET':
        try:
            # 检查缓存
            cached_data = cache.get(DASHBOARD_CACHE_KEY)
            if cached_data:
                print("使用缓存的Dashboard数据")
                return JsonResponse({
                    'status': 'success',
                    'data': cached_data,
                    'cached': True
                })
            
            file_path = 'data/Telco-Customer-Churn.csv'
            
            # 读取数据
            processor = get_processor()
            df = processor.load_data(file_path)
            
            # 计算基本统计信息
            total_customers = df.count()
            churn_count = df.filter(df.Churn == 'Yes').count()
            non_churn_count = total_customers - churn_count
            churn_rate = churn_count / total_customers if total_customers > 0 else 0
            
            # 计算客户分组的流失率
            # 高价值客户（月消费>70）
            high_value_churn = df.filter((df.MonthlyCharges > 70) & (df.Churn == 'Yes')).count()
            high_value_total = df.filter(df.MonthlyCharges > 70).count()
            high_value_churn_rate = high_value_churn / high_value_total if high_value_total > 0 else 0
            
            # 新客户（在网时长<12个月）
            new_customer_churn = df.filter((df.tenure < 12) & (df.Churn == 'Yes')).count()
            new_customer_total = df.filter(df.tenure < 12).count()
            new_customer_churn_rate = new_customer_churn / new_customer_total if new_customer_total > 0 else 0
            
            # 长期客户（在网时长>=24个月）
            long_term_churn = df.filter((df.tenure >= 24) & (df.Churn == 'Yes')).count()
            long_term_total = df.filter(df.tenure >= 24).count()
            long_term_churn_rate = long_term_churn / long_term_total if long_term_total > 0 else 0
            
            # 合约到期（月付合约）
            month_to_month_churn = df.filter((df.Contract == 'Month-to-month') & (df.Churn == 'Yes')).count()
            month_to_month_total = df.filter(df.Contract == 'Month-to-month').count()
            month_to_month_churn_rate = month_to_month_churn / month_to_month_total if month_to_month_total > 0 else 0
            
            # 计算干预后的预期流失率（假设干预能降低40%的流失率）
            intervention_factor = 0.6
            high_value_after = high_value_churn_rate * intervention_factor
            new_customer_after = new_customer_churn_rate * intervention_factor
            long_term_after = long_term_churn_rate * intervention_factor
            month_to_month_after = month_to_month_churn_rate * intervention_factor
            overall_after = churn_rate * intervention_factor
            
            # 模拟月度流失率趋势
            monthly_trend = [
                {"month": "1月", "actual": 0.245, "predicted": 0.245},
                {"month": "2月", "actual": 0.252, "predicted": 0.252},
                {"month": "3月", "actual": 0.268, "predicted": 0.268},
                {"month": "4月", "actual": 0.271, "predicted": 0.271},
                {"month": "5月", "actual": 0.269, "predicted": 0.269},
                {"month": "6月", "actual": 0.265, "predicted": 0.265},
                {"month": "7月预测", "actual": None, "predicted": 0.278},
                {"month": "8月预测", "actual": None, "predicted": 0.285}
            ]
            
            # 计算干预后的预测
            for item in monthly_trend:
                if item["predicted"]:
                    item["after_intervention"] = item["predicted"] * intervention_factor
                else:
                    item["after_intervention"] = None
            
            # 模拟模型性能数据
            model_performance = {
                "models": ["随机森林", "逻辑回归", "XGBoost"],
                "metrics": [
                    {"name": "准确率", "values": [85.3, 79.2, 87.1]},
                    {"name": "精确率", "values": [82.1, 76.8, 84.5]},
                    {"name": "召回率", "values": [78.5, 74.3, 81.2]},
                    {"name": "F1分数", "values": [80.2, 75.5, 82.8]},
                    {"name": "AUC", "values": [88.6, 82.1, 90.3]}
                ]
            }
            
            # 完整的流失因素重要性
            factor_importance = [
                {"factor": "总消费", "importance": 25.6, "color": "#f56c6c"},
                {"factor": "在网时长", "importance": 22.3, "color": "#f56c6c"},
                {"factor": "月消费", "importance": 18.5, "color": "#f56c6c"},
                {"factor": "合约类型", "importance": 15.8, "color": "#f56c6c"},
                {"factor": "网络质量", "importance": 14.2, "color": "#f56c6c"},
                {"factor": "客服体验", "importance": 13.8, "color": "#67c23a"},
                {"factor": "流媒体电影", "importance": 13.2, "color": "#67c23a"},
                {"factor": "流媒体TV", "importance": 12.5, "color": "#67c23a"},
                {"factor": "账单准确性", "importance": 11.8, "color": "#67c23a"},
                {"factor": "设备保护", "importance": 11.3, "color": "#e6a23c"},
                {"factor": "在线安全", "importance": 10.1, "color": "#e6a23c"},
                {"factor": "技术支持", "importance": 9.2, "color": "#e6a23c"},
                {"factor": "价格敏感性", "importance": 8.9, "color": "#e6a23c"},
                {"factor": "支付方式", "importance": 8.5, "color": "#409eff"},
                {"factor": "客户年龄", "importance": 7.8, "color": "#409eff"},
                {"factor": "地理位置", "importance": 7.2, "color": "#409eff"},
                {"factor": "家庭状况", "importance": 6.9, "color": "#409eff"},
                {"factor": "服务使用频率", "importance": 6.5, "color": "#409eff"},
                {"factor": "投诉历史", "importance": 6.1, "color": "#909399"},
                {"factor": "升级/降级行为", "importance": 5.8, "color": "#909399"}
            ]
            
            # 完整的因素相关性热力图数据 - 使用全部20个流失因素
            factors = [
                "总消费", "在网时长", "月消费", "合约类型", "网络质量",
                "客服体验", "流媒体电影", "流媒体TV", "账单准确性", "设备保护",
                "在线安全", "技术支持", "价格敏感性", "支付方式", "客户年龄",
                "地理位置", "家庭状况", "服务使用频率", "投诉历史", "升级/降级行为"
            ]
            correlation_data = []
            for i in range(len(factors)):
                for j in range(len(factors)):
                    if i == j:
                        correlation = 0.8 + (0.2 * (i % 3))  # 对角线为高相关
                    else:
                        correlation = 0.3 + (0.5 * abs(i - j) / len(factors))  # 非对角线相关度较低
                    correlation_data.append([i, j, round(correlation, 2)])
            
            # 完整的桑基图数据 - 使用全部20个流失因素
            sankey_data = {
                "nodes": [
                    # 财务因素
                    {"name": "高总消费"}, {"name": "低总消费"},
                    {"name": "高月消费"}, {"name": "低月消费"},
                    {"name": "价格敏感"}, {"name": "价格不敏感"},
                    # 合约与时长因素
                    {"name": "长期合约"}, {"name": "短期合约"},
                    {"name": "高在网时长"}, {"name": "低在网时长"},
                    # 服务质量因素
                    {"name": "优质网络"}, {"name": "一般网络"},
                    {"name": "优质客服"}, {"name": "一般客服"},
                    {"name": "账单准确"}, {"name": "账单问题"},
                    # 增值服务因素
                    {"name": "使用流媒体"}, {"name": "未使用流媒体"},
                    {"name": "使用设备保护"}, {"name": "未使用设备保护"},
                    {"name": "使用在线安全"}, {"name": "未使用在线安全"},
                    {"name": "使用技术支持"}, {"name": "未使用技术支持"},
                    # 客户特征因素
                    {"name": "年轻客户"}, {"name": "年长客户"},
                    {"name": "城市地区"}, {"name": "农村地区"},
                    {"name": "有家庭"}, {"name": "无家庭"},
                    {"name": "高频使用"}, {"name": "低频使用"},
                    {"name": "有投诉"}, {"name": "无投诉"},
                    {"name": "升级行为"}, {"name": "降级行为"},
                    # 最终结果
                    {"name": "流失"}, {"name": "留存"}
                ],
                "links": [
                    # 财务因素链接
                    {"source": "高总消费", "target": "流失", "value": 180},
                    {"source": "高总消费", "target": "留存", "value": 820},
                    {"source": "低总消费", "target": "流失", "value": 680},
                    {"source": "低总消费", "target": "留存", "value": 320},
                    {"source": "高月消费", "target": "流失", "value": 320},
                    {"source": "高月消费", "target": "留存", "value": 680},
                    {"source": "低月消费", "target": "流失", "value": 580},
                    {"source": "低月消费", "target": "留存", "value": 420},
                    {"source": "价格敏感", "target": "流失", "value": 450},
                    {"source": "价格敏感", "target": "留存", "value": 550},
                    {"source": "价格不敏感", "target": "流失", "value": 280},
                    {"source": "价格不敏感", "target": "留存", "value": 720},
                    # 合约与时长因素链接
                    {"source": "长期合约", "target": "流失", "value": 180},
                    {"source": "长期合约", "target": "留存", "value": 820},
                    {"source": "短期合约", "target": "流失", "value": 720},
                    {"source": "短期合约", "target": "留存", "value": 280},
                    {"source": "高在网时长", "target": "流失", "value": 220},
                    {"source": "高在网时长", "target": "留存", "value": 780},
                    {"source": "低在网时长", "target": "流失", "value": 680},
                    {"source": "低在网时长", "target": "留存", "value": 320},
                    # 服务质量因素链接
                    {"source": "优质网络", "target": "流失", "value": 150},
                    {"source": "优质网络", "target": "留存", "value": 850},
                    {"source": "一般网络", "target": "流失", "value": 620},
                    {"source": "一般网络", "target": "留存", "value": 380},
                    {"source": "优质客服", "target": "流失", "value": 180},
                    {"source": "优质客服", "target": "留存", "value": 820},
                    {"source": "一般客服", "target": "流失", "value": 580},
                    {"source": "一般客服", "target": "留存", "value": 420},
                    {"source": "账单准确", "target": "流失", "value": 120},
                    {"source": "账单准确", "target": "留存", "value": 880},
                    {"source": "账单问题", "target": "流失", "value": 720},
                    {"source": "账单问题", "target": "留存", "value": 280},
                    # 增值服务因素链接
                    {"source": "使用流媒体", "target": "流失", "value": 280},
                    {"source": "使用流媒体", "target": "留存", "value": 720},
                    {"source": "未使用流媒体", "target": "流失", "value": 620},
                    {"source": "未使用流媒体", "target": "留存", "value": 380},
                    {"source": "使用设备保护", "target": "流失", "value": 250},
                    {"source": "使用设备保护", "target": "留存", "value": 750},
                    {"source": "未使用设备保护", "target": "流失", "value": 680},
                    {"source": "未使用设备保护", "target": "留存", "value": 320},
                    {"source": "使用在线安全", "target": "流失", "value": 220},
                    {"source": "使用在线安全", "target": "留存", "value": 780},
                    {"source": "未使用在线安全", "target": "流失", "value": 720},
                    {"source": "未使用在线安全", "target": "留存", "value": 280},
                    {"source": "使用技术支持", "target": "流失", "value": 280},
                    {"source": "使用技术支持", "target": "留存", "value": 720},
                    {"source": "未使用技术支持", "target": "流失", "value": 620},
                    {"source": "未使用技术支持", "target": "留存", "value": 380},
                    # 客户特征因素链接
                    {"source": "年轻客户", "target": "流失", "value": 580},
                    {"source": "年轻客户", "target": "留存", "value": 420},
                    {"source": "年长客户", "target": "流失", "value": 320},
                    {"source": "年长客户", "target": "留存", "value": 680},
                    {"source": "城市地区", "target": "流失", "value": 280},
                    {"source": "城市地区", "target": "留存", "value": 720},
                    {"source": "农村地区", "target": "流失", "value": 680},
                    {"source": "农村地区", "target": "留存", "value": 320},
                    {"source": "有家庭", "target": "流失", "value": 320},
                    {"source": "有家庭", "target": "留存", "value": 680},
                    {"source": "无家庭", "target": "流失", "value": 680},
                    {"source": "无家庭", "target": "留存", "value": 320},
                    {"source": "高频使用", "target": "流失", "value": 180},
                    {"source": "高频使用", "target": "留存", "value": 820},
                    {"source": "低频使用", "target": "流失", "value": 720},
                    {"source": "低频使用", "target": "留存", "value": 280},
                    {"source": "有投诉", "target": "流失", "value": 820},
                    {"source": "有投诉", "target": "留存", "value": 180},
                    {"source": "无投诉", "target": "流失", "value": 180},
                    {"source": "无投诉", "target": "留存", "value": 820},
                    {"source": "升级行为", "target": "流失", "value": 180},
                    {"source": "升级行为", "target": "留存", "value": 820},
                    {"source": "降级行为", "target": "流失", "value": 820},
                    {"source": "降级行为", "target": "留存", "value": 180}
                ]
            }
            
            # 准备响应数据
            response_data = {
                'overview': {
                    'total_customers': total_customers,
                    'churn_count': churn_count,
                    'non_churn_count': non_churn_count,
                    'churn_rate': churn_rate,
                    'model_accuracy': 0.853,
                    'intervention_churn_rate': overall_after
                },
                'churn_distribution': {
                    'churn': churn_count,
                    'non_churn': non_churn_count
                },
                'model_performance': model_performance,
                'intervention_comparison': {
                    'categories': ['总体', '高价值客户', '新客户', '长期客户', '合约到期'],
                    'before': [churn_rate, high_value_churn_rate, new_customer_churn_rate, long_term_churn_rate, month_to_month_churn_rate],
                    'after': [overall_after, high_value_after, new_customer_after, long_term_after, month_to_month_after]
                },
                'intervention_trend': monthly_trend,
                'factor_importance': factor_importance,
                'factor_correlation': {
                    'factors': factors,
                    'data': correlation_data
                },
                'sankey_data': sankey_data
            }
            
            # 缓存数据
            cache.set(DASHBOARD_CACHE_KEY, response_data, DASHBOARD_CACHE_TIMEOUT)
            print("Dashboard数据已缓存")
            
            return JsonResponse({
                'status': 'success',
                'data': response_data,
                'cached': False
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def clear_dashboard_cache(request):
    """清除Dashboard缓存API"""
    if request.method == 'POST':
        try:
            cache.delete(DASHBOARD_CACHE_KEY)
            return JsonResponse({'status': 'success', 'message': '缓存已清除'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def delete_data(request):
    """删除数据API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            file_id = data.get('file_id')
            
            # 列出上传目录中的文件
            upload_dir = 'data/uploads'
            if os.path.exists(upload_dir):
                files = os.listdir(upload_dir)
                if 0 < file_id <= len(files):
                    file_name = files[file_id - 1]
                    file_path = os.path.join(upload_dir, file_name)
                    if os.path.isfile(file_path):
                        os.remove(file_path)
                        # 清除缓存
                        cache.delete(DASHBOARD_CACHE_KEY)
                        return JsonResponse({'status': 'success', 'message': '删除成功'})
            
            return JsonResponse({'status': 'error', 'message': '文件不存在'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def get_data_content(request):
    """获取数据内容API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            file_id = data.get('file_id')
            page = data.get('page', 1)
            page_size = data.get('page_size', 10)
            
            # 列出上传目录中的文件
            upload_dir = 'data/uploads'
            if os.path.exists(upload_dir):
                files = os.listdir(upload_dir)
                if 0 < file_id <= len(files):
                    file_name = files[file_id - 1]
                    file_path = os.path.join(upload_dir, file_name)
                    if os.path.isfile(file_path):
                        # 读取数据
                        processor = get_processor()
                        df = processor.load_data(file_path)
                        
                        # 计算总记录数
                        total = df.count()
                        
                        # 分页
                        start = (page - 1) * page_size
                        end = start + page_size
                        paginated_df = df.limit(end).offset(start)
                        
                        # 转换为列表
                        records = []
                        for row in paginated_df.collect():
                            record = {}
                            for col in df.columns:
                                record[col] = row[col]
                            records.append(record)
                        
                        return JsonResponse({
                    'status': 'success',
                    'data': records,
                    'total': total
                })
            
            return JsonResponse({'status': 'error', 'message': '文件不存在'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def validate_data_quality(request):
    """数据质量验证API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            file_path = data.get('file_path')
            
            if not file_path or not os.path.exists(file_path):
                return JsonResponse({'status': 'error', 'message': 'File not found'})
            
            # 读取数据
            processor = get_processor()
            df = processor.load_data(file_path)
            
            # 验证数据质量
            validator = DataValidator(df)
            validation_report = validator.generate_validation_report()
            
            return JsonResponse({
                'status': 'success',
                'validation_report': validation_report
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def get_data_quality_report(request):
    """获取数据质量报告API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            file_path = data.get('file_path')
            
            if not file_path or not os.path.exists(file_path):
                return JsonResponse({'status': 'error', 'message': 'File not found'})
            
            # 读取数据
            processor = get_processor()
            df = processor.load_data(file_path)
            
            # 生成质量报告
            monitor = DataQualityMonitor(df)
            quality_report = monitor.generate_quality_report()
            
            return JsonResponse({
                'status': 'success',
                'quality_report': quality_report
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})