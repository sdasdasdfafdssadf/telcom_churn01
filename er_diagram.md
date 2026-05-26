# 电信客户流失预测系统 - ER图

## 数据库实体关系图

```mermaid
erDiagram
    USER["USER（用户表）"] {
        int id PK "主键"
        string username "用户名"
        string password "密码"
        string email "邮箱"
        string first_name "名"
        string last_name "姓"
        boolean is_staff "是否员工"
        boolean is_active "是否激活"
        boolean is_superuser "是否超级管理员"
        datetime date_joined "注册时间"
        datetime last_login "最后登录时间"
    }

    USER_PROFILE["USER_PROFILE（用户档案表）"] {
        int id PK "主键"
        int user_id FK "用户ID（唯一）"
        string role "角色（admin/user/analyst）"
        string department "部门"
        string phone "电话"
        datetime created_at "创建时间"
        datetime updated_at "更新时间"
    }

    MODEL_VERSION["MODEL_VERSION（模型版本表）"] {
        int id PK "主键"
        string name "模型名称"
        string version UK "版本号（唯一）"
        string model_type "模型类型"
        string status "状态"
        string model_path "模型文件路径"
        string pipeline_path "Pipeline路径"
        string local_cache_path "本地缓存路径"
        string hdfs_path "HDFS存储路径"
        string training_data_path "训练数据路径"
        datetime training_start_time "训练开始时间"
        datetime training_end_time "训练结束时间"
        float accuracy "准确率"
        float precision "精确率"
        float recall "召回率"
        float f1_score "F1分数"
        float auc "AUC值"
        json hyperparameters "超参数"
        json feature_columns "特征列"
        string target_column "目标列"
        text description "描述"
        json tags "标签"
        boolean is_default "是否默认模型"
        int created_by FK "创建者ID"
        int parent_version_id FK "父版本ID"
        datetime created_at "创建时间"
        datetime updated_at "更新时间"
    }

    MODEL_DEPLOYMENT["MODEL_DEPLOYMENT（模型部署表）"] {
        int id PK "主键"
        int model_version_id FK "模型版本ID"
        string deployment_name "部署名称"
        string endpoint "部署端点"
        string status "状态"
        string environment "环境"
        int replicas "副本数"
        json resources "资源配置"
        int deployed_by_id FK "部署者ID"
        datetime deployed_at "部署时间"
        datetime undeployed_at "卸载时间"
        text description "描述"
    }

    MODEL_PERFORMANCE["MODEL_PERFORMANCE（模型性能监控表）"] {
        int id PK "主键"
        int model_version_id FK "模型版本ID"
        datetime timestamp "时间戳"
        int request_count "请求数"
        int error_count "错误数"
        float avg_response_time "平均响应时间(ms)"
        float accuracy "准确率"
        float precision "精确率"
        float recall "召回率"
        float f1_score "F1分数"
        float auc "AUC值"
        float throughput "吞吐量(RPS)"
        float latency_p95 "P95延迟(ms)"
    }

    AUDIT_LOG["AUDIT_LOG（审计日志表）"] {
        int id PK "主键"
        int user_id FK "用户ID"
        string username "用户名"
        string action "操作类型"
        string target_type "对象类型"
        string target_id "对象ID"
        string target_name "对象名称"
        text description "操作描述"
        json details "详细信息"
        string ip_address "IP地址"
        text user_agent "用户代理"
        string request_path "请求路径"
        string request_method "请求方法"
        int response_status "响应状态码"
        float execution_time "执行时间(秒)"
        datetime created_at "创建时间"
    }

    AUDIT_LOG_CONFIG["AUDIT_LOG_CONFIG（审计日志配置表）"] {
        int id PK "主键"
        string name UK "配置名称（唯一）"
        boolean enabled "是否启用"
        json log_actions "记录的操作类型"
        json log_target_types "记录的对象类型"
        json exclude_paths "排除的路径"
        json exclude_users "排除的用户"
        int retention_days "保留天数"
        datetime created_at "创建时间"
        datetime updated_at "更新时间"
    }

    USER ||--|| USER_PROFILE : "拥有档案"
    USER ||--o{ MODEL_VERSION : "创建模型"
    USER ||--o{ MODEL_DEPLOYMENT : "部署模型"
    USER ||--o{ AUDIT_LOG : "产生日志"
    MODEL_VERSION ||--o{ MODEL_DEPLOYMENT : "被部署"
    MODEL_VERSION ||--o{ MODEL_PERFORMANCE : "性能监控"
    MODEL_VERSION |o--o{ MODEL_VERSION : "版本继承"
    AUDIT_LOG_CONFIG ||--o{ AUDIT_LOG : "配置规则"
```

## 表关系说明

| 关系 | 类型 | 说明 |
|------|------|------|
| USER → USER_PROFILE | 一对一 | 每个用户有且仅有一个档案，通过 OneToOneField 关联 |
| USER → MODEL_VERSION | 一对多 | 一个用户可以创建多个模型版本，通过 created_by 外键关联 |
| USER → MODEL_DEPLOYMENT | 一对多 | 一个用户可以执行多次部署，通过 deployed_by 外键关联 |
| USER → AUDIT_LOG | 一对多 | 一个用户可以产生多条审计日志，通过 user 外键关联 |
| MODEL_VERSION → MODEL_DEPLOYMENT | 一对多 | 一个模型版本可以有多次部署记录 |
| MODEL_VERSION → MODEL_PERFORMANCE | 一对多 | 一个模型版本可以有多条性能监控记录 |
| MODEL_VERSION → MODEL_VERSION | 自引用 | 模型版本可以通过 parent_version 指向父版本，支持版本继承 |
| AUDIT_LOG_CONFIG → AUDIT_LOG | 逻辑关联 | 审计日志配置定义了日志记录的规则，控制哪些操作被记录 |
