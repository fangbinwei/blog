# 博客维护

## 写文章

把公开文章放在 [content/](content/)。文件路径决定网址，修改旧文时保留路径大小写、`.html` 后缀和标题锚点。

```yaml
---
title: "给代理对象赋值时发生了什么"
description: "比较不同 receiver 下的拦截器调用顺序。"
category: "JavaScript"
date: "2026-12-27"
---
```

有交互演示时加 `interactive: true`。封面默认自动生成，署名和封面选项见[文章配置](.vitepress/posts.mjs)。

**归档文章仍可通过原链接访问。** 请把草稿、私密笔记和制作文件放在站点目录之外。

## 更新内容

- 应用和项目入口见[站点配置](.vitepress/theme/site.js)。更换公开素材时核对[场景配置](.vitepress/theme/scenes.mjs)或[曲目清单](scripts/tracks.json)。
- 只导入已审核的公开笔记。撤回笔记后重新导入并构建，全部移除时将 `.vitepress/notes.json` 还原为 `[]`。

```sh
node scripts/notes.mjs /path/to/public/site.json https://notes.example.org/
git diff -- .vitepress/notes.json
```

## 检查与回退

- 运行 `npm run check` 构建站点并检查[历史链接](tests/legacy.json)。用 `npm run preview` 预览。
- 修改 Pages 路由时，依次运行 `npm run pages:build` 和 `npm run pages:preview`，再在另一终端运行 `npm run pages:check`。修改 OSS 发布脚本时运行 `python3 -B -m unittest discover -s tests`。
- 发布步骤见[工作流](.github/workflows/check.yml)。需要回退时，用 `git revert` 撤销有问题的提交，重新发布并确认两端的线上检查通过。
