# Rusted Warfare: Tactical AI Overhaul

面向 *Rusted Warfare*（v1.15+）的战术级 AI 增强 Mod。

本项目采用 **官方 INI 配置与逻辑触发器**（路线 A），基于原版 `.ini` 精确数值计算与社区主流 Meta，通过行为微操、经济 ROI 优化、动态克制出兵与精准集火增强 AI 的实战压迫感。**零属性/资源作弊**——不改动任何原版单位的血量、价格、伤害、射速、移速、建造速度或产能。

## 已实现模块

### v0.1 核心战术框架
- [x] **残血撤退与机动维修拉扯**：地面单位 <45% HP、空军 <50% HP 打标 `tac_retreating` 脱离战场，依次寻找己方机动维修 → 防御阵地 → 基地核心避险，恢复至 85% 后重返战斗；工程师主动响应抢修附近残血队友。
- [x] **高威胁目标集火 & 反核防御**：重火力优先集火实验单位/重炮；轰炸机优先斩首敌方核弹井与经济建筑；反核井在敌方有核弹时提高备弹上限并紧急补弹（AI 自身核弹井保持原版保守参数）。

### v0.2 动态克制出兵 & 精准点名
- [x] **破盾 / 防空 / 攻城精准点名**：新增 `tac_ai_focus_antishield`、`tac_ai_focus_antiair`、`tac_ai_focus_siege` 模板，让猛犸/特斯拉机甲专打护盾、防空力量专打重空军、火炮优先拆炮塔防线。
- [x] **动态出兵锁与显示名补齐**：基于 `builtFrom_*_isLocked` 与 `self.isControlledByAI()` 按战况切换克制兵种；补齐全部覆写单位的 `displayLocaleKey`；新增 MuMu ADB 打包推送与探测脚本。

### v0.3 数据驱动经济与单位 ROI 大修
- [x] **狠压前期废铁制造器（Fabricator）**：原版 `fabricatorT1` 每 +1 产能成本高达 `1,100 $/cr`（733s 回本且带友伤自爆），现压至 `buildPriority: 0.005`（`noneInBase/Global: 0`、`maxGlobal: 3`）；一旦存在 T1 制造器且经济允许则优先升 T2（增量 `880 $/cr`），T2→T3 降至 `0.25`；同步强化 T1/T2 矿机（`87.5 / 350 $/cr`）建造与升级权重。
- [x] **修复 AA 光束炮艇加力停火 Bug**：原版加力状态会因 `energyUsage: 99` 完全停火，现改为**仅在 `tac_retreating` 残血逃跑时**才允许开启 `afterBurn`。
- [x] **解除对 S 级 `plasmaTank` 的误锁，纳入 `mechGun` / `mechMissile`**：不再因对手有护盾就禁用自家最强 T2 正面主力；仅当对手成群出现闪电破盾单位（`tac_anti_shield > 3`）时才控量。纳入 `mechGun`（76.7 DPS/1k）与 `mechMissile`（59 DPS/1k AOE 防空）。
- [x] **封杀低 ROI 陷阱单位（仅对 AI 生效）**：资金 `< 25,000` 时锁定 `missileAirship`（3.7 DPS/1k）与 `mechLaser`（8.0 DPS/1k）；敌方防空塔 `> 3` 时停止送轰炸机；`turret_t2_gun → T3`（增量仅 4.8 DPS/1k）与 `turret_t1_artillery → T2` 改为富裕（`>= 18,000`）后再升。
- [x] **防空升级路线纠偏**：`turret_aa_t1` 优先升黄金甜点 **T2（57.1 DPS/1k, r=320）→ T3（342.9 DPS, r=400）**，敌方出现重空军时禁用盲目升 `Flak`（13 DPS/1k, r=200）。

> 所有自动战术触发器（`[hiddenAction_*]`）与工厂出兵锁定（`builtFrom_*_isLocked`）均已使用 `self.isControlledByAI()` 门控，**不会接管或锁定人类玩家的单位**。

## 标签体系（Tag Taxonomy）

| 标签 | 含义 |
| --- | --- |
| `tac_repair_mobile` | 己方机动维修单位（战斗工程师、机甲工程师、实验蜘蛛） |
| `tac_defense_anchor` | 己方防御节点（全系炮塔、防空炮系、反核井） |
| `tac_base_anchor` | 己方基地/经济/生产节点（矿机、制造器、机甲工厂、核/反核井） |
| `tac_retreating` | 动态状态标签：AI 单位正在残血撤退维修 |
| `tac_hv_experimental` | 高威胁实验/主力单位 |
| `tac_hv_artillery` | 高威胁远程攻城单位（含炮兵塔） |
| `tac_hv_nuke` | 战略核弹发射井 |
| `tac_hv_eco` | 高价值经济建筑（T2/T3/加固矿机与各级制造器） |
| `tac_hv_air` | 高威胁空军单位（轰炸机、防空光束炮艇、导弹飞艇、火蜂） |
| `tac_shielded` | 带护盾单位（等离子/导弹坦克、重机枪/重导弹/碉堡机甲、重型拦截机、防空战舰、高射炮、加固 T3 矿机） |
| `tac_anti_shield` | 破盾闪电主力（猛犸坦克、特斯拉机甲） |
| `tac_anti_air_unit` | 机动防空单位（防空光束炮艇、重型拦截机、防空战舰、导弹坦克、重导弹机甲、防空机甲） |
| `tac_aa_turret` | 静态防空炮塔（T1/T2/T3 防空炮） |
| `tac_turret_line` | 静态防御炮塔防线 |
| `tac_core_t1` | 高性价比 T1 核心地面主力（基础机甲） |

## 目录结构

```text
rw-tactical-ai-overhaul/
├── mod/                        # 实际供 Rusted Warfare 加载的 Mod 目录（与仓库元数据隔离）
│   ├── mod-info.txt            # Mod 元信息
│   ├── templates/              # 共享战术 AI 模板（7 个 .template）
│   └── units/                  # 通过 copyFrom: CORE:... 继承并覆写原版单位（49 个 .ini）
│       ├── combat/             # 高价值主力、克制链、空军与海军微操
│       ├── defense/            # 全系炮塔、防空炮、核/反核井
│       ├── economy/            # 矿机（含加固 T3）、制造器、机甲工厂
│       └── support/            # 机动维修工程单位
├── scripts/
│   ├── pack-and-push-mumu.ps1  # 打包 .rwmod 并推送到 MuMu 下载目录与游戏 Mod 目录
│   └── mumu-ai-probe.ps1       # MuMu 自动化日志采样脚本
├── .gitignore
├── LICENSE
└── README.md
```

## 安装与本地测试

### 普通玩家安装

将本仓库中的 `mod/` 目录内容复制到 `<Rusted Warfare>/mods/units/rw-tactical-ai-overhaul/`（或将打包的 `.rwmod` 放入 `mods/units/` / 安卓端导入），启动游戏在 `Mods` 菜单勾选 **Tactical AI Overhaul** 即可。

### 开发者热加载

- **PC Steam（NTFS 联接）**：
  ```powershell
  cmd /c mklink /J "D:\steam\steamapps\common\Rusted Warfare\mods\units\rw-tactical-ai-overhaul" "f:\Projects\rw-tactical-ai-overhaul\mod"
  ```
- **MuMu 安卓模拟器（ADB 自动打包推送）**：
  ```powershell
  .\scripts\pack-and-push-mumu.ps1
  ```

## 开源协议与免责声明

- 本仓库采用的 **MIT License** 仅适用于仓库内的原创配置文件、脚本与文档。
- 本项目为非官方粉丝 Mod，与 **Corroding Games** 无任何隶属或合作关系。
- 仓库不包含 *Rusted Warfare* 游戏本体代码、原版贴图、音效或其他受版权保护的原版资产（单位覆写通过引擎原生 `CORE:` 路径引用）。
