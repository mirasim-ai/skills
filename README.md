# skills

Public repository for Agent Skills, published to [skills.sh](https://skills.sh/mirofish-ai/skills).

## 可用 skills

| Skill | 说明 |
| --- | --- |
| [`demo-video`](./demo-video) | 制作以真实产品画面为主的演示视频：分镜脚本先行，VHS 录终端 + 用户/自动化录屏 GUI + 真实数据查询，配 TTS 旁白与分页字幕，场景独立片段合成。 |

## 安装

用 [skills CLI](https://skills.sh) 一键安装到本地（支持 Claude Code、Cursor、Codex、Gemini CLI 等）：

```bash
# 安装本仓库全部 skill
npx skills add mirofish-ai/skills

# 只装某一个
npx skills add mirofish-ai/skills/demo-video
```

安装后 skill 会落到 `.agents/skills/<name>/`，并按当前 agent 建好软链。加 `-g` 装成全局 skill。

也可手动安装：克隆本仓库，把 `demo-video/` 目录整个拷进你项目的 skills 目录
（Claude Code 为 `.claude/skills/`）即可。

## 发布 / 更新 skill 到 skills.sh

skills.sh 直接从本 GitHub 仓库索引，**不需要单独上传**——推到 `main` 即完成发布。

1. **放置目录**：每个 skill 一个顶层目录，内含 `SKILL.md`（flat layout）：

   ```
   skills/
   ├── demo-video/
   │   ├── SKILL.md          # 必需，frontmatter 含 name + description
   │   ├── scripts/
   │   ├── templates/
   │   └── ...
   └── <your-skill>/
       └── SKILL.md
   ```

   `SKILL.md` 顶部 frontmatter 必须有 `name` 和 `description`（description 决定何时被触发，要写清触发场景）。

2. **只提交源文件**：不要把 `.venv/`、`__pycache__/`、`.DS_Store` 等提交进来
   （setup 脚本会在使用方本地重建）。

3. **提交并推送**：

   ```bash
   git add <your-skill>
   git commit -m "Add <your-skill> skill"
   git push origin main
   ```

4. **验证可解析**（CLI 会克隆仓库并列出识别到的 skill）：

   ```bash
   npx skills add mirofish-ai/skills   # 应显示 "Found N skill(s)"
   ```

推送后即可通过 `skills.sh/mirofish-ai/skills` 与 `npx skills add mirofish-ai/skills` 使用。
skills.sh 目录页的收录展示可能有短暂延迟，但 `npx skills add` 立即生效。
