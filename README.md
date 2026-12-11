# 浮瓷 · 儿童漂浮拼件回收槽沉降分层

槲湾科学馆的漂浮拼件台每天要把小教具按组回收入盒。纸单只数数量，浅区里找不到的件可能在深区，有时拿邻组同形件凑齐。本服务按有独立编号的拼件测深，用浅、深分层指导查找，再由管理员核对所有应回件和归槽。水深、拼件和试测数据均为离线合成。

| 模块 | 工作 |
|---|---|
| 回收槽和拼件组 | 固定水深、拼件组和独立编号。 |
| 水深记录 | 用已标定槽的历史测量估计两个沉降峰，把每个现场件标浅、深或中间复查。 |
| 浅区首网 | 结合窗边数到的浅区件数校准每件把握，在原测深单上给出首网件号与理由，并记录领网班组。 |
| 托盘盘点 | 比对件号及归槽，缺件或分错槽均留下未完成记录。 |
| 回收凭证 | 最新深度轮次里全件齐号、归槽正确后才能签发。 |

```sh
cp .env.example .env
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
```

网关 `http://127.0.0.1:18511`，直连 `19511`，数据库 `18011`。通过 `GET /openapi.json` 查接口。三类账号通过 `POST /auth/login` 获取 JWT，viewer、operator、admin 密码为 `viewer-hexin-demo`、`operator-hexin-demo`、`admin-hexin-demo`。viewer 查询，operator 送深度，admin 独立盘点和审计。

1. 08:50 找到 `SCI-TANK-40` 的 `FLOAT-GROUP-8`，清单应有六个编号。
2. 09:10 从 `science-tank82-round-a.csv` 记录五个测深点。
3. 09:20 工作进程拟合两种深度分布，管理员先盘点五件，确认缺件。
4. 09:40 找回第六件，在 37 cm 深处，提交新测深轮次，旧轮停止盘点。
5. 09:55 把一件浅区件错放深区时，返回错槽。
6. 10:10 托盘所有六件齐号且对应槽位正确，签发凭证。

回收槽读数除以槽深，浅、深三角分量支持区间分别为 0–0.72 和 0.28–1。EM 交替算样本归属及权重，对每个分量在支持内边界和实测候选点中最大化加权似然，更新众数。收敛后用归属概率 0.68 判定两侧，中间不确定点单列。至少要求 24 个历史样本，演示有种子 82 的 160 个。

送测深单时一并上报窗边数到的浅区件数和下节课急用件号：`POST /float-groups/{id}/rounds` 的 `window_count` 必填，`urgent_piece_id` 可选。原始逐件归属是各件独立判定，六件都在 0.68 附近时合计可到约 1.8 件，与窗边实数不符；因此用 Poisson-binomial 按窗边实数条件化：`depth_sightings.shallow_probability` 改为条件把握（同组之和恰等于 `window_count`），原始归属保留在 `raw_shallow_probability` 并继续用于 0.68 的 `zone` 判定，`drop_rounds.shallow_estimate` 记条件后合计。条件把握在深度上单调不增（越靠水面越高，同深并列）。映射后 `GET /depth-rounds/{id}` 返回 `first_net`（`piece_id`、`serial`、`reason_code`、`reason`）：取条件把握最高的一件，同深并列时优先急用件，浅区为空则不派网。`POST /depth-rounds/{id}/net-claims` 用 `claim_key` 领网：一组只有一次首网，先到先得，重复提交同一班组仅回放原派工（200），别班再领返回 409；`GET /depth-rounds/{id}` 的 `first_net_claim` 可查清哪个班领了网、下水找哪件。

接口为 `GET /float-groups`、`GET /float-groups/{id}`、`POST /float-groups/{id}/rounds`、`GET /depth-rounds/{id}`、`POST /depth-rounds/{id}/net-claims` 和 `POST /depth-rounds/{id}/tallies`。角色定义在 `core/access.py`、`migrations/001_core.sql` 和路由。水深区、托盘和轮次状态见 `domain/contracts.py`、`domain/depth_rounds.py`、`domain/trays.py`，以及 `migrations/020_depth_rounds.sql`、`030_tray_counts.sql`、`050_net_dispatch.sql`。五服务为 Nginx、FastAPI、NumPy worker、PostgreSQL、Redis。以 `.env.example` 配置，机外部署换独立凭据。用 `docker compose down -v --remove-orphans` 清理样本。MIT License。
