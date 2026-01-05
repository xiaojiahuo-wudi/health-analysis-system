# GitLab 连接指南

本指南将帮助您将健康分析系统项目导入到 GitLab。

## 方法一：使用自动化脚本（推荐）

### 步骤 1: 运行 GitLab 设置脚本

在 PowerShell 中运行：

```powershell
.\setup_gitlab.ps1
```

脚本会引导您完成以下步骤：
1. 配置 Git 用户信息
2. 输入 GitLab 用户名和仓库名
3. 选择 GitLab 服务器（GitLab.com 或自定义服务器）
4. 添加远程仓库
5. 推送代码到 GitLab

### 步骤 2: 在 GitLab 上创建仓库

在运行脚本之前，请先在 GitLab 上创建新仓库：

1. 访问 GitLab（如果是 GitLab.com，访问 https://gitlab.com/projects/new）
2. 点击 "New project" 或 "新建项目"
3. 选择 "Create blank project"（创建空白项目）
4. 输入项目名称（例如：`health-analysis-system`）
5. **重要**：不要勾选 "Initialize repository with a README"
6. 点击 "Create project"（创建项目）

## 方法二：手动配置

### 步骤 1: 在 GitLab 上创建仓库

按照方法一的步骤 2 在 GitLab 上创建新仓库。

### 步骤 2: 添加 GitLab 远程仓库

根据您的需求选择以下方式之一：

#### 选项 A: 添加 GitLab 作为新的远程仓库（保留 GitHub）

```powershell
# 添加 GitLab 作为 gitlab 远程仓库
git remote add gitlab https://gitlab.com/你的用户名/仓库名.git

# 或者使用自定义 GitLab 服务器
git remote add gitlab https://你的gitlab服务器/你的用户名/仓库名.git
```

#### 选项 B: 替换现有的 origin 为 GitLab

```powershell
# 移除现有的 origin
git remote remove origin

# 添加 GitLab 作为新的 origin
git remote add origin https://gitlab.com/你的用户名/仓库名.git
```

### 步骤 3: 验证远程仓库配置

```powershell
git remote -v
```

您应该能看到配置的远程仓库地址。

### 步骤 4: 推送代码到 GitLab

```powershell
# 推送到 GitLab（如果使用 gitlab 作为远程名称）
git push -u gitlab main

# 或者如果使用 origin 作为远程名称
git push -u origin main
```

## 认证方式

### 方式 1: Personal Access Token（推荐）

1. 在 GitLab 中：**Settings** -> **Access Tokens**
2. 创建新的 Token：
   - **Token name**: 输入一个名称（例如：`git-push-token`）
   - **Expiration date**: 设置过期日期（可选）
   - **Select scopes**: 勾选 `api`, `read_repository`, `write_repository`
3. 点击 **Create personal access token**
4. **重要**：复制生成的 Token（只显示一次）
5. 推送时：
   - **Username**: 输入您的 GitLab 用户名
   - **Password**: 输入刚才复制的 Personal Access Token

### 方式 2: SSH 密钥

1. 生成 SSH 密钥（如果还没有）：
   ```powershell
   ssh-keygen -t ed25519 -C "your_email@example.com"
   ```

2. 复制公钥内容：
   ```powershell
   cat ~/.ssh/id_ed25519.pub
   ```

3. 在 GitLab 中添加 SSH 密钥：
   - **Settings** -> **SSH Keys**
   - 粘贴公钥内容
   - 点击 **Add key**

4. 将远程仓库 URL 改为 SSH 格式：
   ```powershell
   git remote set-url gitlab git@gitlab.com:你的用户名/仓库名.git
   ```

## 常见问题

### Q: 推送时提示认证失败

**A**: 请确保：
1. 使用 Personal Access Token 而不是密码
2. Token 具有 `write_repository` 权限
3. 用户名和 Token 输入正确

### Q: 如何同时保留 GitHub 和 GitLab？

**A**: 使用不同的远程名称：
```powershell
git remote add github https://github.com/用户名/仓库名.git
git remote add gitlab https://gitlab.com/用户名/仓库名.git
```

然后可以分别推送：
```powershell
git push github main
git push gitlab main
```

### Q: 如何查看当前的远程仓库？

**A**: 运行：
```powershell
git remote -v
```

## 完成后的操作

推送成功后，您可以在 GitLab 上查看您的代码：
- GitLab.com: `https://gitlab.com/你的用户名/仓库名`
- 自定义服务器: `https://你的gitlab服务器/你的用户名/仓库名`

## 后续推送

配置完成后，以后只需要：

```powershell
# 如果使用 gitlab 作为远程名称
git push gitlab main

# 如果使用 origin 作为远程名称
git push origin main
```
