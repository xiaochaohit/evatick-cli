# EVA CLI

`eva` 是 EVA 的命令行客户端，通过版本化 HTTP API 查询规范化的金融标的、行情快照、行情柱和指数成分数据。它适合终端用户、自动化脚本和 AI Agent 调用。

当前版本支持中国内地 A 股，以及上交所、深交所和中证指数。

## 安装

需要 CPython 3.11 或更高版本：

```shell
python -m pip install .
eva --help
eva version
```

如需导出 Parquet：

```shell
python -m pip install 'evatick[parquet]'
```

## 连接服务

默认连接 `http://127.0.0.1:8765`。可以将服务地址和 API 密钥保存到仅当前用户可读的配置文件：

```shell
eva config set --base-url https://api.example.com --api-key 'eva_...'
eva config show
eva health
```

默认配置文件位于 `~/.config/eva/config.json`。也可以使用以下环境变量：

- `EVA_CONFIG`：指定配置文件路径
- `EVA_SERVER_URL`：临时覆盖服务地址
- `EVA_API_KEY`：临时覆盖 API 密钥

命令行参数优先于环境变量，环境变量优先于配置文件。

## 常用命令

```shell
eva health
eva version

eva instrument list
eva instrument search --query 平安银行 --type equity
eva instrument resolve --query 000001 --type equity
eva instrument show --id cn:equity:XSHE:000001

eva stock quotes --symbol 000001
eva stock bars --symbol 000001 --start 2026-08-01 --limit 5

eva index bars --symbol 000300 --interval 15m \
  --start 2026-08-14 --end 2026-08-14
eva index constituents --symbol 000300 --limit 20
```

## 导出数据

列表命令支持 JSON、JSONL、CSV 和 Parquet：

```shell
eva stock bars --symbol 000001 \
  --start 2026-01-01 \
  --output bars.csv \
  --format csv
```

使用 `--overwrite` 覆盖已有文件，使用 `--limit` 控制输出记录数。

## 开发

```shell
python -m pip install -e '.[test,parquet]'
python -m pytest
python -m build
```

服务端代码和 OpenAPI 契约由独立的 `evatick-server` 仓库维护。

市场数据仅供研究与参考，不构成投资建议。
