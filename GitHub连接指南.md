# GitHub远程仓库连接指南

## 步骤1: 配置Git用户信息（已完成）

```bash
git config user.email "3047212013@qq.com"
git config user.name "你的GitHub用户名"  # 需要替换为你的实际GitHub用户名
```

## 步骤2: 创建GitHub仓库

1. 登录GitHub (https://github.com)
2. 点击右上角的 **+** 号，选择 **New repository**
3. 填写仓库信息：
   - Repository name: `health-analysis-system` (或你喜欢的名称)
   - Description: `健康行为数据分析与智能评分系统`
   - 选择 Public 或 Private
   - **不要**勾选 "Initialize this repository with a README"（因为本地已有代码）
   - **不要**勾选 "Add .gitignore"（本地已有）
   - **不要**勾选 "Choose a license"
4. 点击 **Create repository**

## 步骤3: 连接到远程仓库

创建仓库后，GitHub会显示仓库地址，格式为：
```
https://github.com/你的用户名/health-analysis-system.git
```

### 方法1: 如果还没有远程仓库配置

```bash
cd D:\Python\health_analysis_system
git remote add origin https://github.com/你的用户名/仓库名.git
```

### 方法2: 如果需要更新现有的远程仓库地址

```bash
cd D:\Python\health_analysis_system
# 先移除旧的远程仓库
git remote remove origin
# 添加新的远程仓库
git remote add origin https://github.com/你的用户名/仓库名.git
```

## 步骤4: 提交代码

```bash
# 添加所有文件
git add .

# 提交更改
git commit -m "初始提交: 健康行为数据分析系统"

# 如果需要设置主分支名称（如果GitHub使用main而不是master）
git branch -M main
```

## 步骤5: 推送到远程仓库

```bash
# 第一次推送，设置上游分支
git push -u origin main
# 或者如果使用master分支
git push -u origin master
```

## 完整操作流程示例

假设你的GitHub用户名是 `yourusername`，仓库名是 `health-analysis-system`：

```bash
# 1. 进入项目目录
cd D:\Python\health_analysis_system

# 2. 配置用户信息（如果还没配置）
git config user.email "3047212013@qq.com"
git config user.name "yourusername"  # 替换为你的GitHub用户名

# 3. 检查当前分支
git branch

# 4. 如果不在main分支，切换到main（或创建main分支）
git checkout -b main
# 或者如果已有main分支
git checkout main

# 5. 添加所有文件
git add .

# 6. 提交更改
git commit -m "初始提交: 健康行为数据分析系统完整代码"

# 7. 移除旧的远程仓库（如果存在）
git remote remove origin

# 8. 添加新的远程仓库（替换为你的实际仓库地址）
git remote add origin https://github.com/yourusername/health-analysis-system.git

# 9. 验证远程仓库
git remote -v

# 10. 推送到远程
git push -u origin main
```

## 常见问题

### Q: 如何查看我的GitHub用户名？
A: 登录GitHub后，点击右上角头像，你的用户名会显示在菜单中。

### Q: 推送时提示需要认证？
A: GitHub现在需要使用Personal Access Token而不是密码。创建方法：
1. GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Generate new token (classic)
3. 选择权限（至少需要 `repo` 权限）
4. 生成后复制token
5. 推送时密码处输入token

### Q: 如果推送失败怎么办？
A: 
```bash
# 先拉取远程更改（如果有）
git pull origin main --allow-unrelated-histories

# 解决冲突后再推送
git push -u origin main
```

### Q: 如何更新代码到远程？
A: 
```bash
git add .
git commit -m "更新说明"
git push
```

## 下一步

连接成功后，你可以：
- 在GitHub网页上查看代码
- 使用GitHub进行版本管理
- 与其他开发者协作
- 使用GitHub Actions进行CI/CD

