# Maps Models Importer (Enhanced) v0.5.0

<p align="center">
  <b>将 Google Maps / Google Earth 的 3D 地形模型导入 Blender（仅供技术研究）</b><br>
  <a href="README.md">🇬🇧 English</a>
</p>

> **本项目基于 [Élie Michel](https://github.com/eliemichel) 的 [MapsModelsImporter](https://github.com/eliemichel/MapsModelsImporter) 原版插件进行增强开发。**
> 感谢原作者的开创性工作，使得从 Web 地图服务中提取 3D 数据的技术研究成为可能。

---

## ⚠️ 免责声明与法律风险提示

### 核心风险警示（必看）

**本工具仅用于技术研究、个人非商业学习，严禁用于任何可能违反法律法规、Google 服务条款或侵犯知识产权的行为。** 使用者需自行承担所有使用风险，具体包括但不限于：

1. **服务条款违规风险**：使用 RenderDoc 捕获 Google Maps / Google Earth 的渲染数据，可能违反 Google 官方[服务条款](https://policies.google.com/terms)。Google 地图数据、3D 模型、卫星图像均受版权及相关法律保护，未经授权的捕获、提取行为可能触发 Google 反滥用机制。

2. **版权侵权风险**：导出的所有 3D 模型、纹理、地形数据的知识产权归 Google 及其数据提供商所有。**严禁将导出数据用于商业用途、公开发布、转售、二次分发或任何盈利性活动**；非商业用途的个人学习，也需严格遵守版权法相关规定，不得侵犯第三方权益。

3. **账号安全风险**：频繁、大规模的帧捕获行为，可能被 Google 识别为异常操作，导致浏览器会话受限、Google 账号封禁等问题。

4. **数据安全风险**：RenderDoc 帧捕获文件（.rdc）可能包含浏览器会话中的敏感信息（如 cookies、会话令牌等），**请勿公开分享、上传或分发 .rdc 文件**，避免敏感信息泄露。

### 开发者声明

- 本工具的开发者**不鼓励、不支持、不诱导**任何违反法律法规、Google 服务条款的行为
- 本工具仅作为技术研究项目，演示 GPU 帧捕获数据的解析与可视化技术，**不提供任何功能保证、稳定性承诺或法律合规性担保**，使用风险完全由使用者自行承担
- 开发者对因使用本工具导致的任何直接、间接损失（包括但不限于账号封禁、法律纠纷、数据泄露）**不承担任何责任**
- 若使用者因违规使用本工具产生法律责任，均由使用者本人独立承担，与本工具开发者无任何关联

### 合规使用场景（仅示例）

- **学术研究**：计算机图形学、WebGL/D3D11 渲染管线、GIS 数据可视化技术的理论研究（需在研究成果中注明数据来源及使用限制）
- **个人学习**：了解瓦片地图系统、3D 模型提取与解析的技术原理，提升自身技术能力（仅限个人本地使用，不得传播提取的数据）
- **应急技术验证**：灾害评估、城市规划的前期概念验证（需后续通过 [Google Maps Platform](https://developers.google.com/maps) 或 [Cesium](https://cesium.com/) 等正规渠道获取授权数据后，方可用于实际项目）

**重要提示：如果您需要在商业项目、公开项目中使用 3D 地图数据，请务必通过 [Google Maps Platform](https://developers.google.com/maps) 或 [Cesium](https://cesium.com/) 等官方授权渠道获取，确保使用行为合法合规。**

---

## 与原版插件的对比

| 功能 | 原版 v0.4.1 | Enhanced v0.5.0 |
|------|------------|-----------------|
| **RenderDoc 版本** | 仅 1.13 | **1.13 ~ 1.43 全版本** |
| **Blender 版本** | 2.83 ~ 3.x | **4.0 ~ 5.1+** |
| **引擎架构** | 单引擎 (Py3.9) | **双引擎** (Py3.9 + Py3.11) |
| **renderdoc.pyd** | v1.14 预编译 | v1.14 + **v1.43 自编译** |
| **API 兼容层** | 无 | **9 项 API 变更自动适配** |
| **LOD 处理** | 无（全部导入） | **分级筛选 + 自动补齐** |
| **去重** | 无 | **精确位置去重** |
| **Collection 分组** | 无 | **按 LOD 层级自动分组** |
| **纹理保护** | 无 | **超大纹理自动降采样** |
| **导入速度** | ~446s | **~30s（15倍提升）** |
| **状态提示** | 无 | **导入完成/失败弹窗** |
| **Chrome 捕获** | 需手动配置 | **一键 bat 脚本（全版本通用）** |

---

## Chrome 捕获工具

### 文件位置

```
Chrome_GPU/Chrome_GPU_Debug_Launcher.bat
```

### 两种模式

| 模式 | 适用版本 | 说明 |
|------|---------|------|
| **[1] Universal（推荐）** | **RenderDoc 1.13 ~ 1.43** | 通用模式，所有版本均可使用。需以管理员身份运行 RenderDoc |
| [2] Legacy | RenderDoc 1.13 ~ 1.26 | 经典模式，无需管理员权限。1.27+ 不可用 |

### 实测兼容性

| RenderDoc | Universal 模式 | Legacy 模式 | 备注 |
|-----------|:---:|:---:|------|
| **1.13** | ✅ | ✅ | 两种模式均可 |
| **1.15** | ✅ | ✅ | 两种模式均可 |
| **1.20** | ✅ | ✅ | 两种模式均可 |
| **1.23** | ✅ | ✅ | 两种模式均可 |
| **1.24** | ✅ | ✅ | 两种模式均可 |
| **1.25** | ✅ | ✅ | 两种模式均可 |
| **1.26** | ✅ | ✅ | 两种模式均可 |
| **1.27** | ✅ | ❌ | 1.27 起仅支持 Universal |
| **1.30** | ✅ | ❌ | |
| **1.31** | ✅ | ❌ | |
| **1.32** | ✅ | ❌ | |
| **1.43** | ✅ | ❌ | |

> **建议始终使用选项 1（Universal）**，它对所有已测试版本都兼容。
> 如果你使用 RenderDoc 1.13~1.26 且不想以管理员身份运行 RenderDoc，可以选择 Legacy 模式。

### Universal 模式原理

通过设置环境变量和 Chrome 启动参数，解决 RenderDoc 1.14+ 注入 Chrome GPU 进程时的兼容问题（仅用于技术研究，不用于规避任何安全限制）：

```batch
:: 关键环境变量 — 禁用 D3D11 调试层，防止注入导致 GPU 进程崩溃
set RENDERDOC_DISABLE_D3D11_DEBUG_LAYER=1
set RENDERDOC_DISABLE_API_VALIDATION=1
set RENDERDOC_HOOK_EGL=0

:: 关键 Chrome 参数 — 关闭安全沙箱和代码完整性检查（仅用于本地技术测试）
--no-sandbox
--disable-gpu-sandbox
--disable-features=RendererCodeIntegrity,GpuSandboxStartEarly
--gpu-startup-dialog          ← 弹出 PID 对话框，用于注入
--disable-direct-composition=1
```

### 使用步骤（仅用于本地技术研究）

1. **双击运行** `Chrome_GPU_Debug_Launcher.bat`，选择 `1`（Universal）
2. Chrome 弹出 GPU 对话框 → **不要点确定**，记住 PID
3. 打开 RenderDoc（**以管理员身份运行**）→ `File` → `Inject into Process`
4. 刷新列表，找到 PID 一致的 `chrome.exe`（带 `--type=gpu-process` 的那个）
5. 点 `Inject` → 等待 "Injection succeeded"
6. 回到 Chrome 对话框 → **点确定**
7. 打开 [Google Earth Web](https://earth.google.com)，导航到目标位置（仅用于本地观察）
8. **保持画面移动**，在 RenderDoc 中点 `Capture Frame` 或按 `F12`（仅捕获用于研究的少量帧）
9. 保存 `.rdc` 文件（有效文件应 > 50MB），**仅限本地存储，切勿公开分享**

---

## 技术架构

```
┌──────────────────────────────────────────────────┐
│                 Blender 插件层                      │
│  operators.py ── UI / LOD选择 / 弹窗提示           │
│  google_maps.py ── 双引擎调度 / 数据导入 / Collection │
│  __init__.py ── 注册 / 插件信息                      │
├──────────────────────────────────────────────────┤
│             子进程解析层 (外部 Python)                │
│  google_maps_rd.py ── DrawCall扫描 / LOD去重        │
│  meshdata.py ── 顶点/索引/UV 数据提取                │
│  rdutils.py ── RenderDoc 捕获文件包装器              │
├──────────────────────────────────────────────────┤
│               API 兼容层 (9 项适配)                  │
│  GetDrawcalls ↔ GetRootActions                     │
│  GetConstantBuffer ↔ GetConstantBlock              │
│  bindPoint ↔ cbn 索引                               │
│  resourceId ↔ descriptor.resource                   │
│  Pipeline null → raw buffer 回退                     │
│  列主序矩阵 → 自动转置                                │
│  DrawFlags ↔ ActionFlags                            │
│  GetTexture ↔ GetTextures 遍历                       │
│  GetBindpointMapping ↔ 描述符 API                    │
├──────────────────────────────────────────────────┤
│               双引擎运行时                            │
│  Engine A: Python 3.11 + renderdoc.pyd v1.43        │
│  Engine B: Python 3.9  + renderdoc.pyd v1.14        │
└──────────────────────────────────────────────────┘
```

---

## 核心设计思路

### 1. 双引擎自动切换

- **Engine B** (Py3.9 + pyd v1.14)：优先尝试，精确匹配 RD 1.13~1.14
- **Engine A** (Py3.11 + pyd v1.43)：自动回退，支持 RD 1.15~1.43
- 用户完全无感，不需要选择版本

### 2. LOD 智能筛选

Google Earth 使用四叉树瓦片系统，同一视野包含多个 LOD 层级（以下数据仅用于技术研究参考）：

| LOD | tile_size | 覆盖面积 | 精度 |
|-----|-----------|---------|------|
| LOD0 | 8.83e-09 | 最小 | 最精细 |
| LOD1 | 1.77e-08 | 4 倍 | 中等 |
| LOD2 | 3.53e-08 | 16 倍 | 粗糙 |

**筛选模式**：
- `Best Quality`：每个位置只留最精细瓦片（精确坐标去重）
- `LOD0/1/2`：指定层级，缺失区域自动从相邻层级补齐，不会有空洞
- `All LODs`：全部导入，按 Collection 分组方便手动管理

### 3. Collection 自动分组

导入后所有瓦片按 LOD 层级自动分到 Blender Collection，方便一键管理：

```
场景集合
  ├── LOD0_Finest      ← 最精细（关键保留）
  ├── LOD1_Medium      ← 中等（可选隐藏）
  ├── LOD2_Coarse      ← 粗糙（一键隐藏去除大瓦片覆盖）
  └── LOD3_VeryCoarse  ← 最粗（通常可删除）
```

> 在 Outliner 中点击 Collection 旁的 👁 眼睛图标即可一键隐藏/显示整个层级。

---

## 安装

### 下载

预构建插件包可在 [Releases](../../releases) 页面下载：

- **`MapsModelsImporter_Enhanced_v0.5.0.zip`** (~37 MB) — 开箱即用，已包含所有 Python 运行时和 RenderDoc 库文件

### 方法 1：ZIP 安装（推荐）

1. 从 [Releases](../../releases) 下载 `MapsModelsImporter_Enhanced_v0.5.0.zip`
2. Blender → `编辑` → `首选项` → `插件` → `安装` → 选择 ZIP
3. 搜索 "Maps Models" → 勾选启用（启用即表示您已阅读并同意本 README 中的免责声明及风险提示）

### 方法 2：手动复制

将 `MapsModelsImporter/` 复制到：
```
Windows: %APPDATA%\Blender Foundation\Blender\5.1\scripts\addons\
```

---

## 使用（仅用于本地技术研究）

### Step 1: 捕获（本地技术测试）

1. 双击运行 `Chrome_GPU/Chrome_GPU_Debug_Launcher.bat`
2. 选择 **[1] Universal**
3. 按照终端提示操作（注入 → 确定 → 捕获）
4. 保存 `.rdc` 文件（**仅限本地存储，切勿公开分享**）

### Step 2: 导入 Blender（本地技术研究）

1. `文件` → `导入` → `Google Maps Capture (.rdc)`
2. 选择 `.rdc` 文件（仅限本地捕获的文件）
3. 右侧面板设置导入选项
4. 点击导入 → 等待完成弹窗

### 导入设置

| 设置 | 说明 |
|------|------|
| **LOD Mode** | 选择导入的精度层级。`Best Quality`（默认）自动去重保留最精细。`LOD0/1/2` 指定层级并自动补齐缺失区域 |
| **Min Texture** | 过滤小纹理瓦片（`No Filter` / `256px+` / `512px+`） |
| **Max Blocks** | 限制最大导入瓦片数（`-1` = 不限制） |

---

## 兼容性

| 组件 | 支持范围 |
|------|---------|
| **RenderDoc** | 1.13, 1.15, 1.20, 1.23, 1.24, 1.25, 1.26, 1.27, 1.30, 1.31, 1.32, 1.43（12 个版本实测） |
| **Blender** | 4.0, 4.1, 4.2, 5.0, 5.1+ |
| **操作系统** | Windows 10/11 64-bit |
| **数据源** | Google Earth Web, Google Maps 3D（仅用于本地技术研究） |

---

## 自行编译 renderdoc.pyd

如需支持更新版本的 RenderDoc（如 v1.44+），可从源码编译（仅用于技术研究，遵循 RenderDoc MIT 许可证）：

### 环境要求
- Visual Studio 2022 (Community 或以上)
- Python 3.11 (完整安装，含 dev headers + libs)
- Git

### 编译步骤

```bash
# 1. 克隆 RenderDoc 源码（遵循 MIT 许可证）
git clone --depth 1 --branch v1.43 https://github.com/baldurk/renderdoc.git

# 2. 设置 Python 路径
set RENDERDOC_PYTHON_PREFIX64=D:\Python311

# 3. 初始化 VS 环境并编译
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat"
msbuild renderdoc.sln /p:Configuration=Release /p:Platform=x64 /p:PlatformToolset=v143 /m

# 4. 产出文件
# renderdoc.dll → x64\Release\renderdoc.dll
# renderdoc.pyd → x64\Release\pymodules\renderdoc.pyd
```

将产出的 `renderdoc.dll` 和 `renderdoc.pyd` 放入插件的 `bin/win64/python311/` 目录即可（仅用于本地技术研究）。

---

## 文件结构

```
MapsModelsImporter/
├── __init__.py              # 插件注册 + bl_info
├── operators.py             # 导入操作 + UI + 弹窗
├── google_maps.py           # 双引擎调度 + Blender 导入 + Collection
├── google_maps_rd.py        # .rdc 解析 + LOD 筛选 + API 兼容层
├── meshdata.py              # 顶点/索引/UV 数据提取
├── rdutils.py               # RenderDoc 捕获包装器
├── preferences.py           # 插件偏好设置
├── properties.py            # 场景属性
├── panels.py                # UI 面板
├── utils.py                 # 工具函数
└── bin/win64/
    ├── python311/           # Engine A 运行时
    │   ├── python.exe       # Python 3.11 嵌入式
    │   ├── renderdoc.pyd    # v1.43 (自编译)
    │   └── renderdoc.dll    # v1.43 (自编译)
    └── python39/            # Engine B 运行时
        ├── python.exe       # Python 3.9 嵌入式
        ├── renderdoc.pyd    # v1.14 (预编译)
        └── renderdoc.dll    # v1.14

Chrome_GPU/
└── Chrome_GPU_Debug_Launcher.bat  # Chrome 捕获启动脚本（仅用于本地技术测试）
```

---

## 贡献者与致谢

### 原始项目

- **[Élie Michel](https://github.com/eliemichel)** — MapsModelsImporter 原始作者，创建了从 RenderDoc 捕获中提取 Google Maps/Earth 3D 数据的核心算法
- **原始仓库**: [eliemichel/MapsModelsImporter](https://github.com/eliemichel/MapsModelsImporter)

### 依赖项目

- **[Baldur Karlsson](https://github.com/baldurk)** — [RenderDoc](https://github.com/baldurk/renderdoc) 作者，提供了 GPU 帧捕获和回放的核心能力（MIT License）
- **[Blender Foundation](https://www.blender.org/)** — Blender 开源 3D 创作套件（GPLv2+）

### Enhanced 版本

- 双引擎架构、RenderDoc 1.13~1.43 全版本 API 兼容层
- renderdoc.pyd v1.43 自编译（VS2022 + Python 3.11）
- LOD 智能筛选 + 缺失区域自动补齐 + 精确位置去重
- LOD Collection 自动分组
- 超大纹理自动降采样、导入弹窗提示
- Chrome GPU 捕获通用脚本（全版本实测，仅用于本地技术测试）

---

## 许可证

本项目整体遵循 **GPLv3** 许可证。使用本项目即表示您已阅读并同意以下许可证条款，以及本 README 中的免责声明和风险提示。

| 组件 | 许可证 | 版权 |
|------|--------|------|
| MapsModelsImporter 核心 | MIT | © 2019-2022 Élie Michel |
| RenderDoc 动态库 | MIT | © 2015-2019 Baldur Karlsson |
| Enhanced 增强部分 | MIT | © 2026 |

详见 [LICENSE](LICENSE) 和 [Licenses.txt](Licenses.txt)。

---

## 更新日志

### v0.5.0 (2026-04-10) — Enhanced Edition
- ✅ RenderDoc 1.13 ~ 1.43 全版本支持（12 个版本实测通过）
- ✅ Blender 4.0 ~ 5.1+ 兼容
- ✅ 双引擎架构（Engine A: Py3.11+v1.43, Engine B: Py3.9+v1.14）
- ✅ 9 项 RenderDoc API 兼容层（自动检测适配）
- ✅ renderdoc.pyd v1.43 自编译（VS2022 + Python 3.11）
- ✅ raw buffer 回退解析（修复 ANGLE Pipeline=null）
- ✅ 列主序矩阵自动转置
- ✅ LOD 分级筛选（LOD0/1/2 + Best Quality）
- ✅ 缺失区域自动从相邻 LOD 补齐
- ✅ 精确位置去重（安全，不误删高楼）
- ✅ LOD Collection 自动分组（一键隐藏大瓦片）
- ✅ 超大纹理自动降采样（>2048×2048）
- ✅ 导入完成/失败弹窗提示 + 等待光标
- ✅ Chrome GPU 捕获通用脚本（Universal + Legacy 双模式，仅用于本地技术测试）
- ✅ 导入速度提升 15 倍（~446s → ~30s）

### v0.4.1 — Original
- 原始 MapsModelsImporter by Élie Michel
- 支持 RenderDoc 1.13, Blender 2.83~3.x
