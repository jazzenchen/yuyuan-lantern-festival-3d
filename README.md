# yuyuan-lantern-festival-3d

**由 Gemini 4 Neon 蜂群模式在 Blender 5.2 LTS 中从零生成的上海豫园元宵灯会 3D 场景**

> Open-source 3D scene of the Shanghai Yuyuan Lantern Festival & Bund Night Skyline built from scratch in Blender 5.2 LTS (Cycles) using a **Gemini 4 Neon Swarm**, featuring traditional Ming-Qing architecture, illuminated zigong dragon/lotus/fish lanterns, folk lion/dragon dance performers, festival crowds, fireworks, and a 1000-frame cinema FPV camera rig.

![Shanghai Yuyuan Huxinting & Nine-Turn Bridge](docs/preview_huxinting.jpg)

![Shanghai Yuyuan Lantern Sea Aerial Overview & Lujiazui Skyline](docs/preview_aerial_overview.jpg)

---

## 场景亮点

- **AI 蜂群从零构建**：从湖心亭九曲桥、明清飞檐阁楼、灯海牌坊、舞龙舞狮民俗表演到远景陆家嘴天际线与夜空烟花，全部由 **Gemini 4 Neon 蜂群模式**在 Blender 5.2 LTS 中以纯代码从零程序化搭建。
- **核心景观**：豫园湖心亭 & 九曲桥、中心广场生肖/主灯、凝晖路鱼龙灯廊、黄金广场、方浜中路老街、东侧 BFC 广场、民俗舞龙舞狮与鼓乐队伍、数千盏花灯与人群，以及远景外滩万国建筑群和陆家嘴三件套。
- **电影级穿越机（FPV）+ 多机位**：内置 `Cam_19_Living30s_FPV`（1000 帧 @ 24fps）主运镜与 7 个经典静帧机位，支持一键命令行 GPU 出片。
- **合规纯净包**：已剥离商业卫星底图与大厦商业商标，内置程序化城市地面与去商标版 LED 幕墙，附带 `restore_assets.py` 一键本地还原卫星底图。

---

## 文件说明

| 文件 | 说明 |
| --- | --- |
| `shanghai_yuyuan_lantern_festival.blend` | 纯净开源版 3D 场景文件（内置灯会牌匾/灯笼纹理、程序化城市地面、去商标 LED、CC0 天空 HDRI） |
| `render_colab.py` | 独立命令行 GPU 渲染脚本，自动适配 Apple Metal / NVIDIA OptiX / CUDA / Google Colab / CPU |
| `restore_assets.py` | 可选本地还原脚本，自动拉取对齐坐标的上海卫星底图并重连材质，用于本地复现完整远景地面 |
| `LICENSE` | 开源协议说明（脚本 MIT / 3D 场景模型 CC BY 4.0） |

---

## 快速开始

### 环境要求

- **Blender 5.2 LTS**（推荐搭配 GPU 使用：macOS Apple Silicon Metal、Windows/Linux NVIDIA RTX OptiX/CUDA 或 Google Colab GPU）
- 无需安装任何第三方 Blender 插件或 `pip` 依赖。

### 1. 一键渲染主 FPV 视频（`Cam_19_Living30s_FPV`）

```bash
# 快速预览（720p，16 采样）
blender --background shanghai_yuyuan_lantern_festival.blend --python render_colab.py -- \
  --fpv --res 720p --fps 24 --samples 16 --output ./outputs

# 高清出片（1080p，32 采样）
blender --background shanghai_yuyuan_lantern_festival.blend --python render_colab.py -- \
  --fpv --res 1080p --fps 24 --samples 32 --output ./outputs
```

### 2. 一键渲染 7 个预设静帧机位

```bash
blender --background shanghai_yuyuan_lantern_festival.blend --python render_colab.py -- \
  --res 2k --samples 128 --cameras all --output ./outputs
```

### 3. 可选：一键本地还原真实卫星底图

为遵守第三方影像许可，本仓库**不包含**商业卫星瓦片。如需在本地还原完整远景上海卫星地面：

```bash
blender --background shanghai_yuyuan_lantern_festival.blend --python restore_assets.py
```

脚本会在系统临时目录并发下载对齐坐标的 Zoom 15 / Zoom 13 瓦片，自动拼接打包并生成 `shanghai_yuyuan_lantern_festival_restored.blend`（完成后自动清理临时缓存）。

> 请勿将 `shanghai_yuyuan_lantern_festival_restored.blend` 重新打包上传或二次分发。

---

## 开源协议与第三方署名

本项目采用双协议发布，**允许个人与商业使用**：

- **代码脚本**（`render_colab.py`、`restore_assets.py`）：[MIT License](./LICENSE)
- **3D 场景模型**（`shanghai_yuyuan_lantern_festival.blend`）：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.zh-hans)（允许商用、修改与二次创作，需保留原作者署名）

### 第三方开源资产署名与免责说明

- 天空 HDRI（`HDRI_Yuyuan_Yuanxiao_BlueHour`）：来自 [Poly Haven](https://polyhaven.com/)（CC0 公有领域）。
- 外围城市建筑轮廓数据：Map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors（ODbL）。
- **现实地标免责提示**：CC BY 4.0 许可覆盖本作者原创的 3D 网格与材质代码本身；若用于商业广告、游戏或影视发行且涉及现实世界古建/商铺牌匾、地标外观或第三方商标权，请使用者自行向对应权利人获取许可。

---

## AI 蜂群 3D 造城开源三部曲

本项目属于 **Gemini 4 Neon 蜂群 3D 造城系列**，全部三座城市纯净版均已开源，欢迎 Star 收藏：

- 🏙️ **上海陆家嘴 + 外滩**：[jazzenchen/shanghai-3d-blender](https://github.com/jazzenchen/shanghai-3d-blender)
- 🎆 **新加坡滨海湾烟花灯光秀**：[jazzenchen/singapore-3d-blender](https://github.com/jazzenchen/singapore-3d-blender)
- 🏮 **上海豫园元宵灯会（本仓库）**：[jazzenchen/yuyuan-lantern-festival-3d](https://github.com/jazzenchen/yuyuan-lantern-festival-3d)

---

## 想学会从零造出万灯古建、7,323 千人千面人群与 UE5 / V2V 管线？

本仓库开源的是**最终成品 `.blend` 场景与一键渲染脚本**，供大家免费打开拆解与出片。

如果你希望系统掌握背后的 **AI 蜂群 3D 生产工作流**——涵盖明清飞檐古建参数化、丝绸灯笼与 7,323 名哑光冬装人群引擎、俯视手绘 FPV 运镜避障、无本地显卡租卡与 16-bit EXR 一底多洗、UE 5.8.4 Lumen 提速 25× 跨引擎桥接及 3D+Flow Cryptomatte 手术级合成，欢迎查看配套的**模块化实战教程 + 3 套开箱即用 Agent Skill**：

👉 **关注作者 & 获取完整教程 / Skill 套装**：
- **X (Twitter)**：[@Jazzen_Chen](https://x.com/Jazzen_Chen)
- **小红书**：`【填入你的小红书号 / 主页链接】`（主页店铺可直接获取完整教程与 Skill）
- **抖音**：`【填入你的抖音号】`
- **完整深度复盘长文**：`【发布后填入长文链接】`
