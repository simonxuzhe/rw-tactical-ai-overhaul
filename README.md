# Rusted Warfare: Tactical AI Overhaul

面向 *Rusted Warfare*（v1.15+）的战术级 AI 增强 Mod。

本项目采用 **官方 INI 配置与逻辑触发器**（路线 A），基于原版 `.ini` 精确数值计算、社区主流 Meta 与实机观战反馈，通过行为微操、经济 ROI 优化、动态克制出兵与精准集火增强 AI 的实战压迫感。**零属性/资源作弊**——不改动任何原版单位的血量、价格、伤害、射速、移速、建造速度或产能。

## 已实现模块

### v0.1 核心战术框架
- [x] **残血撤退与机动维修拉扯**：高价值单位低血量打标 `tac_retreating` 脱离战场，依次寻找机动维修 → 防御阵地 → 基地核心避险，恢复后重返战斗；工程师主动响应抢修残血队友。
- [x] **高威胁目标集火 & 反核防御**：重火力集火实验单位/重炮；轰炸机斩首敌方核弹井与经济建筑；反核井在敌方有核弹时提高备弹上限并紧急补弹（AI 自身核弹井保持保守参数）。

### v0.2 动态克制出兵 & 精准点名
- [x] **破盾 / 防空 / 攻城精准点名**：新增 `tac_ai_focus_antishield`、`tac_ai_focus_antiair`、`tac_ai_focus_siege` 模板，让猛犸/特斯拉机甲专打护盾、防空力量专打重空军、火炮优先拆炮塔防线。
- [x] **动态出兵锁与显示名补齐**：基于 `builtFrom_*_isLocked` 与 `self.isControlledByAI()` 按战况切换克制兵种；补齐全部 49 个覆写单位的 `displayLocaleKey`；新增 MuMu ADB 打包推送与探测脚本。

### v0.3 数据驱动经济与单位 ROI 大修
- [x] **狠压前期废铁制造器（Fabricator）**：压至 `buildPriority: 0.005`（`noneInBase/Global: 0`、`maxGlobal: 3`），已造 T1 且富裕时优先升 T2 止损。
- [x] **修复 AA 光束炮艇加力停火 Bug**：改为**仅在 `tac_retreating` 残血逃跑时**开启 `afterBurn`。
- [x] **扶正 S 级主力 & 封杀低 ROI 陷阱**：解除对 `plasmaTank` 的误锁，纳入 `mechGun`（76.7 DPS/1k）与 `mechMissile`（59 DPS/1k AOE 防空）；资金 `< 25,000` 时锁定 `mechLaser`（8.0 DPS/1k）；`turret_aa_t1` 优先升 T2 → T3 而非盲升 Flak；`turret_t2_gun → T3` 与 `turret_t1_artillery → T2` 延后至 `credits >= 18,000`。

### v0.4 进攻节奏、空军集群解锁 & A/B 对照测试器
- [x] **解决开局不出兵/防速推**：下调前期矿机/炮塔/防空塔抢钱权重（让 AI 先有前排兵再稳步升矿机和补防）。
- [x] **解锁空军 & 导弹飞艇零碰撞集群**：彻底解除对 **导弹飞艇（`missileAirship`）** 的出兵锁，放宽轰炸机、重型拦截机与轻型炮艇的限制，发挥大规模空军无碰撞体积叠火优势。
- [x] **兵力集中 & 侵略性提升**：中阶前排单位取消残血撤退避免打成添油分散；收紧主力撤退线（地面 `< 35%`、空军 `< 38%`），扩大集火收敛范围至 `560~680`，并为重火力集火新增 `tacFocusEcoPush` 主动推经济节点。
- [x] **公平 A/B 对照测试器（`scripts/build-ab-bench.ps1`）**：一键生成独立对照包 `dist/rw-tactical-ai-ab-bench.rwmod`，剥离全局静态 `[ai]` 权重，并把全部动态战术逻辑与出兵锁严格限定到 **`teamId == 1`**（其他 AI 走 100% 纯原版逻辑），开局弹出 `[A/B Bench] Tactical AI ACTIVE on TeamId=1` 横幅确认。

### v0.5 基地高密度工业区扩张 & 矿机升阶门槛修复
- [x] **工程师自动密铺多厂工业区（`tac_ai_expand_density.template`）**：战斗工程师与机械师在空闲、安全且资金充裕时，主动在基地空地补建多座 **空军厂（`airFactory`）、T2 机械厂（`mechFactoryT2`）、修理湾（`repairBay`）、激光防御（`laserDefence`）与实验厂（`experimentalLandFactory`）**，打破原版单工厂排队产能瓶颈；全部由 `self.isControlledByAI()` 门控，A/B 对照包同样精准隔离到 `teamId == 1`。
- [x] **提高机械厂静态上限**：正式版 `mechFactory` 提升至 `maxEachBase: 3`、`maxGlobal: 8`、`buildPriority: 0.16`，并新增 `mech_factory_t2.ini`（标签 `tac_prod_factory`）。
- [x] **修复矿机高优升阶门槛过高问题**：针对 Hard AI 收入卡死在 `+$54` 的实测现象，将 T1→T2 门槛降至 `>= 1500`、T2→T3 降至 `>= 4200`、安全矿点 T3→超频降至 `>= 8500`。

### v0.6 防空塔爆铺修复、四级收尾清场 & 40 局无头多图寻优
- [x] **堵死防空塔与炮塔无限升级循环**：给 `turret_aa_t2`、`turret_aa_t3` 与 `turret_aa_flak` 统一加上 `tac_aa_t2_plus` 标签；在 `turret_aa_t1` 的 T2 与 Flak 升级触发器中增加区域/全局上限门控，同时给 `turret_t1`、`turret_t1_lightning` 加上 `tac_turret_line` 区域上限。实测 `tac_antiAirTurretT2` 从 **328 座降至 0 座**（早期极端爆铺被彻底遏制）。
- [x] **四级收尾清场模板（`tac_ai_finish_sweep.template`）**：挂载到全部 25 个战斗单位（`tac_combat` 标签），闲置集结达阈值或敌方残部稀疏时，按 `tac_base_anchor` → `tac_prod_factory` → `tac_defense_anchor` → `tac_combat` 链式 `attackMove` 主动清场。
- [x] **无头多图参数寻优（`bench/` 扩展至 18 项参数）**：新增 `sweep_min_army`、`sweep_enemy_low`，完成 4 路并行、10 组候选 × 4 局 = **40 局**（`[p4]Desert (4p).tmx` + `[p4]Lava Vortex (4p).tmx`，`speed=20`，`max_wall=120s`）零报错进化寻优：
  - `gen0_baseline`：`score=0.6247`
  - `gen3_c2`（已保存至 `bench/best_params.json` 并回写 `mod/`）：`score=0.6592`（4 局中 3 局碾压：`558v13`、`670v23`、`1087v1`）
  - 独立复测 `v06_tuned_confirm`：`score=0.5046`（2 碾压胜 `466v16`/`1152v1` + 2 碾压负 `18v881`/`13v341`）。复测显示 AI 对局在前期团战后滚雪球方差极大，后续正式大批量寻优建议使用 `--repeats 2~3` 压低单样本噪声；同时还观察到后期 `tac_fabricatorT3` 爆铺与纯建筑化现象，适合作为 v0.7 优化重点。

### v0.7 抗不可能 AI：制造器/T3 防空硬上限 & 空军矿机斩首
- [x] **制造器与 T3 防空硬上限**：
  - `fabricatorT1→T2`（`tac_fab_t2_plus > 3` 禁用）、`fabricatorT2→T3`（`tac_fab_t3 > 3` 禁用）。
  - `turret_aa_t2→T3`（`action_1_ai_isDisabled` 在 `tac_aa_t3 > 6` 时禁用）；同步升级 `bench/render_mod.py` 与 `scripts/build-ab-bench.ps1` 支持 `action_\d+_ai_is(HighPriority|Disabled)` 的 `teamId()` 精准隔离。
- [x] **空军矿机斩首模板（`tac_ai_air_snipe.template`）**：挂载到 `missile_airship`、`bomber`、`light_gunship`；`tac_hv_air > 3` 成型后主动 `attackMove` 优先斩首敌方 `tac_hv_eco` → `tac_base_anchor`。
- [x] **原版 `AI - Impossible`（3.75× 收入倍率）同场对照（4 路并行，2 图 × 互换阵营，零报错）**：
  | 版本 | 地图汇总评分 (`score`) | 关键对局比分 | T3 防空 / Flak / T3 制造器数量（Tactical 胜方） |
  | --- | --- | --- | --- |
  | v0.6 | `0.5263` | 2 优势（`1191v3`、`793v7`）+ 2 劣势（`10v844`、`171v1154`） | 未限高（T3 防空高达 `198`、Flak `191`、T3 制造器 `157`） |
  | **v0.7** | **`0.6126`（+0.0863）** | **3 优势（`1216v8`、`625v390`、`779v1`）+ 1 劣势（`15v885`）** | **大幅压制**：T3 防空 `8~9`、Flak `1~9`、T3 制造器 `4~14`（同场原版 Impossible 仍造 `145` T3 防空 / `151` Flak / `46` T3 制造器） |
- **平台限制与下一步**：PC 无头 RPC 目前仅支持房间全局难度设置，尚无法通过 RPC 单独把两槽位设为 `Medium (1.0x)` vs `Impossible (3.75x)`（实测强改 `.rwsave` 并重载会被默认难度覆盖且暂停），因此 `普通 Tactical AI vs 不可能 Vanilla AI` 需在游戏内联机/沙盒房间配合 `scripts/build-ab-bench.ps1` 手动设为槽位 2 `Medium` vs 槽位 3 `Impossible` 实测；另外存档显示大后期原版 Java AI 仍会跳过 T1 直接建造 `fabricatorT2`（达 `136~157` 座），适合作为 v0.8 通过 `builtFrom_*_isLocked` 彻底封顶的目标。

### v0.8 基准直测 `1.0× vs 3.75×`（不可能级倍率）与早期破局寻优
- [x] **基准专属 `--vanilla-eco-mult`（仅注入临时测试包、零污染正式版 `mod/`）**：按原版真实矿机速率（T1=8、T2=12、T3=20 / 0.667s）以 2s 整周期精准补差（如 `3.75×` 时敌方活矿机分别 `+66 / +99 / +165`），摧毁敌方矿机即归零，与原版 `AI - Impossible` 倍率机制一致。
- [x] **v0.8 零作弊强化**：制造器升级上限收紧至 `tac_fab_t2_plus > 1` / `tac_fab_t3 > 1`；空军矿机斩首提前至 `tac_hv_air > 1`；地面主力 VIP 撤退保护线提高至 `0.42`；早期空军厂/修理湾/激光防线降门槛提速；直面 `3.75×` 完成 2 代 28 局寻优并回写 `gen1_c2`（`ext_t2_credits: 1400→800` 秒升 T2 矿机、`ext_oc_credits: 8000→7535`、`expand_laserdef_credits: 1800→2138`、`focus_range_eco: 560→464`）。
- [x] **诚实基准战绩（4 路并行，`Desert` + `Lava Vortex`，`speed=20`，`max_wall=120s`，零报错）**：
  | 对照场景 | 版本 | `score` | 结论与关键现象 |
  | --- | --- | --- | --- |
  | `1.0× vs 3.75×`（Impossible 倍率） | v0.7 | `0.2038` | 0/4，全部被经济碾压（`3v1389`、`10v1372`、`10v780`、`12v749`） |
  | `1.0× vs 3.75×`（Impossible 倍率） | v0.8（基线 / `gen1_c2`） | `0.2051` / `0.2075` | 0/4，秒升 T2 矿机将 `Desert` 敌方结余从 `$4.7M` 压至 `$30k~$40k`，但仍远未击穿 3.75× |
  | `1.0× vs 2.1×`（Very Hard 倍率） | v0.8（`gen1_c2`） | `0.2081` | 0/4（`10v517`、`17v548`、`13v1254`、`3v1210`） |
  | `3.75× vs 3.75×`（同倍率对比） | v0.7 | **`0.6126`** | 3 优势 / 1 劣势，明显优于原版 `AI - Impossible` |
- **为什么纯 INI 在 `1.0×` 下目前还打不过 `2.1× / 3.75×`**：*Rusted Warfare* 路线 A 无法接管底层 Java AI 的生产队列分配、编队协同与拉扯寻路，仅靠微操触发器和矿机/防御权重很难在 120s 内抹平 2.1×~3.75× 的硬产能差距。**下一步 v0.9 破局路线**：（1）在 `builtFrom_*_isLocked` 层面彻底封死直造 `fabricatorT1`/`T2` 与低性价比地面兵种；（2）为 `landFactory` 写出更激进的前期速推/防速推兵种切换；（3）探索**路线 B**（或玩家级微操/编队策略，先验证 `1.0× vs 1.25×`、`1.0× vs 1.5×` 的真实击穿线再逐级爬升）。

### v0.9 根治制造器直造爆铺、低 ROI 散兵封锁 & 强制集结一波流
- [x] **彻底堵死废铁制造器爆铺**：修复 `fabricator_t1.ini` 的 `ai_isHighPriority` 覆盖 `ai_isDisabled` 漏洞（追加 `tac_fab_t2_plus < 2`）；在 `combat_engineer.ini` 的 `[canBuild_7]` 增加 `isLocked` 锁死已有 2 座 T2+ 制造器时的直造行为。实测 `tac_fabricatorT2` 从 **`136~157` 座骤降至 `1~2` 座**，`tac_fabricatorT3` 压至 `2~4` 座。
- [x] **低 ROI 散兵封锁（零属性改动）**：新增 `scout.ini`、`helicopter.ini`、`interceptor.ini`（补齐 `helicopter_blades.png` 等全部 `CORE:` 贴图），将前期后产能引导至主力与导弹飞艇集群。
- [x] **强制集结一波流（`tac_ai_wave_rally.template`）**：挂载到 18 个核心进攻单位，避免散兵添油送人头；`bench/` 扩展至 **19 项可调参数**（新增 `rally_cluster_min`）。
- [x] **精确 `1.0×` 击穿曲线（4 路并行，`Desert` + `Lava Vortex`，`speed=20`，`max_wall=120s`，零报错）**：
  | 对照场景 | 综合评分 (`score`) | 关键战绩与说明 |
  | --- | --- | --- |
  | `1.0× vs 1.00×` | **`0.5530`** | `Lava Vortex 394v73`、`Desert 342v15`、`248v268`、`18v333` |
  | `1.0× vs 1.25×`（单轮初测） | **`0.5541`** | `Lava Vortex 642v27`、`Desert 340v9`、`222v326`、`6v395` |
  | `1.0× vs 1.25×`（2 代 28 局寻优） | `0.3594 →` **`0.4894`** | `gen2_c0`（已回写 `mod/`）在 `Desert` **2/2 横扫 `1.25×`**（`286v23`、`299v10`，均 `ext=6v0`）；但 20 矿大后期图 `Lava Vortex` 仍被 1.25× 复利压制 |
  | `1.0× vs 1.50×`（Hard 等效） | `0.2120` | 0/4，明确跌落点在 **`1.25× ~ 1.50×`** 之间 |
- **关键寻优发现（`gen2_c0`）**：`ext_t2_credits: 1400→2292`（先出兵防速推再升 T2）、`ext_t3_credits: 4000→3542`、`ext_oc_credits: 8000→7277`（一旦站稳加速 T3/超频）、`expand_max_prod_factories: 3→4`、`retreat_air_hp: 0.42→0.49`、`focus_range_heavy: 617→691`、`sweep_min_army: 12→10`。

### v1.0 / v1.0.1 零闲置 `produceUnits:` S 级机甲爆兵引擎（零作弊）
- [x] **底层机制验证（`game-lib.jar` / `ag.class`）**：确认 `builtFrom_*_isLocked` 无法锁定旧式硬编码工厂（`landFactory`/`airFactory`/`commandCenter`），但自定义 INI 工厂（`mechFactory`/`mechFactoryT2`）原生支持 `alsoQueueAction` + `produceUnits:`。
- [x] **零闲置机甲爆兵模板（严格原版造价与 `buildSpeed`）**：新增 `tac_ai_mech_macro_t1.template`（`mechGun`/`mechMissile`）与 `tac_ai_mech_macro_t2.template`（新增 `mechArtillery`/`mechLightning`/`mechHeavyMissile`），v1.0.1 加入**经济保护储备线**（`tac_hv_eco > 1` 且 `credits >= 2400~9500`）与**遇袭紧急防卫旁路**（`650` 内有敌且 `credits >= 700/1050` 即出兵）；并在 `scout.ini`/`helicopter.ini`/`interceptor.ini` 追加 `[ai]` `maxGlobal` 压制。
- [x] **诚实基准对照（4 路并行，`Desert` + `Lava Vortex`，`speed=20`，`max_wall=120s`，零报错）**：
  | 版本 / 场景 | 综合评分 (`score`) | 关键实测数据 |
  | --- | --- | --- |
  | v0.9（`gen2_c0`）`1.0× vs 1.25×` | **`0.4894`** | `Desert` **2/2 横扫 `1.25×`**（`286v23`、`299v10`） |
  | v1.0（无储备保护）`1.0× vs 1.25×` | `0.2165` | `produceUnits:` 正常加载，但低门槛（`$700/$1050`）抽干资金饿死 T2 矿机 |
  | **v1.0.1（储备保护+急防）`1.0× vs 1.25×`** | **`0.3525`** | `Desert T2 vs T1` 实机暴出 **`234 mechGun + 246 mechMissile`（480 台主力机甲）** 打出 **`540v31`**（`ext=6v0`、`fit=0.779`）！但其余 3 局未稳住前期节奏 |
  | v1.0.1 `1.0× vs 1.50×`（Hard 等效） | `0.2092` | 0/4（`11v498`、`17v423`、`9v1078`、`6v951`） |
- **v1.1 明确下一步**：存档显示优势局中 `mechFactory` 无上限升级到了 **`59` 座 `tac_mechFactoryT2`**；下一版应（1）给 `mech_factory.ini` 的 `[action_upgrade]` 加上 `tac_mechfac_t2` 数量上限，（2）把 `produceUnits:` 储备线再抬高并与 `ext_t2_credits` 对齐，并让 `tac_ai_mech_macro_t2` 在 `credits >= 15000` 时优先爆 `mechLightning` / `mechHeavyMissile` 而非 `mechGun`，（3）在 `1.25×` 做 `--repeats 2` 低方差寻优，力求稳定全图通吃 `1.25×` 并再次冲击 `1.50×` Hard。

### v1.1 封顶 T2 机甲厂、分层后期爆兵 & 40 局低方差 `1.25×` 寻优
- [x] **精准封顶 `mechFactoryT2`**：给 `mech_factory_t2.ini` 加 `tac_mechfac_t2` 标签，并在 `mech_factory.ini` 限制 `> 3` 座后禁用升级。实测从 **`59` 座精确压至 `4` 座**（同场原版仍升 `14~16` 座）。
- [x] **分层后期爆兵**：`tac_ai_mech_macro_t2.template` 在 `credits >= 11000` 后停排低价 `mechGun`/`mechMissile`/`mechArtillery`，全额转向 `mechLightning` + `mechHeavyMissile`。实测优势局兵种结构：`tac_mechMissile` **`365~391`**、`tac_mechGun` **`85~92`**、`tac_mechLightning` **`8`**、`tac_mechHeavyMissile` **`4~8`**。
- [x] **寻优平台扩至 20 项参数（新增 `mech_macro_reserve`）**，并完成 `--repeats 2` 低方差 **40 局 `1.0× vs 1.25×` 进化寻优**（4 路并行，`Desert` + `Lava Vortex`，零报错）：
  | 版本 / 场景 | 局数 | 综合评分 (`score`) | 实测结论 |
  | --- | --- | --- | --- |
  | v1.0.1 `1.0× vs 1.25×` | 4 | `0.3525` | 1/4 优势（未封顶 `mechFactoryT2`） |
  | v1.1 基线 `1.0× vs 1.25×` | 8 | `0.4135` | 3/8 优势（较 v1.0.1 +0.0610） |
  | **v1.1 `gen1_c0` `1.0× vs 1.25×`（已回写 `mod/`）** | **8** | **`0.4985`** | **4/8 碾压（`822v36`、`646v23`、`627v24`、`829v41`，含 2 局 `Lava Vortex 20v0`）** |
  | v1.1 `gen1_c0` `1.0× vs 1.50×`（Hard 等效） | 4 | `0.2118` | 0/4（`13v764`、`24v330`、`2v1056`、`13v494`） |
- **关键寻优参数（`gen1_c0`）**：`expand_airfac_credits: 1881→1699`、`expand_max_prod_factories: 4→3`、`retreat_land_hp: 0.42→0.50`（半血即撤保主力吃维修球）、`retreat_air_hp: 0.49→0.44`、`focus_range_eco: 639→774`、`sweep_min_army: 10→7`、`rally_cluster_min: 6→7`、`mech_macro_reserve` 稳定在 `2600`。

### v1.2 前期 T1 坦克集火 & 火炮风筝拉扯（`Impossible` 胜率 75%，首次打穿 `1.50×` Hard！）
- [x] **新增 T1 核心微操覆写（零属性改动）**：
  - `tank.ini` + `tac_ai_focus_early.template`：前期集火优先切敌方火炮与矿机。
  - `artillery.ini` + `tac_ai_arty_kite.template`：**190 码内有敌立即后撤放风筝**，安全时点射炮塔与矿机。
- [x] **修复开局抢矿与机甲启动节奏**：`tac_ai_wave_rally.template` 延后至 `tac_hv_eco > 1` 才触发（不再把开局兵拽回基地送中矿）；地面撤退线调回 `0.38`；机甲零闲置爆兵提前至 **1 座 T2 矿机** 启动。
- [x] **真实战绩大跃升（4 路并行，`Desert` + `Lava Vortex`，`speed=20`，`max_wall=120s`，零报错）**：
  | 对照场景 | v1.1 | **v1.2** | 关键数据 |
  | --- | --- | --- | --- |
  | `Impossible vs Impossible`（8 局） | `4/8`（50%），`0.5067` | **`6/8`（75%！），`0.6687`（+0.1620）** | `Desert` 从 `1/4 →` **`3/4`**（`738v29`/`808v21`/`761v27`）；`Lava Vortex` **`3/4`**（`1170v22`/`1074v19`/`941v110`） |
  | `1.0× vs 1.50×`（Hard 等效） | `0/4`，`0.2118` | **`0.3513` → 寻优 `gen2_c2` `0.3544`** | 28 局寻优中在 `Desert` **4 次击败 `1.50×` Hard**（`632v23`、`669v32`、`224v23`、`686v25`，均 `ext=6v0`！） |
- **v1.2 `gen2_c2` 回写参数**：`expand_airfac_credits: 1699→1200`（触底！空军厂越快越好）、`mech_macro_reserve: 2000→1600`（触底！机甲爆兵越早越好）、`ext_t2_credits: 1600→1472`、`expand_max_prod_factories: 3→4`、`retreat_air_hp: 0.44→0.48`、`focus_range_eco: 774→788`、`focus_range_antishield: 546→656`、`sweep_min_army: 7→6`。

### v1.3.1 放弃废铁悬浮坦克、重炮/机甲火炮风筝拉扯 & 8 局消融验证
- [x] **实机确认 `hoverTank` 确为低效单位**：不投入任何资源强化悬浮坦克，将风筝拉扯模板 `tac_ai_arty_kite.template` 扩展至 `heavy_artillery.ini` 与 `mech_artillery.ini`，并在 `bench/params.py` 将 `expand_airfac_credits` 与 `mech_macro_reserve` 下界放宽至 `1000`。
- [x] **8 局消融排雷**：v1.3 初版同时给 `mechMissile`/`mechGun` 挂 `tac_ai_focus_early`、添加中期 `$5000 mechEngineer` 队列及 `$1400` 扩建 T1 机甲厂，导致 `1.0× vs 1.50×` 暴跌至 `0.2090`（`0/8`）；v1.3.1 果断回退这 3 项副作用，仅保留重炮/机甲火炮风筝与更宽寻优边界。
- [x] **双 8 局低方差实测（4 路并行，`Desert` + `Lava Vortex`，`speed=20`，`max_wall=120s`，零报错）**：
  | 对照场景 | 局数 | 综合评分 (`score`) | 实测战绩 |
  | --- | --- | --- | --- |
  | `Impossible vs Impossible` | 8 | **`0.6430`** | **`6/8`（75%！）** — `Desert` **`3/4`**（`788v22`/`797v25`/`774v23`），`Lava Vortex` **`3/4`**（`1205v8`/`1229v34`/`1063v42`） |
  | `1.0× vs 1.50×`（Hard 等效，v1.3 初版） | 8 | `0.2090` | `0/8`（消融证实 `focus_early` 顶掉防空集火 + `$5000` 维修官抽干主力资金） |
  | **`1.0× vs 1.50×`（Hard 等效，v1.3.1）** | **8** | **`0.3347`** | **`Desert` `2/4`（50%！）**（`669v30` `ext=6v0`、`198v61` `ext=5v1`）；`Lava Vortex` `0/4` |

> 所有自动战术触发器（`[hiddenAction_*]`）与工厂出兵锁定（`builtFrom_*_isLocked`）均已使用 `self.isControlledByAI()` 门控，**不会接管或锁定人类玩家的单位**。

## 如何跑「友方战术 AI vs 敌方纯原版 AI」公平对照测试

1. **生成并推送对照包**（默认锁定 `teamId = 1`，对应房间**第 2 个玩家槽位**）：
   ```powershell
   .\scripts\build-ab-bench.ps1 -TacticalTeamId 1 -PushToMuMu
   ```
2. **在游戏 Mods 菜单切换**：禁用主 Mod `Tactical AI Overhaul`，改为启用 **`Tactical AI Overhaul [A/B Bench - Team1 vs Vanilla]`** 并保存（两者不要同时开）。
3. **开对称地图观战**（如 `Two_cold_sides` / `Small_Island` / `Crossing`）：
   - 槽位 1（`teamId=0`，Team A）：Player（观战或挂机）
   - 槽位 2（`teamId=1`，Team A）：**AI - Medium（战术 AI）**
   - 槽位 3（`teamId=2`，Team B）：**AI - Medium（纯原版 AI）**
   开局屏幕弹出 `[A/B Bench] Tactical AI ACTIVE on TeamId=1 (Other AI = Pure Vanilla)` 即表示隔离生效！

## 无头真引擎自动化 A/B 批量评测 & 参数寻优（`bench/`）

无需手动开窗口观战，也不接管鼠标键盘——直接驱动 PC 版 *Rusted Warfare* v1.15 内置无头模式（`-nodisplay -nosound -nomusic -nologfile -debug <port>:127.0.0.1`），通过 TCP ScriptEngine RPC 自动开启对称 2-AI 观战对局（Slot 0 观战，Slot 1/2 交换阵营跑公平 A/B 对照），并隔离到独立的 `bench/.workers/w{id}` 目录运行，**不污染游戏本体 `preferences.ini`**。

> 注：2 人图 Slot 2 无初始基地，因此默认使用 4 人对称图（`[p4]Desert (4p).tmx`、`[p4]Lava Vortex (4p).tmx`），开局验证双 AI 均存活且正确加载 A/B 隔离包。

```powershell
# 1. 对当前参数跑一次对称 A/B 批量评测（每张图自动互换 TeamId=1 与 TeamId=2）
python -m bench.eval_runner --maps "[p4]Desert (4p).tmx" "[p4]Lava Vortex (4p).tmx" --workers 2 --speed 20 --max-wall 180

# 2. 启动进化搜索自动寻优（第 0 代跑基线，之后每代变异并自动保存最优到 bench/best_params.json）
python -m bench.optimize --generations 5 --pop-size 4 --workers 2 --speed 20 --max-wall 180

# 3. 支持断点续跑
python -m bench.optimize --resume --generations 5

# 4. 将最优参数一键回写到正式版 mod/ 并自动做静态校验
python -m bench.apply_params bench/best_params.json
```

可调参数定义在 `bench/params.py`（共 16 项零作弊参数）：矿机升阶门槛（T2/T3/超频）、基地工业区密铺门槛（空军厂/T2 机械厂/修理湾/激光防线/实验厂/工厂上限）、主力残血撤退与恢复比例（地面/空军），以及集火探测距离（重火力/经济/防空/破盾，硬上限 `<= 1000`）。

## 目录结构

```text
rw-tactical-ai-overhaul/
├── mod/                        # 实际供 Rusted Warfare 加载的 Mod 目录（与仓库元数据隔离）
│   ├── mod-info.txt            # Mod 元信息
│   ├── templates/              # 共享战术 AI 模板（8 个 .template）
│   └── units/                  # 通过 copyFrom: CORE:... 继承并覆写原版单位（50 个 .ini）
│       ├── combat/             # 高价值主力、克制链、空军与海军微操
│       ├── defense/            # 全系炮塔、防空炮、核/反核井
│       ├── economy/            # 矿机（含加固 T3）、制造器、机甲工厂
│       └── support/            # 机动维修工程单位
├── bench/                      # 无头真引擎 A/B 评测与进化寻优平台
│   ├── params.py               # 16 项零作弊参数定义与变异算子
│   ├── render_mod.py           # 参数注入、公平 A/B 隔离与静态校验
│   ├── rw_headless.py          # 隔离工作目录与 TCP RPC 无头对局驱动
│   ├── eval_runner.py          # 对称并行批量评测器
│   ├── optimize.py             # 进化搜索参数寻优器
│   └── apply_params.py         # 最优参数一键回写正式版 mod/
├── scripts/
│   ├── pack-and-push-mumu.ps1  # 打包正式版 .rwmod 并推送到 MuMu 下载目录与游戏 Mod 目录
│   ├── build-ab-bench.ps1      # 生成公平 A/B 对照测试包（指定 teamId 启用战术 AI）
│   └── mumu-ai-probe.ps1       # MuMu 自动化日志采样脚本
├── .gitignore
├── LICENSE
└── README.md
```

## 开源协议与免责声明

- 本仓库采用的 **MIT License** 仅适用于仓库内的原创配置文件、脚本与文档。
- 本项目为非官方粉丝 Mod，与 **Corroding Games** 无任何隶属或合作关系。
- 仓库不包含 *Rusted Warfare* 游戏本体代码、原版贴图、音效或其他受版权保护的原版资产（单位覆写通过引擎原生 `CORE:` 路径引用）。
