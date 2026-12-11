<div align="center">

# 🏮 Paper-Lightbox Skill (`paper-lightbox`)

**Turn ANY photo, illustration, cartoon, or landmark into a museum-grade 6–8 layer laser-cuttable SVG set & interactive Three.js 3D Paper-Cut Lightbox (纸雕灯).**

[![Live 3D Demo](https://img.shields.io/badge/Live_3D_Demo-南京大学北大楼_在线预览-f6c478.svg?style=flat-square&logo=githubpages&logoColor=white)](https://hatari130.github.io/paper-lightbox/)
[![License: MIT](https://img.shields.io/badge/License-MIT-f6c478.svg?style=flat-square)](./LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776ab.svg?style=flat-square&logo=python&logoColor=white)](#requirements)
[![Three.js](https://img.shields.io/badge/Three.js-Interactive_3D-111111.svg?style=flat-square&logo=threedotjs&logoColor=white)](#3d-gallery-viewer)
[![Agent Skill](https://img.shields.io/badge/Agent_Skill-SKILL.md-6e56cf.svg?style=flat-square)](./SKILL.md)

</div>

---

## ✨ Showcase · 实拍效果预览

### 1. 南京大学北大楼 · 8 层校园地标纸雕灯 — [**🚀 点击在线 3D 交互体验 (Live Demo)**](https://hatari130.github.io/paper-lightbox/)

| 3D 交互展厅预览 | 8 层激光切割 SVG 完整逐层拆解 |
| :---: | :---: |
| ![NJU Bei Da Lou 3D](./docs/screenshots/showcase_nju_3d.png) | ![NJU Bei Da Lou Layers](./docs/screenshots/showcase_nju_layers.png) |

### 2. 史努比圣诞夜 · 6 层卡通纸雕灯

| 3D 交互展厅预览 | 6 层激光切割 SVG 完整逐层拆解 |
| :---: | :---: |
| ![Snoopy Christmas 3D](./docs/screenshots/showcase_snoopy_3d.png) | ![Snoopy Christmas Layers](./docs/screenshots/showcase_snoopy_layers.png) |

### 3. 欧式圣诞小镇 · 7 层纯素白星空纸雕灯

| 3D 交互展厅预览 | 7 层激光切割 SVG 完整逐层拆解 |
| :---: | :---: |
| ![European Christmas Village 3D](./docs/screenshots/showcase_christmas_3d.png) | ![European Christmas Village Layers](./docs/screenshots/showcase_christmas_layers.png) |

### 4. 吉伊卡哇冬日木屋 · 8 层通透微镂空纸雕灯

| 3D 交互展厅预览 | 8 层激光切割 SVG 完整逐层拆解 |
| :---: | :---: |
| ![Chiikawa Winter Cabin 3D](./docs/screenshots/showcase_chiikawa_3d.png) | ![Chiikawa Winter Cabin Layers](./docs/screenshots/showcase_chiikawa_layers.png) |

---

## 🧠 核心理念 · Core Philosophy

传统“整图抠图 / 深度图切片 / 原图贴纸”方案往往会导致建筑发糊、人物变空白剪影或前后穿帮。`paper-lightbox` 采用**分主体高清 AI 刀模 + 物理级激光切割矢量化**流水线：

```text
Input Image (任意照片/插画/动漫)
   │
   ▼  Step 1 · 空间舞台拆层规划 (6–8 平行景深层，弱透视/舞台平视重构)
   │
   ▼  Step 2 · 分主体纯黑白高清刀模生成 (Nano Banana 2 / Gemini 3.1 Flash Image)
   │
   ▼  Step 3 · OpenCV 镂空/浮雕分离 + 自动微连桥 (auto_bridge) + 防误切孤岛告警
   │
   ▼  Step 4 · vtracer 高精度矢量化 → 激光切割 SVG + 暖光叠加预览
   │
   ▼  Step 5 · 展厅级 Three.js 3D 纸雕灯交互页 + 无头浏览器自动视觉验收
```

### 5 条纸雕工艺铁律
1. **物理依附律**：依附结构（建筑台阶、屋顶角色、桥上灯笼）与母体同层，绝不悬空错层。
2. **纯素白镂空优先 & 前景透气**：默认 100% 纯素白无黑线工艺，靠真实激光镂空、6–8 层物理层深与暖光阴影塑形；前景人物/文字自动打细微连桥（`auto_bridge: true`），通透不堵光。
3. **材质与空气透视律**：前中景采用 250g 不透明哑光象牙卡纸，最远景夜空/云霞/星雪采用半透明硫酸纸（`vellum: true`）。
4. **窗洞/光源避让律**：后层精准避让前层发光窗洞与彩灯，保证背光通透且零侧漏。
5. **零孤岛物理连通律**：所有切割件严格连通外框（内置 `>5%` 丢像素告警，防静默误切烟囱/屋顶/树梢）。

---

## 🎨 3D Gallery Viewer · 展厅级交互前端

内置开箱即用的 [`assets/index.html`](./assets/index.html) 展厅级 Three.js 预览器：
- **极简可爱标题**：左上角采用站酷快乐体（`ZCOOL KuaiLe`）柔和呈现「XXX纸雕灯」，零冗余干扰。
- **一键收起面板**：右上角悬浮按钮丝滑收起/展开控制抽屉，支持全屏沉浸式 3D 观赏。
- **多维交互控制**：素白纸雕 / 彩纸拼贴切换、开灯 / 关灯、暖金 / 冰蓝 / 极光三色温背光、分层展开（Exploded View）、单层聚焦与单层/批量 SVG 下载。

---

## 📦 Installation · 安装与使用

### 作为 Agent Skill 安装（推荐）

将本仓库克隆到你的全局或项目 Skills 目录（例如 Antigravity `~/.gemini/config/skills/paper-lightbox` 或 `.agents/skills/paper-lightbox`）：

```bash
git clone https://github.com/Hatari130/paper-lightbox.git ~/.gemini/config/skills/paper-lightbox
cd ~/.gemini/config/skills/paper-lightbox
cp .env.example .env
# 编辑 .env 填入你的 MODELGO_API_KEY
```

安装完成后，在对话中直接丢入任意图片并说一句 **“把这张图做成 3D 纸雕灯”**，Agent 即会自动触发 [`SKILL.md`](./SKILL.md) 执行全流程。

### 环境依赖 · Requirements

```bash
pip install opencv-python numpy vtracer pillow
```

- 视觉验收脚本 [`scripts/capture_inspect.ps1`](./scripts/capture_inspect.ps1) 在 Windows 下使用系统自带 Microsoft Edge 无头模式，完美兼容中文路径。

### 手动命令行运行 · CLI Usage

```powershell
# 1. 分主体生成纯黑白高清刀模图
python scripts/generate_stencils.py --ref ./photo.jpg --spec ./stencils_spec.json --out ./output

# 2. 自动矢量化拼装 SVG、预览图与 3D 交互页
python scripts/assemble_lightbox.py --config ./output/project.json

# 3. 本地启动 3D 展厅预览
cd ./output && python -m http.server 8080
```

---

## 📁 Repository Structure · 目录结构

```text
paper-lightbox/
├── SKILL.md                     # Agent Skill 核心指南与工艺规范
├── README.md                    # 项目介绍与效果展示
├── LICENSE                      # MIT License
├── .env.example                 # API Key 配置模板（切勿提交真实 .env）
├── scripts/
│   ├── generate_stencils.py     # 分主体 AI 刀模并行/顺序生成脚本
│   ├── assemble_lightbox.py     # OpenCV + vtracer 拼装、连桥与防孤岛脚本
│   └── capture_inspect.ps1      # Windows 中文路径安全截图验收脚本
├── assets/
│   ├── index.html               # 展厅级 Three.js 3D 纸雕灯前端模板
│   └── layers_inspect.html      # 2D 逐层 SVG 验收与下载页模板
└── docs/
    └── screenshots/             # 3D 与 2D 实拍展示截图
```

---

## 📄 License

Distributed under the **MIT License**. See [`LICENSE`](./LICENSE) for more information.
