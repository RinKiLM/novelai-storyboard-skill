<div align="center">
  <h1>novelai-storyboard-skill</h1>
  <p><strong>Turn AI Agents into a NovelAI Diffusion V5 Storyboard &amp; Metadata PNG Card Generator</strong></p>
  <p>让 AI Agent 直接产出可拖入 NovelAI 官网的 V5 漫画分镜与多角色单图元数据 PNG 卡片</p>
  <p>
    <img src="https://img.shields.io/badge/Agent_Skill-SKILL.md-1ed760" alt="Agent Skill" />
    <img src="https://img.shields.io/badge/NovelAI-V4%20%2F%20V5-6366f1" alt="NovelAI V4/V5" />
    <img src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
    <img src="https://img.shields.io/badge/Dependency-Pillow_Only-f59e0b" alt="Pillow Only" />
    <img src="https://img.shields.io/badge/License-MIT-10b981" alt="MIT License" />
  </p>
  <p>
    <a href="#english">English</a> · <a href="#中文说明">中文说明</a>
  </p>
</div>

---

<a id="english"></a>

## English

### Why This Skill?

Creating multi-panel comics or multi-character illustrations in **NovelAI Diffusion V4/V5** usually means manually copying and pasting a Base Prompt, global Undesired Content (UC), 4–6 separate Character Prompts, and exact Custom `(x, y)` coordinates one by one.

**`novelai-storyboard-skill`** turns any `SKILL.md`-compatible AI Agent (**Antigravity, Claude Code, Codex, Cursor**, etc.) into a NovelAI V5 storyboard director with a built-in, zero-bloat metadata PNG builder:

1. Tell your Agent a scene, plot, or fanart character idea.
2. The Agent searches canonical Danbooru character tags (for fanart), designs expressive panel pacing (or single-image framing), and writes a validated `.json` storyboard card.
3. The bundled standalone script (`scripts/make_nai_card.py`, requiring **only `Pillow`**) validates the schema and generates a self-verified **NovelAI V4/V5 metadata `.png` card**.
4. **Drag the generated `.png` directly onto the NovelAI web UI** — Base Prompt, UC, every Character Prompt box, and all Custom `(x, y)` coordinates populate automatically in one drop.

### Preview (Drag These Example PNGs Directly Into NovelAI!)

<table>
  <tr>
    <td align="center" width="50%">
      <strong>4-Panel Manga Storyboard Card</strong><br />
      <a href="examples/comic_4panel.json">comic_4panel.json</a> · <a href="examples/comic_4panel.png">comic_4panel.png</a><br /><br />
      <img src="examples/comic_4panel.png" alt="4-Panel Manga Storyboard Card" width="320" />
    </td>
    <td align="center" width="50%">
      <strong>2-Character Single-Image Composition Card</strong><br />
      <a href="examples/single_pose.json">single_pose.json</a> · <a href="examples/single_pose.png">single_pose.png</a><br /><br />
      <img src="examples/single_pose.png" alt="Single-Image Composition Card" width="380" />
    </td>
  </tr>
</table>

### Features

- **Completely Standalone & Cross-Platform**: Single-file Python CLI (`scripts/make_nai_card.py`) with **only `Pillow`** as a dependency — works on Windows, macOS, and Linux, with native `python` or zero-install `uv run`.
- **Two Built-in Modes**:
  - **Comic Storyboard Mode**: Full-bleed color or monochrome manga pages, creative panel rhythm (contrast sizes, narrow close-up strips, optional panel-breaking frames), one character slot per panel, natural concise Japanese speech bubbles.
  - **Single-Image Composition Mode**: Multi-character framing, camera angles, lighting, and custom coordinates with comic tokens cleanly excluded.
- **High-Hit-Rate V5 Prompting Rules** (`references/handbook.md`): Two-layer Base/Character token discipline, physical micro-expressions instead of abstract emotion words, and strict `alternate hairstyle` gating (only for fanart hairstyle changes, never OCs or default hair).
- **Round-Trip Self-Verification**: Every generated PNG is re-opened and inspected to confirm valid NovelAI `tEXt`/`iTXt` `Comment` JSON (`v4_prompt` / `v4_negative_prompt`) before reporting success.
- **Optional Visual Editing Compatibility**: Uses the open `rk_storyboard_card_v1` JSON schema — if you ever want to visually draw/split/tweak comic panels or drag character anchors on a desktop canvas, the generated `.json` can also be dragged directly into [RKImageEditor](https://github.com/RinKiLM/RKImageEditor) (completely optional; this skill has zero dependency on it).

### Installation

Clone or copy this repository into your Agent's skills directory:

| Agent / Tool | Workspace Skill Path | Global Skill Path |
| --- | --- | --- |
| **Antigravity / Codex / Cursor** | `<workspace>/.agents/skills/novelai-storyboard-skill` | `~/.gemini/config/skills/novelai-storyboard-skill` (or `~/.agents/skills/...`) |
| **Claude Code** | `<workspace>/.claude/skills/novelai-storyboard-skill` | `~/.claude/skills/novelai-storyboard-skill` |

Example (install into a dedicated clean storyboard folder):

```bash
mkdir my-nai-storyboards && cd my-nai-storyboards
git clone https://github.com/RinKiLM/novelai-storyboard-skill.git .agents/skills/novelai-storyboard-skill
pip install pillow   # or skip if using `uv run`
```

Then simply talk to your Agent inside `my-nai-storyboards`, e.g.:
> "Create a 4-panel color manga page of two students sharing an umbrella at a rainy dusk bus stop."

### Standalone CLI Usage

You can also run the card builder directly without an agent:

```bash
# Build a verified NovelAI metadata PNG from a storyboard JSON (or Markdown / bare JSON)
python -X utf8 scripts/make_nai_card.py examples/comic_4panel.json -o out/comic.png

# Zero-install execution with uv (auto-fetches Pillow via PEP 723 metadata)
uv run scripts/make_nai_card.py examples/comic_4panel.json

# Validate JSON only without writing a PNG
python -X utf8 scripts/make_nai_card.py examples/comic_4panel.json --validate-only

# Inspect NovelAI metadata embedded in any generated card PNG
python -X utf8 scripts/make_nai_card.py examples/comic_4panel.png --inspect
```

### Repository Layout

```text
novelai-storyboard-skill/
├── SKILL.md                    # Cross-agent skill workflow
├── references/
│   └── handbook.md             # Concise NovelAI V5 comic & single-image prompting guide
├── scripts/
│   └── make_nai_card.py        # Standalone validator, inspector & metadata PNG card builder (Pillow only)
├── examples/
│   ├── comic_4panel.json / .png
│   └── single_pose.json / .png
└── tests/
    └── test_make_nai_card.py   # Offline unittest suite
```

---

<a id="中文说明"></a>

## 中文说明

### 这是什么？

在 **NovelAI Diffusion V4 / V5** 中制作多格漫画或多人构图时，最繁琐的步骤往往是把 Base Prompt、全局 UC、4–6 个角色框以及每个角色对应的 Custom `(x, y)` 坐标逐一复制粘贴进网页端。

**`novelai-storyboard-skill`** 是一个**完全独立、零重依赖**的开源 Agent Skill，适用于 **Antigravity、Claude Code、Codex、Cursor** 等所有支持 `SKILL.md` 规范的 AI Agent：

1. 直接用中文告诉 Agent 你想画的剧情、人设或同人角色；
2. Agent 自动联网核实二创角色的 Danbooru 标准标签与默认设定，构思高张力分格或单图构图，并输出规范的 `.json` 分镜卡；
3. 自动调用内置的单文件脚本 `scripts/make_nai_card.py`（**仅依赖 `Pillow`**），校验结构并生成自带坐标蓝图预览的 **NovelAI V4/V5 元数据 `.png` 分镜卡**；
4. **把生成的 `.png` 直接拖进 NovelAI 官网**，Base Prompt、UC、全部 Character Prompt 框及 Custom 坐标一次性自动填好。

> 上方英文区的两张预览图（`examples/comic_4panel.png` 与 `examples/single_pose.png`）本身就是真实生成的元数据分镜卡，下载后可直接拖入 NovelAI 官网体验导入效果。

### 核心特性

- **完全解耦、跨平台即用**：单文件 Python 脚本仅依赖 `Pillow`，支持 Windows / macOS / Linux，支持直接 `python` 运行或通过 `uv run` 免安装运行。
- **漫画分镜 + 单图构图双模式**：
  - **漫画模式**：支持彩漫 / 黑白网点漫，鼓励大小格反差、眼神/手部特写条、适度出框破格等自由节奏；严格遵守一格一人一框与自然简练的日语气泡对白规范。
  - **单图模式**：聚焦机位景别、光影与多人坐标站位，自动排除意外分格词。
- **内置 NAI V5 高命中率提示词手册**（`references/handbook.md`）：两层架构 Token 瘦身、用物理微动作替代抽象情绪词，并严格约束 `alternate hairstyle` 仅在「二创既有角色换发型」时触发。
- **内置回读自检**：每次生成 PNG 后自动重新打开校验 `Comment` JSON 与多角色槽位字段，确保拖进官网零出错。
- **可选可视化联动**：采用公开的 `rk_storyboard_card_v1` JSON 格式；如果你需要用鼠标可视化画格、刀切分格或拖拽调整角色坐标，生成的 `.json` 也可直接拖入桌面端 [RKImageEditor](https://github.com/RinKiLM/RKImageEditor) 继续编辑（完全可选，本 Skill 本身不依赖任何桌面程序）。

### 快速安装

推荐新建一个专门存放分镜卡片的干净目录，将本仓库克隆到 Agent 的技能目录即可：

```bash
mkdir novelai-storyboards && cd novelai-storyboards
# Antigravity / Codex / Cursor（Claude Code 请把 .agents 改为 .claude）
git clone https://github.com/RinKiLM/novelai-storyboard-skill.git .agents/skills/novelai-storyboard-skill

# 安装唯一依赖 Pillow（若本机有 uv，也可跳过直接用 uv run）
pip install pillow
```

安装完成后，在该目录打开 Agent 直接对话即可，例如：
> 「帮我画一页 4 格彩漫：放学后下大雨，两人在公交站躲雨，女生把透明伞递过去共撑回家。」

### 命令行单独使用

```bash
# 从分镜 JSON（也兼容 Markdown 回复或裸 JSON）一键生成 NAI 元数据 PNG
python -X utf8 scripts/make_nai_card.py examples/comic_4panel.json -o out/comic.png

# 使用 uv 免配置运行
uv run scripts/make_nai_card.py examples/comic_4panel.json

# 仅校验格式不写图
python -X utf8 scripts/make_nai_card.py examples/comic_4panel.json --validate-only

# 查看任意分镜卡 PNG 中写入的 NovelAI 元数据
python -X utf8 scripts/make_nai_card.py examples/comic_4panel.png --inspect
```

### 运行离线测试

```bash
python -X utf8 -m unittest discover -s tests -v
```

---

## License

[MIT License](LICENSE)
