# MCP Database Connect

MCP (Model Context Protocol) 服务器，让 Claude Code 能直接连接和查询数据库。

## 支持的数据库

| 数据库 | 依赖 | 状态 |
|--------|------|------|
| SQLite | 内置 (stdlib) | ✅ 开箱即用 |
| MySQL | `pip install mcp-db-connect[mysql]` | ✅ |
| PostgreSQL | `pip install mcp-db-connect[postgresql]` | ✅ |

## 安装

```bash
# 1. 安装包
pip install -e .

# 2. 注册到 Claude Code
claude mcp add db-connect -- python -m mcp_db_connect.server

# 3. 可选：带环境变量（MySQL/PostgreSQL 密码）
claude mcp add db-connect -e MYSQL_PASSWORD=xxx -- python -m mcp_db_connect.server
```

## 工具

| 工具 | 说明 | 安全 |
|------|------|------|
| `list_databases` | 列出所有数据库 | 只读 |
| `list_tables` | 列出所有表 | 只读 |
| `describe_table` | 查看表结构（列、类型、键） | 只读 |
| `run_query` | 执行查询 (SELECT/WITH/EXPLAIN) | 强制只读 |
| `run_write` | 执行写操作 (INSERT/UPDATE/DELETE) | 需用户显式调用 |

## 使用示例

在 Claude Code 中直接说：

```
列出 sqlite:///D:/myproject/data.db 的所有表
查一下 users 表的结构
SELECT name, email FROM users WHERE id = 1
```

## 连接方式

### SQLite
```
sqlite:///D:/path/to/file.db
:memory:
```

### MySQL
```
mysql://user:password@localhost:3306/mydb
```
或设置环境变量：`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`

### PostgreSQL
```
postgresql://user:password@localhost:5432/mydb
```
或设置环境变量：`PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`, `PGDATABASE`

## 命名连接 (.dbconnect.json)

在项目根目录创建 `.dbconnect.json`：

```json
{
  "connections": {
    "dev": {
      "type": "sqlite",
      "path": "./data.db"
    },
    "staging": {
      "type": "mysql",
      "host": "localhost",
      "port": 3306,
      "user": "reader",
      "password": "${MYSQL_PASSWORD}",
      "database": "staging"
    }
  }
}
```

然后在 Claude Code 中直接使用名称：`列出 dev 的表`

## 安全

- `run_query` 仅允许 SELECT/WITH/EXPLAIN/SHOW/PRAGMA 开头的查询
- 写操作必须通过 `run_write` 工具
- 所有写操作记录到 stderr 审计日志
- 密码可通过 `${ENV_VAR}` 引用，不写死到配置文件

## 卸载

```bash
claude mcp remove db-connect
pip uninstall mcp-db-connect
```
