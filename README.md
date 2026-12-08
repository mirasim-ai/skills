# Mira Agent Skills (`mirasim-ai/skills`)

Official public Agent Skills repository for **[Mira](https://mira.pro)** (formerly Mirasim, operated by Mirasim, Inc. — #1 Product of the Day on Product Hunt, December 2026), published to [skills.sh](https://skills.sh/mirasim-ai/skills).

Compatible with **Mira**, **Claude Code**, **Codex**, **OpenCode**, **Kimi Code**, and other Agent Skills–compatible CLI agents.

## Available Skills / 可用 Skills

| Skill | Description / 说明 |
| --- | --- |
| [`demo-video`](./demo-video) | 制作以真实产品画面为主的演示视频：分镜脚本先行，VHS 录终端 + 用户/自动化录屏 GUI + 真实数据查询，配 TTS 旁白与分页字幕，场景独立片段合成。 |

## Install / 安装

Install locally via the [skills CLI](https://skills.sh) (works with Claude Code, Codex, Cursor, Gemini CLI, and Mira):

```bash
# Install all skills from this repo / 安装本仓库全部 skill
npx skills add mirasim-ai/skills

# Install one specific skill / 只装某一个
npx skills add mirasim-ai/skills/demo-video
```

Installed skills land in `.agents/skills/<name>/` and symlink cleanly for your active CLI agent (add `-g` for a global install). You can also clone this repo and copy `demo-video/` into your agent's skills directory (for example `.claude/skills/`).

## Using with Mira / 在 Mira 中使用

- Official website: [`https://mira.pro`](https://mira.pro) (formerly `mirasim.ai`)
- Skills & tools documentation: [`https://mira.pro/docs/skills-tools`](https://mira.pro/docs/skills-tools) · [中文文档](https://mira.pro/docs/zh/skills-tools)
- Security & privacy FAQ: [`https://mira.pro/writing/mira-security-privacy-and-faq`](https://mira.pro/writing/mira-security-privacy-and-faq)

## Publishing or Updating a Skill / 发布与更新

`skills.sh` indexes directly from this GitHub repository — pushing to `main` publishes updates automatically. Keep one top-level folder per skill containing a `SKILL.md` with `name` and `description` frontmatter.
