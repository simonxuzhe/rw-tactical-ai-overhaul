# Rusted Warfare: Tactical AI Overhaul

面向 *Rusted Warfare*（v1.15+）的战术级 AI 增强 Mod。

本项目采用 **官方 INI 配置与逻辑触发器**（路线 A），通过行为微操、动态克制出兵、精准集火与经济/防御策略权重增强 AI 的实战压迫感。**零属性/资源作弊**——不改动任何原版单位的血量、价格、伤害、射速、移速、建造速度或产能。

## 已实现模块

### v0.1 核心战术框架
- [x] **残血撤退与机动维修拉扯**：
  - 高价值地面单位在血量低于 **45%** 时打标 `tac_retreating` 脱离战场，按 **机动维修 → 防御阵地 → 基地核心** 逐级避险；恢复至 **85%** 后解除标记重返战斗。
  - 空军单位在血量低于 **50%** 时触发远程撤退；同时为防空光束炮艇解锁了原版被禁用的 AI 加力（`afterBurn`）逃生/追击逻辑。
  - 战斗工程师、机甲工程师自动响应附近 `tac_retreating` 残血队友并主动上前维修。
- [x] **更聪明的建造与升级节奏**：
  - 提高矿机（T1/T2/T3）、物质制造器（T1/T2/T3）与机甲工厂的建造/升级权重；安全时优先攀科技升矿机，敌人逼近 T3 矿机时优先加固（Reinforce），富裕且安全时才开启超频（Overclock）。
- [x] **高威胁目标集火**：
  - 重火力主力优先集火敌方实验单位（`tac_hv_experimental`），其次重型火炮（`tac_hv_artillery`）。
  - 轰炸机优先点杀敌方核弹井（`tac_hv_nuke`），其次高价值经济建筑（`tac_hv_eco`）。
- [x] **防空与反核优化**：
  - 提高各基地防空炮推荐数量与建造/升级优先级；检测到敌方重型空军（`tac_hv_air`）靠近时优先升级 T2 防空/高射炮。
  - 提高反核弹发射井建造与备弹优先级；一旦敌方拥有核弹井，AI 动态提高反核备弹上限并紧急补弹。
  - **核弹策略（保守）**：原版 INI 无法指定核弹精确锁定敌方经济区，且核弹造价高昂属于大后期武器，因此 AI 自身核弹井保持原版保守参数（`maxEachBase: 0`、`maxGlobal: 1`、`buildPriority: 0.01`），但保留完整的敌方核弹预警、反核补弹与轰炸机斩首逻辑。

### v0.2 动态克制出兵 & 精准点名
- [x] **护盾克制链**：识别全套原版护盾单位（`tac_shielded`）；对手堆护盾时，AI 停产易被拖延的常规护盾/机枪单位、优先升级闪电炮塔，并指挥 **猛犸坦克** 与 **闪电重机甲** 进战场优先集火破盾（`tac_ai_focus_antishield.template`）。
- [x] **防空伞与制空权**：识别机动防空单位（`tac_anti_air_unit`）；对手有重空军且己方机动防空不足时，AI 暂时锁定昂贵轰炸机与纯对地重单位，优先补充 **防空光束炮艇、重型拦截机、防空战舰、导弹坦克、重导弹机甲** 并优先集火敌方重空军（`tac_ai_focus_antiair.template`）。
- [x] **攻城破防**：识别静态炮塔防线（`tac_turret_line`）；对手堆炮塔防线时，AI 放行 **重型火炮、机甲火炮、火炮塔 T2 升级**，并指挥炮兵优先拆解实验单位与炮塔防线（`tac_ai_focus_siege.template`）。
- [x] **经济阶段淘汰低价值炮灰**：中后期拥有多个高价值经济建筑且资金充裕时，AI 自动锁定轻型炮艇、等离子坦克等低阶/易被针对单位，把产能集中到高价值主力与克制兵种。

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
| `tac_anti_air_unit` | 机动防空单位（防空光束炮艇、重型拦截机、防空战舰、导弹坦克、重导弹机甲） |
| `tac_turret_line` | 静态防御炮塔防线 |

## 目录结构

```text
rw-tactical-ai-overhaul/
├── mod/                        # 实际供 Rusted Warfare 加载的 Mod 目录（与仓库元数据隔离）
│   ├── mod-info.txt            # Mod 元信息
│   ├── templates/              # 共享战术 AI 模板（7 个 .template）
│   └── units/                  # 通过 copyFrom: CORE:... 继承并覆写原版单位（46 个 .ini）
│       ├── combat/             # 高价值主力、克制链、空军与海军微操
│       ├── defense/            # 全系炮塔、防空炮、核/反核井
│       ├── economy/            # 矿机（含加固 T3）、制造器、机甲工厂
│       └── support/            # 机动维修工程单位
├── .gitignore
├── LICENSE
└── README.md
```

## 安装与本地测试

### 普通玩家安装

将本仓库中的 `mod/` 目录内容复制到游戏 Mod 目录下的独立子文件夹中：

```text
<Rusted Warfare 安装目录>/mods/units/rw-tactical-ai-overhaul/
```

启动游戏，在 `Mods` 菜单中勾选 **Tactical AI Overhaul** 即可。

### 开发者热加载（Windows NTFS 目录联接）

```powershell
cmd /c mklink /J "D:\steam\steamapps\common\Rusted Warfare\mods\units\rw-tactical-ai-overhaul" "f:\Projects\rw-tactical-ai-overhaul\mod"
```

每次修改文件后，在游戏内 `Mods` 菜单点击 **Reload**，确认无报错后开一局遭遇战实测 AI 行为。

## 开源协议与免责声明

- 本仓库采用的 **MIT License** 仅适用于仓库内的原创配置文件、脚本与文档。
- 本项目为非官方粉丝 Mod，与 **Corroding Games** 无任何隶属或合作关系。
- 仓库不包含 *Rusted Warfare* 游戏本体代码、原版贴图、音效或其他受版权保护的原版资产（单位覆写通过引擎原生 `CORE:` 路径引用）。
