# Rusted Warfare: Tactical AI Overhaul

面向 *Rusted Warfare*（v1.15+）的战术级 AI 增强 Mod。

本项目采用 **官方 INI 配置与逻辑触发器**（路线 A），通过行为微操、目标优先级与经济/防御策略权重增强 AI 的实战压迫感。**零属性/资源作弊**——不改动任何原版单位的血量、价格、伤害、射速、移速、建造速度或产能。

## v0.1 已实现模块

- [x] **残血撤退与机动维修拉扯**：
  - 高价值地面单位（实验坦克、实验蜘蛛、猛犸坦克、激光坦克、重型火炮、重型战列舰及工程单位）在血量低于 **45%** 时打上 `tac_retreating` 标记并脱离战场，依次寻找己方机动维修单位 → 防御阵地 → 经济核心避险；恢复至 **85%** 后解除标记重返战斗。
  - 空军单位（轰炸机、防空光束炮艇）在血量低于 **50%** 时触发远程撤退；同时为防空光束炮艇解锁了原版被禁用的 AI 加力（`afterBurn`）逃生/追击逻辑。
  - 战斗工程师、机甲工程师会自动响应附近 `tac_retreating` 残血队友并主动上前维修。
- [x] **更聪明的建造与升级节奏**：
  - 提高矿机（T1/T2/T3）、物质制造器（T1/T2/T3）与机甲工厂的建造/升级权重；安全时优先攀科技升矿机，敌人逼近 T3 矿机时优先加固（Reinforce），富裕且绝对安全时才开启超频（Overclock）。
- [x] **集火高威胁目标**：
  - 重火力主力优先集火敌方实验单位（`tac_hv_experimental`），其次重炮（`tac_hv_artillery`）。
  - 轰炸机优先点杀敌方核弹井（`tac_hv_nuke`），其次高价值经济建筑（`tac_hv_eco`）。
- [x] **防空与反核优化**：
  - 提高各基地防空炮推荐数量与建造/升级优先级；检测到敌方重型空军（`tac_hv_air`）靠近时优先升级 T2 防空/高射炮。
  - 提高反核弹发射井建造与备弹优先级；一旦敌方拥有核弹井，AI 会动态提高反核备弹上限并紧急补弹。

> 所有自动战术触发器（`[hiddenAction_*]`）均已使用 `self.isControlledByAI()` 门控，**不会接管人类玩家的单位操作**。

## 标签体系（Tag Taxonomy）

| 标签 | 含义 |
| --- | --- |
| `tac_repair_mobile` | 己方机动维修单位（战斗工程师、机甲工程师、实验蜘蛛） |
| `tac_defense_anchor` | 己方防御节点（防空炮系、T1 炮塔、反核井） |
| `tac_base_anchor` | 己方基地/经济/生产节点（矿机、制造器、机甲工厂、核/反核井） |
| `tac_retreating` | 动态状态标签：AI 单位正在残血撤退维修 |
| `tac_hv_experimental` | 高威胁实验/主力单位 |
| `tac_hv_artillery` | 高威胁远程攻城单位 |
| `tac_hv_nuke` | 战略核弹发射井 |
| `tac_hv_eco` | 高价值经济建筑（T2/T3 矿机与各级制造器） |
| `tac_hv_air` | 高威胁空军单位（轰炸机、防空光束炮艇） |

## 目录结构

```text
rw-tactical-ai-overhaul/
├── mod/                        # 实际供 Rusted Warfare 加载的 Mod 目录（与仓库元数据隔离）
│   ├── mod-info.txt            # Mod 元信息
│   ├── templates/              # 共享战术 AI 模板（4 个 .template）
│   └── units/                  # 通过 copyFrom: CORE:... 继承并覆写原版单位（24 个 .ini）
│       ├── combat/             # 高价值主力与空军微操
│       ├── defense/            # 防空炮、炮塔、核/反核井
│       ├── economy/            # 矿机、制造器、机甲工厂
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

在终端中将 `mod/` 联接到 Steam 游戏目录（避免游戏扫描 `.git/` 等仓库文件）：

```powershell
cmd /c mklink /J "D:\steam\steamapps\common\Rusted Warfare\mods\units\rw-tactical-ai-overhaul" "f:\Projects\rw-tactical-ai-overhaul\mod"
```

每次修改文件后，在游戏内 `Mods` 菜单点击 **重新加载（Reload）**，确认无报错后开一局遭遇战实测 AI 行为。

## 开源协议与免责声明

- 本仓库采用的 **MIT License** 仅适用于仓库内的原创配置文件、脚本与文档。
- 本项目为非官方粉丝 Mod，与 **Corroding Games** 无任何隶属或合作关系。
- 仓库不包含 *Rusted Warfare* 游戏本体代码、原版贴图、音效或其他受版权保护的原版资产（单位覆写通过引擎原生 `CORE:` 路径引用）。
