# Git & MySQL 使用教学文档

---

## 目录

### Git 篇
1. [Git 简介](#git-简介)
2. [安装与配置](#git-安装与配置)
3. [核心概念](#git-核心概念)
4. [基本操作](#git-基本操作)
5. [分支管理](#git-分支管理)
6. [远程仓库](#git-远程仓库)
7. [撤销与回退](#git-撤销与回退)
8. [常用工作流](#git-常用工作流)
9. [实用技巧](#git-实用技巧)

### MySQL 篇
10. [MySQL 简介](#mysql-简介)
11. [安装与连接](#mysql-安装与连接)
12. [数据库操作](#数据库操作)
13. [表操作](#表操作)
14. [数据操作 (CRUD)](#数据操作-crud)
15. [查询进阶](#查询进阶)
16. [索引与优化](#索引与优化)
17. [用户与权限](#用户与权限)
18. [备份与恢复](#备份与恢复)

---

## Git 篇

### Git 简介

Git 是一个**分布式版本控制系统**，用于跟踪文件变化、协作开发、管理代码历史。

| 概念 | 说明 |
|------|------|
| 工作区 (Working Directory) | 你电脑上的项目文件夹 |
| 暂存区 (Staging Area) | 临时存放要提交的修改 |
| 本地仓库 (Local Repository) | `.git` 目录，存储所有版本历史 |
| 远程仓库 (Remote Repository) | GitHub / GitLab 等服务器上的仓库 |

---

### Git 安装与配置

#### 安装

- **Windows**: 下载 [git-scm.com](https://git-scm.com) 安装包
- **macOS**: `brew install git`
- **Linux**: `sudo apt install git` (Debian/Ubuntu) 或 `sudo yum install git` (CentOS)

#### 基本配置

```bash
# 设置用户名和邮箱（必做）
git config --global user.name "你的名字"
git config --global user.email "your-email@example.com"

# 设置默认分支名（可选，通常设为 main）
git config --global init.defaultBranch main

# 查看所有配置
git config --list
```

---

### Git 核心概念

```
工作区  ──git add──▶  暂存区  ──git commit──▶  本地仓库  ──git push──▶  远程仓库
  ◀─────────────────────────────────────────────────────────────────────────
                              git pull / git clone
```

- **`git add`**：把修改从工作区添加到暂存区
- **`git commit`**：把暂存区的内容提交到本地仓库，生成一个版本快照
- **`git push`**：把本地仓库的提交推送到远程仓库
- **`git pull`**：从远程仓库拉取最新代码并合并到本地
- **`git clone`**：把远程仓库完整复制到本地

---

### Git 基本操作

#### 创建仓库

```bash
# 在现有项目中初始化
git init

# 克隆远程仓库
git clone https://github.com/user/repo.git
git clone git@github.com:user/repo.git          # SSH 方式
```

#### 日常工作流

```bash
# 查看文件状态
git status

# 查看修改内容
git diff                  # 工作区 vs 暂存区
git diff --staged         # 暂存区 vs 最新提交

# 添加文件到暂存区
git add <file>            # 添加指定文件
git add .                 # 添加所有修改
git add -p                # 交互式选择要添加的修改块

# 提交
git commit -m "提交信息"
git commit -m "标题" -m "详细描述"   # 带详细描述的提交

# 查看提交历史
git log
git log --oneline         # 简洁模式
git log --graph --oneline # 图形化分支历史
```

#### 提交信息规范

```bash
# 推荐格式：<type>: <简短描述>
git commit -m "feat: 添加用户登录功能"
git commit -m "fix: 修复订单金额计算错误"
git commit -m "docs: 更新 API 文档"
git commit -m "refactor: 重构数据库连接模块"
```

| 前缀 | 含义 |
|------|------|
| `feat` | 新功能 |
| `fix` | 修复 Bug |
| `docs` | 文档变更 |
| `style` | 代码格式（不影响功能） |
| `refactor` | 重构 |
| `test` | 添加/修改测试 |
| `chore` | 构建/工具变更 |

---

### Git 分支管理

#### 分支基础

```bash
# 查看分支
git branch                 # 本地分支
git branch -r              # 远程分支
git branch -a              # 所有分支

# 创建分支
git branch <branch-name>
git checkout -b <branch-name>   # 创建并切换

# 切换分支
git checkout <branch-name>
git switch <branch-name>        # Git 2.23+ 推荐

# 删除分支
git branch -d <branch-name>     # 安全删除（已合并）
git branch -D <branch-name>     # 强制删除
```

#### 合并分支

```bash
# 将 feature 分支合并到当前分支
git merge feature

# 合并策略
git merge --no-ff feature       # 保留分支历史（推荐）
git merge --squash feature      # 压缩为一个提交
```

#### 合并冲突解决

```bash
# 当合并出现冲突时：
# 1. 手动编辑冲突文件，保留需要的代码
# 2. 标记为已解决
git add <resolved-file>

# 3. 完成合并
git commit

# 或者放弃合并
git merge --abort
```

冲突标记示例：
```
<<<<<<< HEAD
当前分支的代码
=======
要合并分支的代码
>>>>>>> feature-branch
```

#### Rebase（变基）

```bash
# 将当前分支变基到 main
git rebase main

# 交互式 rebase（合并多个提交）
git rebase -i HEAD~3      # 对最近 3 个提交操作
```

> ⚠️ **注意**：不要对已推送到远程的公共分支执行 rebase。

---

### Git 远程仓库

```bash
# 查看远程仓库
git remote -v

# 添加远程仓库
git remote add origin <url>

# 推送
git push origin main              # 推送到指定分支
git push -u origin main           # 首次推送并建立追踪

# 拉取
git pull                          # = git fetch + git merge
git pull --rebase                 # = git fetch + git rebase（推荐）
git fetch                         # 只下载，不合并

# 删除远程分支
git push origin --delete <branch>
```

---

### Git 撤销与回退

```bash
# 撤销工作区修改（尚未 add）
git checkout -- <file>            # 旧语法
git restore <file>                # 新语法 (Git 2.23+)

# 撤销暂存区（已经 add，尚未 commit）
git reset HEAD <file>             # 旧语法
git restore --staged <file>       # 新语法

# 撤销最近一次提交
git reset --soft HEAD~1           # 保留修改在暂存区
git reset --mixed HEAD~1          # 保留修改在工作区（默认）
git reset --hard HEAD~1           # 完全丢弃修改 ⚠️

# 创建新提交来撤销旧提交（安全，适合已推送的提交）
git revert <commit-hash>

# 查看所有操作历史（救命命令）
git reflog
```

| 命令 | 安全程度 | 场景 |
|------|---------|------|
| `git restore` | 安全 | 丢弃未暂存的修改 |
| `git revert` | 安全 | 撤销已推送的提交 |
| `git reset --soft` | 中等 | 重新组织提交 |
| `git reset --hard` | 危险 | 彻底回退 |

---

### Git 常用工作流

#### Git Flow

```
main     ──●──────────●──────────●────
            \        / \        /
develop  ───●──●──●──●──●──●──●──●──
              \    /     \    /
feature/A  ───●──●       \  /
feature/B  ───────────────●──●
```

#### GitHub Flow（简单项目推荐）

```
main ──●──●──●──●──●──●── (直接部署)
        \        /
feature ─●──●──●
```

1. 从 `main` 创建功能分支
2. 在分支上开发并提交
3. 发起 Pull Request
4. 代码审查后合并到 `main`

---

### Git 实用技巧

```bash
# 暂存当前工作（临时切换分支）
git stash
git stash pop              # 恢复最近一次 stash
git stash list             # 查看 stash 列表

# 给提交打标签
git tag v1.0.0
git tag -a v1.0.0 -m "版本 1.0.0"
git push origin --tags

# 查看某个文件的修改历史
git log -p <file>
git blame <file>           # 查看每行代码的作者

# 忽略文件 (.gitignore)
# 创建 .gitignore 文件，内容示例：
node_modules/
*.log
.env
dist/
.DS_Store

# 别名设置
git config --global alias.co checkout
git config --global alias.br branch
git config --global alias.st status
git config --global alias.lg "log --oneline --graph --all"
```

---

## MySQL 篇

### MySQL 简介

MySQL 是一个开源的关系型数据库管理系统（RDBMS），使用 SQL（结构化查询语言）进行数据操作。

| 概念 | 说明 |
|------|------|
| 数据库 (Database) | 表的集合，一个项目通常对应一个数据库 |
| 表 (Table) | 数据的二维结构，由行和列组成 |
| 行 (Row) | 一条数据记录 |
| 列 (Column) | 一个字段，有明确的数据类型 |
| 主键 (Primary Key) | 唯一标识一行数据的字段 |
| 外键 (Foreign Key) | 关联其他表的字段 |
| 索引 (Index) | 加速查询的数据结构 |

---

### MySQL 安装与连接

#### 安装

- **Windows**: 下载 [MySQL Installer](https://dev.mysql.com/downloads/installer/)
- **macOS**: `brew install mysql`
- **Linux**: `sudo apt install mysql-server`

#### 连接数据库

```bash
# 命令行连接
mysql -u root -p                        # 输入密码后连接
mysql -u root -p -h 127.0.0.1 -P 3306  # 指定主机和端口

# 退出
exit;
```

---

### 数据库操作

```sql
-- 查看所有数据库
SHOW DATABASES;

-- 创建数据库
CREATE DATABASE my_database;
CREATE DATABASE my_database CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 选择/切换数据库
USE my_database;

-- 查看当前数据库
SELECT DATABASE();

-- 删除数据库（危险操作！）
DROP DATABASE my_database;
```

---

### 表操作

#### 创建表

```sql
CREATE TABLE users (
    id          INT AUTO_INCREMENT PRIMARY KEY COMMENT '用户ID',
    username    VARCHAR(50)  NOT NULL UNIQUE    COMMENT '用户名',
    email       VARCHAR(100) NOT NULL UNIQUE    COMMENT '邮箱',
    password    VARCHAR(255) NOT NULL           COMMENT '密码',
    age         TINYINT UNSIGNED                COMMENT '年龄',
    is_active   TINYINT(1)   DEFAULT 1          COMMENT '是否激活',
    created_at  DATETIME     DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at  DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';
```

#### 常用数据类型

| 类型 | 说明 | 示例 |
|------|------|------|
| `INT` | 整数 | `INT`, `INT UNSIGNED` |
| `BIGINT` | 大整数 | 自增 ID 推荐 |
| `TINYINT` | 小整数 (-128~127) | 状态标记 |
| `DECIMAL(M,D)` | 精确小数 | `DECIMAL(10,2)` 金额 |
| `VARCHAR(N)` | 可变长度字符串 | `VARCHAR(255)` |
| `CHAR(N)` | 定长字符串 | `CHAR(2)` 国家代码 |
| `TEXT` | 长文本 | 文章内容 |
| `LONGTEXT` | 超大文本 | 日志 |
| `DATE` | 日期 | `2024-01-15` |
| `DATETIME` | 日期时间 | `2024-01-15 14:30:00` |
| `TIMESTAMP` | 时间戳 | 自动更新 |
| `JSON` | JSON 数据 | `{"key": "value"}` |
| `ENUM` | 枚举 | `ENUM('男','女','其他')` |
| `BOOLEAN` | 布尔 (TINYINT(1)) | `0` 或 `1` |

#### 修改表结构

```sql
-- 添加列
ALTER TABLE users ADD COLUMN phone VARCHAR(20) COMMENT '手机号';

-- 修改列
ALTER TABLE users MODIFY COLUMN age SMALLINT UNSIGNED;
ALTER TABLE users CHANGE COLUMN phone mobile VARCHAR(20) COMMENT '手机号';

-- 删除列
ALTER TABLE users DROP COLUMN mobile;

-- 添加索引
ALTER TABLE users ADD INDEX idx_username (username);
ALTER TABLE users ADD INDEX idx_email_age (email, age);  -- 联合索引

-- 查看表结构
DESC users;
SHOW CREATE TABLE users;
```

#### 删除表

```sql
DROP TABLE IF EXISTS users;
TRUNCATE TABLE users;   -- 清空表数据（保留结构）
```

---

### 数据操作 (CRUD)

#### INSERT — 插入数据

```sql
-- 插入单行
INSERT INTO users (username, email, password, age)
VALUES ('zhangsan', 'zhangsan@example.com', 'hashed_password', 25);

-- 插入多行
INSERT INTO users (username, email, password, age) VALUES
    ('lisi', 'lisi@example.com', 'pass123', 30),
    ('wangwu', 'wangwu@example.com', 'pass456', 28);

-- 插入查询结果
INSERT INTO active_users SELECT * FROM users WHERE is_active = 1;
```

#### SELECT — 查询数据

```sql
-- 查询所有列
SELECT * FROM users;

-- 查询指定列
SELECT id, username, email FROM users;

-- 条件查询
SELECT * FROM users WHERE age > 25;
SELECT * FROM users WHERE age BETWEEN 20 AND 30;
SELECT * FROM users WHERE username IN ('zhangsan', 'lisi');
SELECT * FROM users WHERE email LIKE '%@example.com';
SELECT * FROM users WHERE age > 25 AND is_active = 1;
SELECT * FROM users WHERE age < 20 OR age > 60;

-- 排序
SELECT * FROM users ORDER BY created_at DESC;
SELECT * FROM users ORDER BY age ASC, created_at DESC;

-- 分页
SELECT * FROM users LIMIT 10;           -- 前 10 条
SELECT * FROM users LIMIT 10 OFFSET 20; -- 跳过 20 条，取 10 条 (第3页)

-- 去重
SELECT DISTINCT age FROM users;
```

#### UPDATE — 更新数据

```sql
-- 更新单行（务必加 WHERE！）
UPDATE users SET age = 26 WHERE id = 1;

-- 更新多列
UPDATE users SET age = 27, is_active = 0 WHERE id = 1;

-- 批量更新
UPDATE users SET is_active = 0 WHERE last_login < '2024-01-01';
```

> ⚠️ **注意**：执行 UPDATE 或 DELETE 前，先用同样的 WHERE 条件做 SELECT 确认！

#### DELETE — 删除数据

```sql
-- 删除指定行
DELETE FROM users WHERE id = 1;

-- 删除所有数据（谨慎！）
DELETE FROM users;           -- 逐行删除，可回滚
TRUNCATE TABLE users;        -- 直接清空，不可回滚，更快
```

---

### 查询进阶

#### 聚合函数

```sql
SELECT COUNT(*)    FROM users;                     -- 行数
SELECT AVG(age)    FROM users;                     -- 平均值
SELECT SUM(age)    FROM users;                     -- 求和
SELECT MAX(age)    FROM users;                     -- 最大值
SELECT MIN(age)    FROM users;                     -- 最小值
```

#### 分组与过滤

```sql
-- GROUP BY — 分组统计
SELECT age, COUNT(*) AS count
FROM users
GROUP BY age;

-- HAVING — 对分组结果过滤
SELECT age, COUNT(*) AS count
FROM users
GROUP BY age
HAVING count > 1;

-- WHERE vs HAVING：
-- WHERE  作用于分组前的行
-- HAVING 作用于分组后的结果
```

#### 连接查询 (JOIN)

```sql
-- 假设有两张表：users 和 orders

-- INNER JOIN — 只返回两表匹配的行
SELECT u.username, o.order_id, o.amount
FROM users u
INNER JOIN orders o ON u.id = o.user_id;

-- LEFT JOIN — 返回左表所有行，右表无匹配则为 NULL
SELECT u.username, o.order_id
FROM users u
LEFT JOIN orders o ON u.id = o.user_id;

-- RIGHT JOIN — 返回右表所有行
SELECT u.username, o.order_id
FROM users u
RIGHT JOIN orders o ON u.id = o.user_id;

-- 多表连接
SELECT u.username, o.order_id, p.product_name
FROM users u
JOIN orders o ON u.id = o.user_id
JOIN products p ON o.product_id = p.id;
```

#### 子查询

```sql
-- 子查询在 WHERE 中
SELECT * FROM users
WHERE id IN (SELECT user_id FROM orders WHERE amount > 100);

-- 子查询在 FROM 中（派生表）
SELECT avg_age FROM (
    SELECT AVG(age) AS avg_age FROM users
) AS t;

-- 子查询在 SELECT 中
SELECT username, (SELECT COUNT(*) FROM orders WHERE user_id = u.id) AS order_count
FROM users u;
```

#### UNION 联合查询

```sql
-- 合并两个查询结果（自动去重）
SELECT username FROM users WHERE is_active = 1
UNION
SELECT username FROM archived_users;

-- UNION ALL 不去重，更快
SELECT username FROM users
UNION ALL
SELECT username FROM archived_users;
```

---

### 索引与优化

#### 创建索引

```sql
-- 普通索引
CREATE INDEX idx_username ON users(username);

-- 唯一索引
CREATE UNIQUE INDEX idx_email ON users(email);

-- 联合索引（最左前缀原则）
CREATE INDEX idx_age_active ON users(age, is_active);

-- 全文索引（用于文本搜索）
CREATE FULLTEXT INDEX idx_content ON articles(title, content);
```

#### 索引使用原则

| 原则 | 说明 |
|------|------|
| 最左前缀 | 联合索引 `(a, b, c)` 中查询条件必须有 `a` 才能用到索引 |
| 选择性高的列 | 值越分散的列越适合建索引（如邮箱） |
| 避免过多索引 | 索引会降低写入速度，占用空间 |
| 覆盖索引 | SELECT 的列都在索引中时无需回表，速度最快 |

#### 查看执行计划

```sql
-- 在 SELECT 前加 EXPLAIN 查看查询如何执行
EXPLAIN SELECT * FROM users WHERE email = 'test@example.com';

-- 关键字段：
-- type:    ALL(全表扫描) < index < range < ref < const(最优)
-- key:     实际使用的索引
-- rows:    预估扫描行数
-- Extra:   Using index(覆盖索引) / Using filesort(需要优化) / Using temporary(需要优化)
```

#### 查询优化速查

```sql
-- ✅ 好 — 使用索引
SELECT * FROM users WHERE id = 100;

-- ❌ 差 — 函数包裹列导致索引失效
SELECT * FROM users WHERE YEAR(created_at) = 2024;
-- ✅ 改为
SELECT * FROM users WHERE created_at >= '2024-01-01' AND created_at < '2025-01-01';

-- ❌ 差 — 前导模糊查询导致索引失效
SELECT * FROM users WHERE username LIKE '%zhang%';
-- ✅ 后置模糊可以使用索引
SELECT * FROM users WHERE username LIKE 'zhang%';

-- ❌ 差 — 隐式类型转换导致索引失效
SELECT * FROM users WHERE phone = 13800138000;  -- phone 是 VARCHAR
-- ✅ 改为
SELECT * FROM users WHERE phone = '13800138000';

-- ❌ 避免 SELECT *，只查需要的列
SELECT id, username FROM users WHERE age > 25;
```

---

### 用户与权限

```sql
-- 创建用户
CREATE USER 'app_user'@'localhost' IDENTIFIED BY 'StrongPassword123!';
CREATE USER 'app_user'@'%' IDENTIFIED BY 'StrongPassword123!';  -- 允许远程连接

-- 授权
GRANT SELECT, INSERT, UPDATE, DELETE ON my_database.* TO 'app_user'@'localhost';
GRANT ALL PRIVILEGES ON my_database.* TO 'app_user'@'localhost';  -- 全部权限

-- 查看权限
SHOW GRANTS FOR 'app_user'@'localhost';

-- 撤销权限
REVOKE DELETE ON my_database.* FROM 'app_user'@'localhost';

-- 修改密码
ALTER USER 'app_user'@'localhost' IDENTIFIED BY 'NewPassword456!';

-- 删除用户
DROP USER 'app_user'@'localhost';

-- 刷新权限（修改权限后执行）
FLUSH PRIVILEGES;
```

---

### 备份与恢复

```bash
# === 命令行备份 ===

# 备份单个数据库
mysqldump -u root -p my_database > backup.sql

# 备份所有数据库
mysqldump -u root -p --all-databases > all_backup.sql

# 只备份结构，不备份数据
mysqldump -u root -p --no-data my_database > schema.sql

# 只备份数据，不备份结构
mysqldump -u root -p --no-create-info my_database > data.sql

# 备份单张表
mysqldump -u root -p my_database users > users_backup.sql

# 压缩备份
mysqldump -u root -p my_database | gzip > backup.sql.gz
```

```bash
# === 命令行恢复 ===

# 恢复数据库
mysql -u root -p my_database < backup.sql

# 恢复压缩备份
gunzip < backup.sql.gz | mysql -u root -p my_database

# 先创建数据库再恢复
mysql -u root -p -e "CREATE DATABASE my_database"
mysql -u root -p my_database < backup.sql
```

```sql
-- === SQL 内备份 ===

-- 导出到文件（需要 FILE 权限）
SELECT * FROM users
INTO OUTFILE '/tmp/users.csv'
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n';

-- 导入 CSV
LOAD DATA INFILE '/tmp/users.csv'
INTO TABLE users
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n';
```

---

## 附录

### A. Git & MySQL 常用命令速查

#### Git 速查

| 命令 | 作用 |
|------|------|
| `git init` | 初始化仓库 |
| `git clone <url>` | 克隆仓库 |
| `git status` | 查看状态 |
| `git add <file>` | 暂存文件 |
| `git commit -m "msg"` | 提交 |
| `git push origin main` | 推送到远程 |
| `git pull` | 拉取更新 |
| `git branch` | 查看分支 |
| `git checkout -b <name>` | 创建并切换分支 |
| `git merge <branch>` | 合并分支 |
| `git stash` / `git stash pop` | 暂存/恢复工作 |
| `git log --oneline` | 查看历史 |
| `git reset --hard HEAD~1` | 回退一个版本 |

#### MySQL 速查

| 命令 | 作用 |
|------|------|
| `SHOW DATABASES;` | 查看所有数据库 |
| `CREATE DATABASE <name>;` | 创建数据库 |
| `USE <database>;` | 选择数据库 |
| `SHOW TABLES;` | 查看所有表 |
| `DESC <table>;` | 查看表结构 |
| `SELECT ... FROM ... WHERE ...` | 查询 |
| `INSERT INTO ... VALUES ...` | 插入 |
| `UPDATE ... SET ... WHERE ...` | 更新 |
| `DELETE FROM ... WHERE ...` | 删除 |
| `CREATE INDEX ... ON ...` | 创建索引 |
| `EXPLAIN SELECT ...` | 查看执行计划 |

### B. 推荐学习资源

- **Pro Git**: https://git-scm.com/book/zh/v2
- **Git 可视化学习**: https://learngitbranching.js.org
- **MySQL 官方文档**: https://dev.mysql.com/doc/refman/8.0/en/
- **SQL 在线练习**: https://sqlzoo.net / https://datalemur.com

---

> 📅 文档生成日期：2026-06-30
> ✍️ 本教程涵盖了 Git 和 MySQL 的日常使用核心内容，建议配合实操练习。
