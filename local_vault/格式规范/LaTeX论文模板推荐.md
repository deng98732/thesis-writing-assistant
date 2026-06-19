---
title: LaTeX论文模板推荐 — 从入门到精通
source: web
author: 论文写作助手
updated: 2026-06-06
tags: [LaTeX, 模板, 学位论文, 排版]
paper_type: 学位论文
审核状态: 人工审核
---

# LaTeX论文模板推荐

## 为什么用LaTeX？
- 数学公式完美渲染
- 自动生成目录/图表索引/参考文献
- 格式统一，不用和Word样式搏斗
- 版本管理友好（纯文本，可用Git）

## 高校官方模板

| 学校 | 模板 | GitHub Stars |
|------|------|-------------|
| 清华大学 | thuthesis | 4,000+ |
| 中国科学院大学 | ucasthesis | 3,500+ |
| 浙江大学 | zjuthesis | 2,800+ |
| 上海交通大学 | SJTUThesis | 2,500+ |
| 中国科学技术大学 | ustcthesis | 1,200+ |

## 快速上手三步

### 1. 安装LaTeX发行版
- **Windows**: TeX Live 或 MiKTeX
- **Mac**: MacTeX
- **Linux**: `sudo apt install texlive-full`
- **在线**: Overleaf（免安装，推荐新手）

### 2. 下载模板
```bash
git clone https://github.com/tuna/thuthesis.git
cd thuthesis
```

### 3. 开始写作
- 编辑 `data/` 目录下的个人信息
- 在 `chapters/` 下写各章节
- 运行 `make` 编译生成PDF

## AI Prompt 模板
```
请帮我用LaTeX写一段包含以下内容的学术段落：
- 内容：{内容}
- 要求：包含数学公式或表格
- 模板：{高校}学位论文模板
```

> 提示：Overleaf 支持在线协作和AI辅助写作（Writefull集成）
