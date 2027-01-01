# Rusted Warfare: Tactical AI Overhaul

面向 *Rusted Warfare*（v1.15+）的战术级 AI 增强 Mod。

本项目采用 **官方 INI 配置与逻辑触发器**（路线 A），通过行为微操与策略权重增强 AI 的实战压迫感，而非简单粗暴地堆叠资源或属性作弊。

## 规划中的增强方向（Roadmap）

- [ ] **残血撤退与维修拉扯**：高价值单位在低血量时主动脱离战场、寻找维修点或工程师休整，恢复后重返战斗。
- [ ] **更聪明的建造与升级节奏**：优化矿机升级、经济扩张、工厂布局与兵种配比，减少资源堆积和无效爆兵。
- [ ] **集火高威胁目标**：优先处理实验单位、远程重火力与关键经济/生产节点。
- [ ] **防空与反核优化**：提升 AI 对防空覆盖和反核弹拦截储备的优先级，补齐常规 AI 的致命短板。

## 目录结构

```text
rw-tactical-ai-overhaul/
├── mod/                # 实际供 Rusted Warfare 加载的 Mod 目录（与仓库元数据隔离）
│   └── mod-info.txt    # Mod 元信息
├── .gitignore
├── LICENSE
└── README.md
```

## 安装与本地开发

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

## 开源协议与免责声明

- 本仓库采用的 **MIT License** 仅适用于仓库内的原创配置文件、脚本与文档。
- 本项目为非官方粉丝 Mod，与 **Corroding Games** 无任何隶属或合作关系。
- 仓库不包含 *Rusted Warfare* 游戏本体代码、原版贴图、音效或其他受版权保护的原版资产。
