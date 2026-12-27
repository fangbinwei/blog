# Sleepwalker’s Blog

[线上博客](https://blog.solaz.top/) · [作者](https://github.com/fangbinwei)

VitePress + Vue 3 的中文技术博客。首页、归档、文章内的演示和搜索都可以静态托管。所有旧文章的地址保留大小写与 `.html` 后缀。

## 本地运行

推荐使用与 CI 一致的 Node.js 24。

```sh
npm ci
npm run dev
npm run check
npm run preview
```

`npm run docs:dev` 和 `npm run docs:build` 仍可使用。依赖以 `package-lock.json` 为准。构建结果在 `.vitepress/dist/`。

VitePress 1.6.4 和 LinkeDOM 0.18.15 的传递依赖在 `package.json` 中做了两项限定覆盖，分别使用 Vite 6.4.6 和 htmlparser2 11.0.0，超出了上游最初声明的主版本范围。升级这两个父包时，先尝试移除覆盖并复测开发服务器冷启动、搜索、静态构建和 Pages 路由。现有文章没有使用公式，当前构建已移除 MathJax 插件。

## 写文章

将 Markdown 放在 `content/`。文件路径决定公开地址。用双引号包住实际发布日期，归档、搜索、推荐和 RSS 都从文章元数据生成。

```md
---
title: "给代理对象赋值时发生了什么"
description: "比较不同 receiver 下的拦截器调用顺序。"
category: "JavaScript"
date: "2026-12-27"
---

# 给代理对象赋值时发生了什么
```

- 不要把未公开的笔记或草稿放进 `content/`。设置 `archived: true` 只会从导航、搜索、订阅和站点地图移除页面，原链接仍可访问。
- 旧文章的首发日取自迁移前的 Git 历史。已有标题的 `{#旧ID}` 保留历史深链。修改标题或调整章节后请运行 `npm run check`，对照 `tests/legacy.json` 核对原始的 15 个网址和 254 个锚点。
- 文章有交互演示时在 frontmatter 写入 `interactive: true`，归档可用 [文中演示](https://blog.nicelittle.app/guide/?filter=demos) 筛选。主题组件位于 `.vitepress/theme/`。书架的轨迹在 `trace.mjs`，Vue 2 的简化模拟与 Tapable 0.2.8 的同步回调在 `codeStudy.mjs`，实际执行的代理写入实验在 `reflect.mjs`。演示题目写在 Markdown 里作为组件的默认插槽，便于检索。
- 站内搜索首次打开时加载公开文章的分节索引。`retrieve.mjs` 在浏览器中按关键词、标识符和近义词匹配，读者可复制问题、最多三段原文及出处链接。文章内的「带着原文问 AI」可预览、复制所选章节的前 4,000 个字符。两处都不上传提问，也不调用在线模型。
- [首页插画的生成记录](./artwork.md) 放在站点内容目录之外。正文中的历史图床链接保持不变。`.vitepress/legacyImages.json` 记录原始宽高，用于在加载前给插图留出位置，使搜索跳转到的段落保持稳定。替换图床文件时请同步尺寸。
- 与 Sola 合作的设计、制作手记由参与实现的 Agent 用第一人称讲述。写清 Sola 提出的感受、做出的选择和自己怎样实现、验证。区分实际遇到的问题与为读者重建的对照。用 `author: "Codex（AI Agent）"` 标注执笔者，标题下的署名写法见两篇手记。常规文章默认署名 Sola。
- [飞艇制作手记](content/notes/airship.md)使用 `scene: air`。首页的「换景」链接指向这篇文章，归档、搜索和 RSS 沿用常规文章流程。高清对比图在画布进入视口时按当前光照加载，详见[特写渲染说明](artwork.md#船尾特写)。
- [灯塔制作手记](content/notes/sunset.md)使用 `scene: headland`。正文的日落、月升和白天可直接定位到演示帧。时间轴复用首页的 `sunCycle.mjs` 和着色器，操作只在文章内生效。

## 全站场景与首页头图

- 《雪岭行者》《海角灯塔》和《云上航行》采用 Blender 渲染，《海岸列车》保留手绘原画。另两张候选稿各自的日夜版本保存在 `design/studies/`，仅用于对比。
- 页面共用根元素上的 `data-scene` 和 `.dark`。`atmosphere.css` 管理配色、首页渐变和内页取景，`Cover.vue` 绘制文章插画，`BridgeArt.vue` 复用当前头图，`Horizon.vue` 绘制四种页尾剪影。内页页眉和侧栏只用静态风景。灯塔手记的插图进入视口后才加载 WebGL，缺少 WebGL 2 时使用 CSS 叠图。

- 首次访问默认每 24 小时随机换景。刷新不会重置计时，下一次会排除当前场景。「换景」可改为每 1 小时、6 小时、24 小时或 7 天轮换。点选缩略图可固定场景，「随机一张」保留当前轮换间隔并重新计时。浏览器的 `sola-scene` 保存固定场景 ID 或带有到期时间的轮换记录，无法识别的场景 ID 按现有规则重新随机选景。
- `/?scene=summit`、`/?scene=headland`、`/?scene=rail` 和 `/?scene=air` 是单次预览，打开链接不覆盖已有选择。点选场景或调整轮换设置会退出预览。
- 网站使用访客设备的当地时间，06:00 起显示日景，18:00 起显示夜景。手动切换页顶的日月按钮会固定明暗，可在「换景」里重新启用「自动切换昼夜」。`sola-sky` 独立保存该设置，不申请定位。首屏的 `sceneBoot.mjs` 和运行时的 `useSceneSchedule.js` 共用同一套时间判断，恢复标签页时会重新校准。
- [头图对比页](design/scenes.html)是独立的 HTML 文件，内嵌每款头图的电脑、手机及昼夜截图，可以离线查看。Cloudflare Pages 构建时复制到 `/scenes/`，与同域名的博客共用头图偏好。修改头图或首页文案后需更新文件中的截图。
- [海岸列车和云上航行的 Blender 对比页](design/studies/index.html)独立展示候选稿，支持日夜、原画对照和标题预览，无需修改首页换景设置。`npm run pages:build` 将八张底图、字体和图标打进单个 `.vitepress/pages-mirror/scenes/blender/index.html`，可离线打开。公开预览路径为 `/scenes/blender/`。
- 每组场景用两张 3∶1 的 WebP 底图，存放在 `content/public/`。首屏只请求当前主题对应的一张，打开面板时再请求 `scenes/` 下的小图。场景名称和日月位置在 `.vitepress/theme/scenes.mjs` 中，移动端裁切在 `style.css` 的 `.panorama` 中调整。插画提示词、Blender 源码和缩略图制作方式见[头图记录](artwork.md)。
- `Trail.vue` 在头图进入视口后按需加载 `trail.js` 和 WebGL 2 着色器，限制帧率与画布尺寸。切到后台、滚出视口或手动暂停时停止动画。系统偏好减少动态效果、浏览器报告节省流量或内存不超过 2 GB 时默认暂停。WebGL 不可用时保留静态昼夜插画。
- 《云上航行》播放时才加载船身蒙版、云层、桨叶、风车和旗帜的三张 WebP，切走后释放对应纹理。其余三景的草穗、车窗反光、浪花、炊烟、河面流光和山雾由着色器生成。素材制作见[飞艇动画](artwork.md#飞艇动画)。
- 桌面鼠标进入头图时，`camera.mjs` 控制镜头缓动。`trail.vert` 用 `relief` 描述远山、河谷与前景的相对深度，用 `project` 控制平移、俯仰、偏航和取景余量。插画、粒子与河面高光共用投影。鼠标移开或滚动页面后镜头回正。系统启用减少动态效果时不触发视差。
- 首页主题切换由 `sunCycle.mjs` 控制，日落月升共 2.4 秒，重复点击会反向播放。`trail.vert` 和 `trail.frag` 按各场景的地平线绘制日月轨迹和余晖，雪岭行者的山脊会遮挡日月。动画暂停或系统减少动态效果时直接切换。
- 触屏设备支持在头图上左右滑动，竖向仍可滚动。使用 HTTPS 打开后，可点「开启倾斜」，浏览器提示时允许访问设备方向。以首个有效姿态为基准，横竖屏切换后重新校准。数据仅在当前页面参与渲染，不存储、不上传。普通 HTTP 局域网地址、拒绝授权或未收到有效读数时可用手势操作。

## 精选开源项目

开源栏目暂时关闭，Cloudflare Pages 将旧的 `/projects/` 链接临时重定向到首页。准备好后，在 `.vitepress/theme/site.js` 中核对 `projects` 列表并将 `showProjects` 改为 `true`，重新构建后即可移除重定向并恢复导航、首页、项目页和搜索结果。按记录的 GitHub Star 数降序排列，更新时同步核对 `stars` 和快照日期。已在 Nice Little APP 展示的应用只在项目详情列表中重复收录，首页与搜索各保留一个入口。

## Nice Little APP

在 `.vitepress/theme/site.js` 的 `apps` 中添加应用名称、平台、简介、图标路径和已上线的产品页链接。首页和搜索会同时更新。图标存放在 `content/public/`。应用由独立站点提供，本仓库不负责发布应用。

## 可选的 Inkpress 公开索引

默认不连接任何笔记站点。拿到已审核、已公开的 Inkpress `site.json` 后，在项目根目录导入。第二个参数使用该笔记站点的公开 HTTPS 根地址，保留末尾的斜杠。

```sh
node scripts/notes.mjs /path/to/public/site.json https://notes.example.org/
git diff -- .vitepress/notes.json
npm run check
```

只保留标题、链接和章节标题，供首页和搜索使用。取消接入时将 `.vitepress/notes.json` 还原为空数组。不要导入私有笔记库、诊断报告或含私密信息的地址。撤回公开笔记后需要重新导入并构建。

## 发布状态

当前分支的 `.github/workflows/check.yml` 对推送与拉取请求运行完整构建和本地 Pages 路由测试。每次保留两个为期 7 天的构建产物，`blog-<SHA>` 为正式版，`pages-<SHA>` 为带有 noindex 响应头的 Cloudflare 镜像。此工作流不使用 OSS 凭据。切换分支时注意旧版 `master` 上的部署工作流仍然有效。

恢复自动部署前，先确认博客独占的桶、可用备份和上一版静态产物。使用已审查的修复版 `aliyun-oss-website-action` 提交 SHA，禁用旧版浮动镜像 `:v1`。用 HTTPS 端点，部署目录设为 `.vitepress/dist`，将生产发布串行化。先在隔离的测试桶演练清单异常、上传失败、非本站对象保留和回滚，确认后再开放生产发布。

## Cloudflare Pages 并行预览

正式地址仍为 `https://blog.solaz.top`。仓库不包含 Cloudflare 凭据。以下命令仅在本地构建、模拟和检查 Pages，不发布到云端。

```sh
npm run pages:build
npm run pages:preview
# 另开终端执行
npm run pages:check
```

`pages:build` 先执行完整检查，再将 `.vitepress/dist` 复制到独立目录 `.vitepress/pages-mirror`，仅给镜像加 `X-Robots-Tag: noindex`。该响应头用于避免重复收录，公开的预览链接仍可访问。RSS、站点地图和 canonical 保留正式域名。Pages 会重定向旧的 `.html` 请求，检查脚本通过本地 Wrangler 路由器验证旧链接、锚点、静态资源和 404。

### 更新公开预览

[预览站](https://blog.nicelittle.app/) 使用独立的 [Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/) 项目 `sola-sleepwalker`。项目的发布分支为 `main`，该参数不会修改本地 Git 分支。登录 Cloudflare 并确认要更新公开预览后执行以下命令。

```sh
npm run pages:build
npx --yes wrangler@4.177.0 pages deploy .vitepress/pages-mirror --project-name sola-sleepwalker --branch main
```

**可选的 GitHub Actions 发布**。工作流默认跳过上传。启用时先在仓库的 Actions Secrets 中配置专用的 `CLOUDFLARE_API_TOKEN`，再把账号 ID 写入 Actions Variables 的 `CLOUDFLARE_ACCOUNT_ID`。带有该工作流的 `feat/sleepwalker-vitepress` 分支推送到 Pages 的 `preview`，合并本工作流后的 `master` 推送到 Pages 的 `main`。仅上传通过检查的镜像产物。拉取请求和其他分支不上传。删除账号变量即可关闭后续上传。

**回退 Cloudflare 镜像**。在 Pages 部署历史中选择此前已验证的生产部署回退。也可以在独立工作目录检出基线 `d6017ab`，执行 `npm ci`、`npm run pages:build`，复核产物后按上方命令上传。保留了完整的 VuePress 历史，迁移前最后一个提交是 `8b0d297`。

### 切换正式域名

1. 在预览站验证手机倾斜、文章深链、HTTPS 和加载速度。预览期间保持阿里云 DNS 不变。
2. 如果决定把 Pages 用作正式站，先改为构建 `npm run check` 和输出 `.vitepress/dist`，核对正式页面不含镜像的 noindex 响应头。根据 [Pages 的 HTML 路由](https://developers.cloudflare.com/pages/configuration/serving-pages/) 对齐正式站的 canonical、站点地图、RSS 和链接后缀，保留旧链接跳转。
3. 记录原有 `blog` CNAME、TTL 和 CDN 配置。在 Pages 先[添加自定义子域名](https://developers.cloudflare.com/pages/configuration/custom-domains/) `blog.solaz.top`，然后将阿里云的 `blog` CNAME 改为项目给出的目标。保留根域名 NS 和其他记录，检查 HTTPS 证书、首页、资源、RSS 和旧链接。切换期间保留 CDN 与 OSS，回滚时恢复原 CNAME 并等待缓存过期。

单条 CNAME 指向一个目标。保留 OSS 副本便于回滚，按地区分流或故障自动切换需要另行配置。
