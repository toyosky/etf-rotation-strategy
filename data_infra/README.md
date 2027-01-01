# 统一数据基础设施 v1（2026-12-30）
状态（2027-01-01）：D2研究候选基础设施阶段完成，[验收报告](d2_completion_audit_20270101.json)。当前优先级为[S2资产专属外部数据建设与S3/S4信息验证](../research/dynamic_position_control/RESEARCH_MAINLINE_2027-01-01.md)，原油优先，随后白银、创业板。基础设施服务于独立外部信息，不重启DPC/Q/W或E/R。下文保留实施历史，旧状态不代表最新验收结果。生产策略不变。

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

## DATA-1 日线历史成交数据修复（2026-12-30）
源代码审计：automation/tencent_daily_sync.py 调用 westock-data-skillhub@1.0.5 腾讯HFQ，成交量手×100为股，成交额元；常规14自然日滚动，零量/零额允许入库且无条件覆盖。实际workflow 15:30/16:15每日、21:00工作日补救（旧docs仍写23:30）。同步19只（15核心及4额外），现有日线33737条。审计成交额<=0或NULL 5694条，成交量<=0或NULL 5678条，正量缺额16条；涉及9只，主要集中2018-06-05及以前，不能仅凭断点判断是腾讯源还是旧入库错误。核心15只17个日期并集缺口仍须核验停牌/源遗漏。
独立修复脚本 automation/repair_tencent_daily_liquidity.py 与单测 automation/test_repair_tencent_daily_liquidity.py，workflow Tencent Historical Liquidity Repair。分365自然日窗口取BFQ与HFQ，验证BFQ成交均价、HFQ既有OHLC及至少10条正常重叠数据95%量额一致；仅修复既有无效量额，保留已有正值/价格/日期，不插入缺口；每次更新与research.daily_liquidity_repair_log同一事务、并发旧值保护。未证实原源能补齐，不以价格乘成交量估计。首次push触发 apply，后续手动默认只审计。提交 1de1acb，首次run 52737715954（初查queued）。结果以实际日志与数据库重新统计为准；未改现有生产同步。待执行后评估腾讯缺口、备源、BFQ宽表/复权以及原同步零覆盖防护。

### DATA-1 2026-12-30 多轮修复阶段记录
首轮 52737715954 实际0条，虽然Action绿色但结果PARTIAL；探针 52738263362 发现Westock BFQ参数错误、早期HFQ量额为零，腾讯原始newfqkline可返回早期量额。原始字段[5]手×100、[8]万元×10000，经BFQ成交均价和历史重叠对账；每批320根，按实际最早日期向前推进。第二轮52738670164修复14条，HFQ价格尺度冲突；第三轮52739111918引入BFQ历史收盘参照、扩展正常重叠至365天，逐行远程事务过慢，取消并回滚未提交部分。第四轮52739829419采用500行批量条件更新与审计CTE，累计修复4612条、剩1082；原33737条OHLC及日期指纹23500097e4bdb1d372d741ac8e2e0b7b保持一致。双源交叉任务52740391301追加692条（黄金12、白银680），累计5304/5694=93.15%，剩390；东方财富成功返回白银和黄金后连续远端断开，不能据此断定原始数据不存在。最后一次仅缺失年份、限速请求的任务52740761575已启动，最终以数据库与任务日志验收。始终保留原OHLC及有效量额，审计表research.daily_liquidity_repair_log。未修改生产日线同步程序，未处理交易日缺口或完整BFQ宽表。
## 2027-01-01 最新交接
D2.1–D2.7及D2.3A已执行，候选数据冻结、DataLoader集成测试通过，R2全量归档因S3凭据缺失受阻；103条量额、权益时点及部分交易状态仍未认证。详见验收报告。下一步S2：清点原油外部数据和此前研究，补齐具备经济机制的独立数据，再做S3 PIT及S4信息增量检验。不得以数据修复本身作为恢复旧指标研究或调整正式策略的理由。
