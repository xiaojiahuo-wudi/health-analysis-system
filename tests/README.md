# 系统测试说明

本目录包含系统测试用例，涵盖功能测试、性能测试和数据准确性测试。

## 测试要求

根据项目需求，系统测试包括以下四个方面：

### 1. 功能测试
- 验证数据导入功能
- 验证可视化图表生成
- 验证评估结果的准确性（与数据集标注的健康状态比对）

### 2. 性能测试
- 支持≥500条数据集的快速导入与分析
- 响应时间≤3秒

### 3. 兼容性测试
- 适配Chrome、Edge等主流浏览器
- 详见 `test_compatibility.md`

### 4. 数据准确性测试
- 分析结果与人工统计的数据集规律一致
- 如"高营养评分对应Good健康状态"的匹配度≥90%

## 运行测试

### 运行所有测试
```bash
cd health_analysis_system
python -m pytest tests/ -v
```

或者使用unittest：
```bash
cd health_analysis_system/tests
python run_all_tests.py
```

### 运行单个测试模块

#### 功能测试
```bash
python -m unittest tests.test_functional -v
```

#### 性能测试
```bash
python -m unittest tests.test_performance -v
```

#### 数据准确性测试
```bash
python -m unittest tests.test_accuracy -v
```

### 运行特定测试用例
```bash
python -m unittest tests.test_functional.FunctionalTestCase.test_data_import -v
```

## 测试覆盖

### 功能测试 (`test_functional.py`)
- ✅ 数据导入测试
- ✅ 数据查询测试
- ✅ 可视化数据生成测试
- ✅ 评估结果准确性测试
- ✅ 报告生成测试

### 性能测试 (`test_performance.py`)
- ✅ 批量数据导入性能测试（500条，≤3秒）
- ✅ 分析响应时间测试（≤3秒）

### 数据准确性测试 (`test_accuracy.py`)
- ✅ 营养评分与健康状态关联性测试（匹配度≥90%）
- ✅ 睡眠时长与压力水平相关性测试
- ✅ 运动时长与健康状态关联性测试（匹配度≥90%）
- ✅ 统计分析结果一致性测试

### 兼容性测试 (`test_compatibility.md`)
- 浏览器兼容性检查清单
- 需要在实际浏览器中手动测试

## 注意事项

1. 测试使用内存数据库（SQLite in-memory），不会影响实际数据
2. 性能测试的时间阈值根据实际运行环境可能需要调整
3. 兼容性测试需要在实际浏览器环境中进行
4. 运行测试前确保已安装所有依赖：
   ```bash
   pip install -r requirements.txt
   ```

## 测试数据

测试会自动生成所需的测试数据，不需要额外的测试数据文件。

## 预期结果

所有测试应全部通过，性能指标应满足要求：
- 500条数据导入时间 ≤ 3秒
- 分析响应时间 ≤ 3秒
- 数据准确性匹配度 ≥ 90%










