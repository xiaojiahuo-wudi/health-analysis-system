# 健康行为数据分析与智能评分系统

基于Flask框架开发的健康数据分析平台，提供数据管理、可视化分析、智能健康评估和报告生成等功能。

## 功能特性

### 1. 数据管理模块
- ✅ Excel批量导入健康数据集
- ✅ 支持单条记录添加、编辑、删除
- ✅ 数据查询和分页展示
- ✅ 支持管理员和普通用户权限区分

### 2. 可视化分析模块
- ✅ 单指标趋势图表（睡眠时长、运动时长、营养评分等）
- ✅ 多指标关联分析（散点图展示指标间关系）
- ✅ 相关系数计算和分析
- ✅ 基于ECharts的交互式图表

### 3. 智能评估模块
- ✅ 基于机器学习的健康状态自动评估
- ✅ 支持Poor/Average/Good三种健康状态判定
- ✅ 随机森林分类算法
- ✅ 规则基础的备用评估方法

### 4. 报告生成模块
- ✅ 个性化健康分析报告生成
- ✅ PDF格式导出
- ✅ 包含统计分析、健康状态分布、个性化建议

### 5. 用户模块
- ✅ 用户注册和登录
- ✅ 角色管理（管理员/普通用户）
- ✅ 数据权限控制

## 技术栈

### 后端
- **Python 3.7+**
- **Flask** - Web框架
- **Flask-SQLAlchemy** - ORM数据库操作
- **Flask-Login** - 用户认证
- **Pandas** - 数据处理
- **scikit-learn** - 机器学习模型
- **SQLite** - 数据库（可切换为MySQL）

### 前端
- **HTML/CSS/JavaScript** - 基础前端技术
- **ECharts 5.4** - 数据可视化
- **响应式设计** - 适配不同屏幕尺寸

## 安装和运行

### 1. 环境要求
- Python 3.7 或更高版本
- pip 包管理器

### 2. 安装依赖

```bash
# 进入项目目录
cd health_analysis_system

# 安装依赖包
pip install -r requirements.txt
```

### 3. 运行应用

```bash
python run.py
```

应用将在 `http://localhost:5000` 启动

### 4. 默认账户

系统会自动创建默认管理员账户：
- **用户名**: admin
- **密码**: admin123

## 项目结构

```
health_analysis_system/
├── app/                    # 应用主目录
│   ├── __init__.py        # 应用初始化
│   ├── models.py          # 数据库模型
│   ├── routes/            # 路由蓝图
│   │   ├── main.py        # 主页面路由
│   │   ├── auth.py        # 认证路由
│   │   ├── data.py        # 数据管理路由
│   │   ├── analysis.py    # 分析路由
│   │   └── report.py      # 报告路由
│   ├── utils/             # 工具模块
│   │   └── assessment_model.py  # 智能评估模型
│   ├── static/            # 静态文件
│   │   ├── css/           # 样式文件
│   │   └── js/            # JavaScript文件
│   └── templates/         # HTML模板
│       ├── base.html      # 基础模板
│       ├── index.html     # 首页
│       ├── dashboard.html # 仪表板
│       ├── auth/          # 认证页面
│       ├── data/          # 数据管理页面
│       ├── analysis/      # 分析页面
│       └── report/        # 报告页面
├── config.py              # 配置文件
├── run.py                 # 应用入口
├── requirements.txt       # 依赖列表
├── database/              # 数据库目录
├── uploads/               # 上传文件目录
└── README.md              # 项目说明
```

## 数据格式

系统支持Excel文件导入，数据格式要求：

| 列名 | 说明 | 类型 | 必填 |
|------|------|------|------|
| date | 日期 | 日期 | 是 |
| physical_activity | 运动时长（小时） | 数字 | 否 |
| steps | 步数 | 整数 | 否 |
| nutrition_score | 营养评分（0-100） | 数字 | 否 |
| calories | 卡路里摄入 | 数字 | 否 |
| sleep_duration | 睡眠时长（小时） | 数字 | 否 |
| sleep_quality | 睡眠质量（0-100） | 数字 | 否 |
| stress_level | 压力水平（0-100） | 数字 | 否 |
| heart_rate | 心率 | 整数 | 否 |
| health_status | 健康状态（Poor/Average/Good） | 文本 | 否 |

**注意**: 列名支持中英文，系统会自动识别常见变体。

## API接口

### 数据管理
- `GET /data/` - 数据管理页面
- `POST /data/upload` - 上传Excel文件
- `GET /data/list` - 获取数据列表（分页）
- `POST /data/add` - 添加单条记录
- `PUT /data/update/<id>` - 更新记录
- `DELETE /data/delete/<id>` - 删除记录

### 数据分析
- `GET /analysis/` - 分析页面
- `GET /analysis/single_indicator` - 单指标趋势数据
- `GET /analysis/correlation` - 指标关联分析
- `POST /analysis/assess` - 智能健康评估
- `POST /analysis/train_model` - 训练评估模型（管理员）
- `GET /analysis/statistics` - 统计分析

### 报告生成
- `GET /report/` - 报告页面
- `POST /report/generate` - 生成PDF报告

### 用户认证
- `GET /auth/login` - 登录页面
- `POST /auth/login` - 用户登录
- `GET /auth/register` - 注册页面
- `POST /auth/register` - 用户注册
- `GET /auth/logout` - 用户登出

## 使用说明

### 1. 导入数据

1. 登录系统后，进入"数据管理"页面
2. 选择Excel文件（格式见上方数据格式说明）
3. 点击"上传并导入"
4. 系统会自动解析并导入数据

### 2. 数据分析

1. 进入"数据分析"页面
2. 选择"单指标趋势"查看单个指标的变化趋势
3. 选择"指标关联分析"查看两个指标之间的关联关系
4. 选择"统计分析"查看数据的统计摘要

### 3. 生成报告

1. 进入"报告生成"页面
2. 选择日期范围
3. 点击"生成PDF报告"
4. 系统会自动生成并下载PDF报告

### 4. 训练模型（管理员）

1. 确保数据库中有足够带标签的健康数据（至少10条）
2. 点击导航栏的"训练模型"按钮
3. 系统会使用现有数据训练评估模型
4. 训练完成后，新增数据会自动使用模型进行评估

## 测试要求

### 功能测试
- ✅ 数据导入功能测试
- ✅ 可视化图表生成测试
- ✅ 评估结果准确性测试（与数据集标签对比）

### 性能测试
- ✅ 支持≥500条数据集快速导入
- ✅ 响应时间≤3秒

### 兼容性测试
- ✅ Chrome浏览器
- ✅ Edge浏览器

### 数据准确性测试
- ✅ 分析结果与手动统计数据一致性≥90%

## 数据源

系统使用Kaggle公开数据集："Holistic Health & Lifestyle Score Dataset"

## 开发环境

- **操作系统**: Windows/macOS
- **IDE**: PyCharm / VSCode
- **版本控制**: Git

## 注意事项

1. 首次运行会自动创建SQLite数据库
2. 默认管理员账户密码请及时修改
3. 生产环境请修改`config.py`中的`SECRET_KEY`
4. 大量数据导入建议使用批量上传功能
5. 模型训练需要一定量的标注数据，建议至少100条以上

## 许可证

本项目仅供学习和研究使用。

## 更新日志

### v1.0.0 (2024)
- ✅ 初始版本发布
- ✅ 实现基本数据管理功能
- ✅ 实现可视化分析功能
- ✅ 实现智能评估模型
- ✅ 实现报告生成功能











