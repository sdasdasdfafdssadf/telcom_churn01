from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import os
import tempfile
from datetime import datetime
from spark_processing.data_processor import DataProcessor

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
            processor = DataProcessor(local_mode=True)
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
                            processor = DataProcessor(local_mode=True)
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
            processor = DataProcessor(local_mode=True)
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
            processor = DataProcessor(local_mode=True)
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
