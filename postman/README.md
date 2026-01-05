# Postman API 测试集合

## 使用方法

### 1. 导入集合到Postman

1. 打开Postman应用
2. 点击左上角 **Import** 按钮
3. 选择文件 `Health_Analysis_System_API.postman_collection.json`
4. 点击 **Import** 完成导入

### 2. 配置环境变量（可选）

在Postman中创建环境变量：
- `base_url`: `http://localhost:5000`

### 3. 测试前准备

1. 确保Flask应用已启动：
   ```bash
   python run.py
   ```

2. 默认管理员账户：
   - 用户名: `admin`
   - 密码: `admin123`

### 4. API测试流程

#### 步骤1: 用户认证
1. 运行 **Authentication > 用户登录**
2. Postman会自动保存session cookie

#### 步骤2: 数据管理测试
1. **上传Excel文件**: 使用 `sample_health_data.xlsx`
2. **获取数据列表**: 查看导入的数据
3. **添加单条记录**: 测试数据添加功能
4. **更新记录**: 测试数据更新（需要先获取记录ID）
5. **删除记录**: 测试数据删除（需要先获取记录ID）

#### 步骤3: 数据分析测试
1. **单指标趋势分析**: 测试可视化数据生成
2. **指标关联分析**: 测试相关性分析
3. **统计分析**: 获取统计摘要
4. **智能健康评估**: 测试评估模型
5. **训练模型**: 管理员功能（需要登录管理员账户）

#### 步骤4: 报告生成测试
1. **生成PDF报告**: 测试报告生成功能

## API端点列表

### 认证接口
- `POST /auth/login` - 用户登录
- `POST /auth/register` - 用户注册
- `GET /auth/logout` - 用户登出

### 数据管理接口
- `POST /data/upload` - 上传Excel文件
- `GET /data/list` - 获取数据列表（分页）
- `POST /data/add` - 添加单条记录
- `PUT /data/update/<id>` - 更新记录
- `DELETE /data/delete/<id>` - 删除记录

### 分析接口
- `GET /analysis/single_indicator` - 单指标趋势分析
- `GET /analysis/correlation` - 指标关联分析
- `GET /analysis/statistics` - 统计分析
- `POST /analysis/assess` - 智能健康评估
- `POST /analysis/train_model` - 训练模型（管理员）

### 报告接口
- `POST /report/generate` - 生成PDF报告

## 测试用例示例

### 示例1: 完整数据流程测试

1. 登录 → 获取session
2. 上传Excel文件 → 验证导入成功
3. 查询数据列表 → 验证数据存在
4. 单指标趋势分析 → 验证图表数据
5. 生成PDF报告 → 验证报告生成

### 示例2: 智能评估测试

1. 登录
2. 调用评估接口，传入健康指标
3. 验证返回的健康状态预测

## 注意事项

1. 大部分接口需要先登录才能访问
2. 文件上传需要使用 `form-data` 格式
3. JSON接口需要使用 `application/json` Content-Type
4. 删除和更新操作需要有效的记录ID
5. 训练模型功能仅管理员可用

## 自动化测试

可以在Postman中创建测试脚本，例如：

```javascript
// 在Tests标签中添加
pm.test("Status code is 200", function () {
    pm.response.to.have.status(200);
});

pm.test("Response is JSON", function () {
    pm.response.to.be.json;
});

pm.test("Response has success field", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData).to.have.property('success');
});
```

## 性能测试

可以使用Postman的Collection Runner进行批量测试和性能监控。










