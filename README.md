<div align="center">
  <h1>novelai-storyboard-skill</h1>
  <p><strong>让 AI Agent 一键生成可拖入 NovelAI 官网的 V5 漫画分镜与多角色单图「元数据 PNG 卡片」</strong></p>
  <p>Turn AI Agents into a NovelAI Diffusion V5 Storyboard &amp; Drag-and-Drop Metadata PNG Card Generator</p>
  <p>
    <img src="https://img.shields.io/badge/Agent_Skill-SKILL.md-1ed760" alt="Agent Skill" />
    <img src="https://img.shields.io/badge/NovelAI-V4%20%2F%20V5-6366f1" alt="NovelAI V4/V5" />
    <img src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
    <img src="https://img.shields.io/badge/唯一依赖-Pillow-f59e0b" alt="Pillow Only" />
    <img src="https://img.shields.io/badge/License-MIT-10b981" alt="MIT License" />
  </p>
  <p>
    <a href="#中文说明">中文说明</a> · <a href="#english">English</a>
  </p>
</div>

---

<a id="中文说明"></a>

## 这是什么？解决什么痛点？

用 **NovelAI Diffusion V4 / V5** 画多格漫画或多人互动图时，最劝退的往往不是写提示词，而是**机械式复制粘贴**：
Base Prompt、全局 UC、4～6 个独立的 Character 角色框、每个角色对应的 Custom `(x, y)` 坐标……来回切窗口贴完一页，创作热情早就耗光了。

**`novelai-storyboard-skill`** 是一个**完全独立、零重依赖**的开源 Agent Skill，装进 **Antigravity、Claude Code、Codex、Cursor** 等任意支持 `SKILL.md` 的 AI Agent 后，整个出图流程变成 **3 步**：

1. **直接说剧情**：用中文告诉 Agent 你想画的角色（同人二创或原创 OC）与桥段；
2. **Agent 自动查人设 + 制卡**：Agent 自动联网核实二创角色的 Danbooru 标签与默认外观，构思漫画分格或单图构图，写出标准 `.json`，并调用内置脚本自动生成 **NovelAI V5 元数据 `.png` 分镜卡**；
3. **拖进 NovelAI 官网直接生成**：把生成的 `.png` 直接拖进 NovelAI 网页端（Import Metadata）——**Base Prompt、全局 UC、所有角色框、以及每个角色的 Custom 坐标一次性自动填好**，点生成即可！

---

## 效果预览（分镜卡 → 实际出图对照）

> **使用方式**：左侧两张蓝图 PNG 本身就是脚本写入了 NovelAI V5 元数据的真实分镜卡，**下载后直接拖进 NovelAI 官网即可自动还原全部提示词与多角色坐标**。
>
> **效果说明**：右侧两张实测成图是在导入左侧分镜卡后，**额外添加了作者个人的画师串及其他质量/画风提示词**在 NovelAI V5 中生成的效果参考（成图已去除元数据），**并非 Skill 无修饰直接出图的效果**。本 Skill 专注解决多格分镜结构、人物站位坐标、角色拆框与日语气泡，导入后再叠上你自己常用的画师串即可快速出片。

### 示例 1：4 格彩漫分镜（雨天公交站共伞）

<table>
  <tr>
    <td align="center" width="50%">
      <strong>Skill 生成的分镜卡 PNG（可直接拖入 NAI 官网）</strong><br />
      <a href="examples/comic_4panel.json">comic_4panel.json</a> · <a href="examples/comic_4panel.png">comic_4panel.png</a><br /><br />
      <img src="examples/comic_4panel.png" alt="4 格彩漫分镜卡 PNG" width="320" />
    </td>
    <td align="center" width="50%">
      <strong>导入后叠加个人画师串 &amp; 质量词的参考成图</strong><br />
      <em>仅作构图/分格/气泡落地效果参考，非 Skill 直出画风</em><br /><br />
      <img src="examples/comic_4panel_result.jpg" alt="4 格彩漫实际生成参考图" width="320" />
    </td>
  </tr>
</table>

### 示例 2：双人单图构图（夕阳天台）

<table>
  <tr>
    <td align="center" width="50%">
      <strong>Skill 生成的单图坐标卡 PNG（可直接拖入 NAI 官网）</strong><br />
      <a href="examples/single_pose.json">single_pose.json</a> · <a href="examples/single_pose.png">single_pose.png</a><br /><br />
      <img src="examples/single_pose.png" alt="双人单图坐标卡 PNG" width="380" />
    </td>
    <td align="center" width="50%">
      <strong>导入后叠加个人画师串 &amp; 质量词的参考成图</strong><br />
      <em>仅作双人站位与互动落地效果参考，非 Skill 直出画风</em><br /><br />
      <img src="examples/single_pose_result.jpg" alt="双人单图实际生成参考图" width="380" />
    </td>
  </tr>
</table>

---

## 核心亮点

- **零繁重依赖、跨平台即用**：内置单文件制卡脚本 `scripts/make_nai_card.py` **唯一依赖只有 `Pillow`**，Windows / macOS / Linux 通用，支持原生 `python` 或免安装的 `uv run`。
- **漫画分镜 & 单图构图双模式**：
  - **漫画模式（默认）**：支持彩漫 / 黑白网点漫，内置满出血无白边规则，鼓励大小格反差、眼神/手部特写条、适度出框破格等自由节奏；严格遵守一格一人一框与自然简练的日语气泡对白。
  - **单图模式**：聚焦机位景别、光影与多人坐标站位，自动排除 `comic` / `multiple panels` 等意外分格词。
- **内置 NAI V5 实战避坑手册**（`references/handbook.md`）：
  - 两层提示词 Token 瘦身（控制整页在 V5 高命中安全区）；
  - 用可观测的物理微动作与表情细节替代抽象情绪词；
  - 严格限定 `alternate hairstyle` 仅在「二创既有角色更换非默认发型」时触发，原创角色或默认发型绝不误用。
- **生成后自动回读自检**：每生成一张 PNG 都会自动重新读取并核对 `Comment` JSON 与 `v4_prompt` 角色槽位，杜绝格式出错或漏角色。
- **可选桌面端可视化联动**：输出的 `.json` 采用公开的 `rk_storyboard_card_v1` 格式；如果你后续需要用鼠标自由画格、刀切分格或可视化拖拽微调角色坐标，也可直接把 `.json` 拖入桌面工具 [RKImageEditor](https://github.com/RinKiLM/RKImageEditor) 继续精修（完全可选，本 Skill 本身完全独立、不依赖任何外部桌面软件）。

---

## 快速上手（3 分钟装好）

### 1. 安装 Skill 到你的 Agent 工作区

推荐新建一个专门用来生成分镜的干净文件夹，将本仓库克隆到对应 Agent 的技能目录即可：

| 使用的 Agent 工具 | 项目级技能目录（推荐，独立干净） | 全局技能目录 |
| --- | --- | --- |
| **Antigravity / Codex / Cursor** | `<工作区>/.agents/skills/novelai-storyboard-skill` | `~/.gemini/config/skills/novelai-storyboard-skill`（或 `~/.agents/skills/...`） |
| **Claude Code** | `<工作区>/.claude/skills/novelai-storyboard-skill` | `~/.claude/skills/novelai-storyboard-skill` |

以 Antigravity / Codex / Cursor 为例：

```bash
# 1. 新建一个干净的分镜专用文件夹
mkdir novelai-storyboards && cd novelai-storyboards

# 2. 克隆本 Skill（Claude Code 请把 .agents 改成 .claude）
git clone https://github.com/RinKiLM/novelai-storyboard-skill.git .agents/skills/novelai-storyboard-skill

# 3. 安装唯一依赖 Pillow（如果本机已装 uv，可跳过此步）
pip install pillow
```

### 2. 直接跟 Agent 对话出图

在 `novelai-storyboards` 目录里打开你的 Agent，像聊天一样提需求即可：

> **漫画分镜示例**：
> 「帮我画一页 4 格彩漫：放学后突然下起大雨，两个高中生在公交站躲雨，女生把透明伞递过去共撑回家，日语气泡简短自然一点。」

> **同人二创示例**：
> 「用 [作品名] 的 [角色A] 和 [角色B] 画一页 4 格轻松日常彩漫，剧情是……（Agent 会先自动联网确认角色 Danbooru 标签和默认服设，再直接输出 `.json` 和 `.png` 分镜卡）。」

> **单图构图示例**：
> 「画一张双人单图构图（不要分格）：黄昏学校天台，两人靠在铁丝网边喝汽水，逆光暖色调。」

生成完成后，把 `cards/` 目录下产出的 **`.png` 文件直接拖进 NovelAI 官网**即可自动导入所有参数和坐标！

---

## 命令行单独使用（不通过 Agent 也能制卡）

```bash
# 从分镜 JSON（也兼容 Markdown 回复或裸 JSON）一键生成 NAI 元数据 PNG
python -X utf8 scripts/make_nai_card.py examples/comic_4panel.json -o out/comic.png

# 使用 uv 免配置运行（基于 PEP 723 自动拉取 Pillow）
uv run scripts/make_nai_card.py examples/comic_4panel.json

# 仅校验 JSON 格式，不写出图片
python -X utf8 scripts/make_nai_card.py examples/comic_4panel.json --validate-only

# 检查任意分镜卡 PNG 中写入的 NovelAI 元数据
python -X utf8 scripts/make_nai_card.py examples/comic_4panel.png --inspect

# 运行自带离线单元测试
python -X utf8 -m unittest discover -s tests -v
```

---

## 仓库结构

```text
novelai-storyboard-skill/
├── SKILL.md                    # 跨 Agent 通用技能流程指令
├── references/
│   └── handbook.md             # 精简版 NovelAI V5 分镜与单图提示词手册
├── scripts/
│   └── make_nai_card.py        # 独立单文件校验、查看与元数据 PNG 制卡脚本（仅依赖 Pillow）
├── examples/
│   ├── comic_4panel.json / .png       # 4 格彩漫示例（PNG 可直接拖入 NovelAI 验证）
│   ├── comic_4panel_result.jpg        # 叠加个人画师串与质量词后的参考成图（已清元数据）
│   ├── single_pose.json / .png        # 双人单图示例（PNG 可直接拖入 NovelAI 验证）
│   └── single_pose_result.jpg         # 叠加个人画师串与质量词后的参考成图（已清元数据）
└── tests/
    └── test_make_nai_card.py   # 离线单元测试
```

---

<a id="english"></a>

## English

**`novelai-storyboard-skill`** is a standalone, zero-bloat Agent Skill (`SKILL.md`) for **Antigravity, Claude Code, Codex, Cursor**, and other skill-compatible AI Agents. It turns story ideas or fanart concepts into validated storyboard `.json` files plus self-verified **NovelAI Diffusion V4/V5 metadata `.png` cards**.

Drag any generated `.png` (including `examples/comic_4panel.png` and `examples/single_pose.png` above) directly onto the NovelAI web interface to auto-populate Base Prompt, Undesired Content (UC), every Character Prompt box, and exact Custom `(x, y)` coordinates in one drop.

> **Showcase note**: The rendered artwork images on the right (`*_result.jpg`) were generated in NovelAI V5 after importing the metadata cards on the left and adding personal artist/style and quality tags (metadata stripped from the showcase JPGs). They illustrate layout/coordinate/dialogue fidelity rather than raw unstyled skill outputs.

### Highlights
- **Standalone & Cross-Platform**: Single-file Python CLI (`scripts/make_nai_card.py`) requiring **only `Pillow`** (PEP 723 metadata included for zero-install `uv run`).
- **Comic & Single-Image Modes**: Supports expressive manga panel layouts (one character slot per panel, concise Japanese speech bubbles) as well as multi-character single-image compositions.
- **V5 Prompting Discipline** (`references/handbook.md`): Two-layer Base/Character token budgeting, physical micro-expressions over abstract emotions, and strict `alternate hairstyle` gating.
- **Optional Visual Editing**: Uses the open `rk_storyboard_card_v1` JSON schema, which can optionally be dragged into [RKImageEditor](https://github.com/RinKiLM/RKImageEditor) if you want desktop canvas panel/coordinate editing.

### Quick Start

```bash
mkdir my-nai-storyboards && cd my-nai-storyboards
git clone https://github.com/RinKiLM/novelai-storyboard-skill.git .agents/skills/novelai-storyboard-skill
pip install pillow   # optional if using `uv run`

# Standalone CLI usage
python -X utf8 scripts/make_nai_card.py examples/comic_4panel.json -o out/comic.png
python -X utf8 scripts/make_nai_card.py examples/comic_4panel.png --inspect
```

---

## License

[MIT License](LICENSE)
