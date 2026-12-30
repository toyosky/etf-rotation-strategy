# 统一数据基础设施 v1（2026-12-30）
状态：第一阶段实施；不修改原生产策略、同步脚本或已存在的数据。E/R仍封存。S2/S3等待新增信息及数据质量审计，不能用计划中的数据做回测。

## 存储职责
- Supabase PostgreSQL：现有19只日线（含研究候选）、15只分钟线、净值溢价、元数据；新增研究目录和外部日/周频长表。
- R2：私有 Standard bucket `etf-investment-research`，亚太位置提示；已创建并通过 infra/probe-20261230.json 写入/回读。未开公开域名、未配置GitHub Actions或本地S3密钥。
- Supabase Storage：57个历史对象、148179765 bytes原位保留，分为 raw_daily_bars、full_market_ols、marginal_universe_value。仅元数据清点，全部 legacy_unverified，迁移前须核对SHA256、文件大小、行数、日期及读回。
- GitHub：代码、研究报告及目录快照，不作为新增大体量行情主库。初步索引Q/W预测归档与DPC/S报告；未穷尽全部分支、release及其他历史附件。

## SQL目录（已创建）
`research.dataset_registry`：dataset_id主键、存储定位、grain、频率、源、时区、复权、PIT状态、生命周期状态、覆盖与检查时间。30项：active 7，legacy 6，planned 17。计划项目不代表已采集。
`research.dataset_partitions`：dataset_id/version/object_key主键，backend/bucket/format、时间范围、行数、bytes/SHA256、验证状态与来源。verified必须有SHA256、bytes、verified_at。当前旧对象57，verified 0。
`research.external_observations`：dataset_id/series_id/observation_date/revision_id主键，value/unit/currency、observation_time、available_at、availability_basis、ingested_at、revised_at、source_uri/ref、payload。版本不可覆盖；更正新增revision。只有官方披露/真实观测的可用时点可以进入严格读取；不要用抓取日期冒充历史发布日。若不能证明历史版本，标记 unknown/estimated，探索与严格分开。
三表RLS开启，anon/authenticated无读权限；research schema未授予service_role USAGE，现有服务器Postgres连接用于目录读取；不为方便访问扩大research权限或公开R2。日后如需要独立读取角色，采用最小权限。Supabase advisor对无policy提示INFO，属私有关闭客户端访问的设计。

## 文件协议
R2对象：raw/{dataset_id}/year=YYYY/...、snapshots/{dataset_id}/version=.../...，分钟线按symbol/year或month分区。推荐Parquet+ZSTD；每个不可变版本有manifest，列出对象键、SHA256、bytes、行数、主键、时间区间、源、版本与转换代码commit；同名版本不覆盖。增量先staged，读回校验及行/键/数值对账后才verified。历史原件不得在迁移完成前删除。初始桶中的probe不是行情数据。
日频期货合约、外部指标等实际字段口径及频率由S2/S3确定；不复权OHLCV最终宜用专门宽表而不是强行使用标量观测表。全期权链先评估授权与容量，派生指标再进SQL。

## DataLoader
代码 data_infra/loader.py；测试 data_infra/test_loader.py（已提交，尚未在实际Python runner执行）。使用已有服务器环境变量 ETF_DAILY_BARS_DATABASE_URL（私密、具有research schema读权限）。Python依赖 psycopg2、pandas、pyarrow、boto3；使用现有项目锁定版本，未安装。
- catalog()/describe(dataset_id)：读实时SQL目录。
- read_hot(dataset_id,start,end,symbols,exploratory=True)：白名单原表，按日期、资产过滤；必须显式承认旧表PIT未认证。
- read_external_asof(dataset_id,start,end,decision_at,series)：指定带时区截止时点；仅active外部数据，按真实可用时间筛选及选版本；回测每个信号单独as-of，不可用最终日截止替代。现无外部观测。
- read_archive(dataset_id,version,start,end,symbols,exploratory=True)：仅verified分区、显式版本、下载后bytes/SHA256及可用行数校验；拒绝未知版本、未验证对象；不自动拼接冷热数据，不自动补缺。需R2_ENDPOINT_URL/R2_ACCESS_KEY_ID/R2_SECRET_ACCESS_KEY等环境变量；旧Supabase S3同理SUPABASE_S3_前缀。尚未实际Python/S3/Parquet集成测试。密钥不要写进Git。
- refresh_inventory.sql：手动刷新覆盖元数据（不自动改变status）；quality_checks.sql：只读质量诊断。覆盖检查并非交易所日历完整性或PIT认证。未建定时任务。
## 验收/实施顺序
INFRA-1 初步盘点完成，历史GitHub全量分支/release仍待核；INFRA-2 三表与30项目录完成；INFRA-3 R2桶及API探针完成；INFRA-4 读取器及测试代码已提交，runner集成待验；INFRA-5 SQL质量检查脚本已提交，全面PIT、交易日历/复权审计待做；INFRA-6 先选一个真实分钟线月分区做Parquet压缩、SHA256、原库对账和S3读回，成功后批量复制（不删原件）；INFRA-7 等凭据与端到端验收后再部署自动同步。旧实盘持续原样。
