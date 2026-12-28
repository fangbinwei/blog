# 博客维护

## 写文章

把可以公开的 Markdown 放在 [content/](content/)。文件路径决定网址。保留已有路径的大小写、`.html` 后缀和标题中的旧锚点，`npm run check` 会检查[历史链接](tests/legacy.json)。

```yaml
---
title: "给代理对象赋值时发生了什么"
description: "比较不同 receiver 下的拦截器调用顺序。"
category: "JavaScript"
date: "2026-12-27"
---
```

- 文章默认署名 Sola。合作制作手记由参与实现的 Agent 用第一人称写，标注 `author: "Codex（AI Agent）"`，区分实际过程和为读者重建的对照。参见[飞艇手记](content/notes/airship.md)。
- 有交互演示时加 `interactive: true`。封面自动生成，需要指定构图时使用 `cover.theme` 和 `cover.seed`。迁移文章可用原路径作种子。详见[文章配置](.vitepress/posts.mjs)。
- **`archived: true` 的页面仍可通过原链接访问。** 私密笔记和未发布的草稿请放在站点目录之外。

## 接入内容

- 应用、开源项目及显示开关由[站点配置](.vitepress/theme/site.js)管理。更换站点图标时同步检查 [SVG](content/public/mark.svg)、[浏览器图标](content/public/favicon.ico) 和[手机主屏幕图标](content/public/apple-touch-icon.png)，递增配置中的 `iconVersion`。替换旧图床文件时核对[图片尺寸](.vitepress/legacyImages.json)。
- 只导入已审核的 Inkpress 公开索引。撤回笔记后重新导入并构建，完全移除时把 `.vitepress/notes.json` 还原为空数组。

```sh
node scripts/notes.mjs /path/to/public/site.json https://notes.example.org/
git diff -- .vitepress/notes.json
npm run check
```

## 更换素材

- 将已确认可公开的成品放入 `content/public/`。[场景配置](.vitepress/theme/scenes.mjs)管理日月轨迹和图片地址。更换头图时核对缩略图、资源版本和[成品校验值](tests/panoramas.json)，用 [`?scene=headland&sky=dusk`](https://blog.solaz.top/?scene=headland&sky=dusk) 预览指定光照。
- [曲目清单](scripts/tracks.json)中的每个 ID 对应 `content/public/music/<id>.mp3` 和 `.vitepress/theme/waveforms/<id>.json`。用 `npm run preview` 测试拖动进度，本地 Wrangler 可能忽略范围请求。

## 检查和发布

- 升级 VitePress 或 LinkeDOM 时先尝试移除 [package.json](package.json) 中对应的 `overrides`，复测冷启动、搜索、构建和 Pages 路由。
- 本地运行 `npm run pages:build`、`npm run pages:preview`，再开一个终端执行 `npm run pages:check`。测试 [OSS 发布脚本](scripts/publish_oss.py)用 `python3 -B -m unittest discover -s tests`。
- [发布工作流](.github/workflows/check.yml)在 `BLOG_PUBLISH=true` 时从 `master` 发布。先预检 OSS，再发布并验证 [Pages 镜像](https://blog.nicelittle.app/)，最后更新 [OSS 主站](https://blog.solaz.top/)。镜像带有 `noindex`，主站使用 `.vitepress/dist`。单端重试可在 [Actions](https://github.com/fangbinwei/blog/actions/workflows/check.yml) 手动选择 `pages` 或 `oss`。
- [旧域名](https://blog.fangbinwei.cn/)由 GitHub Pages 的 `gh-pages` 分支提供静态跳转。主站发布不更新这个分支。迁移域名前先核对旧文章链接和章节定位。
- OSS 凭据仅需目标对象的读写权限。Cloudflare 的 Pages Write 涵盖账户下所有 Pages 项目，首次配置的令牌于 2027-12-27 到期。请提前在 Cloudflare 和 GitHub 的 `production` 环境轮换。

## 回退

1. 对照失败的工作流、构建产物与两个域名的实际内容。可关闭仓库变量 `BLOG_PUBLISH` 暂停后续发布。遇到旧文件先核对源站和 CDN 缓存。
2. 在 Git 中用 `git revert` 撤销有问题的提交。确认发布已开启后，经 `master` 重新发布并验证两端。紧急情况下可在 Pages 部署历史中先恢复已验证的版本。
3. 若需恢复迁移前的 VuePress，先暂停自动发布，按[迁移清单](scripts/vuepress-20260325.json)核对备份，最后恢复首页。迁移前的提交为 `8b0d297`。保留原始资源，勿重新启用旧的 Docker 部署。
