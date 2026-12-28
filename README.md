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

### 文章封面

首页只为最新五篇文章展示 SVG 封面。正常写文章即可自动配图，白天、黄昏和夜晚共用同一构图。想选定主题或换一版构图，可在文章开头的元数据中加入以下配置，两项也可单独填写。

```yaml
cover:
  theme: lake
  seed: 1024
```

封面优先采用 `cover.theme`，其次看 `scene`，最后按文章分类选择。

- `scene` 中的 `air`、`headland`、`rail`、`summit` 分别对应 `air`、`headland`、`bridge`、`ridges`。现有两篇制作手记用 `cover: original` 保留飞艇和灯塔的专属插画。新增同场景的文章省略 `cover` 就会自动生成新构图。
- Vue 对应 `lake`，JavaScript 对应 `reflection`，算法对应 `stars`，工程化、webpack 和 Node.js 对应 `bridge`，AI 对应 `air`，随笔和其他分类对应 `cabin`。

`cover.seed` 接受非空字符串或安全整数（包括 0），默认使用文章路径。主题与种子相同时，改标题不影响构图。迁移文章时可用 `seed: "/notes/example.html"` 保留原路径，注意大小写和 `.html` 后缀。

## 全站场景与首页头图

- 页眉的手写 S 取自 [mark.svg](content/public/mark.svg) 的 `#sola`。浏览器标签页使用同一文件中单独绘制的小尺寸版本。更新图标时同步递增 `.vitepress/theme/site.js` 的版本号。首页与试听页共用 [Signature.vue](.vitepress/theme/Signature.vue) 中的 `sola` 签名，图标和 Blender 对比页在构建时复用这份签名。
- 页眉的音符通往[音乐试听页](https://blog.solaz.top/listen/)，沿用当前场景和光照，自动轮换和本地时间照常生效。若从预览链接进入，音符只会带上有效的 `scene` 和 `sky` 参数。试听页收录用 Sound 生成的原创曲目《潮汐之间》和《湖畔晨光》。点播放才加载 MP3，播放时切歌从新曲开头继续，暂停时选曲保持暂停。可分享 `/listen/?track=morning-light&scene=rail` 等链接。试听时换景不改首页轮换。
- 播放器与两端发布校验共用 [曲目清单](scripts/tracks.json)。每首曲目对应 `content/public/music/<id>.mp3` 和 `.vitepress/theme/waveforms/<id>.json`，波形来自解码后 768 段均方根振幅，按最高值归一化至 0–100。验证音频拖动请用 `npm run build` 和 `npm run preview`，本地 Wrangler 预览服务会忽略字节范围请求。
- 《雪岭行者》《海角灯塔》和《云上航行》采用 Blender 渲染，《海岸列车》保留手绘原画。另两张候选稿各自的日夜版本保存在 `design/studies/`，仅用于对比。
- 根元素的 `data-scene` 指定场景，`data-sky` 指定光照（`day`、`dusk` 或 `night`），只有夜晚启用 `.dark`。`atmosphere.css` 管理配色、首页渐变和内页取景，`Cover.vue` 绘制文章插画，`BridgeArt.vue` 复用当前头图，`Horizon.vue` 绘制四种页尾剪影。内页页眉和侧栏只用静态风景。灯塔手记的插图进入视口后才加载 WebGL，缺少 WebGL 2 时使用 CSS 叠图。
- 首次访问默认每 24 小时随机换景。刷新不会重置计时，下一次会排除当前场景。「换景」可改为每 1 小时、6 小时、24 小时或 7 天轮换。点选缩略图可固定场景，「随机一张」保留当前轮换间隔并重新计时。浏览器的 `sola-scene` 保存固定场景 ID 或带有到期时间的轮换记录，无法识别的场景 ID 按现有规则重新随机选景。
- `/?scene=summit`、`/?scene=headland`、`/?scene=rail` 和 `/?scene=air` 是单次预览，打开链接不覆盖已有选择。点选场景或调整轮换设置会退出预览。
- 光照按设备当地时间切换，06:00 进入白天，17:00 进入黄昏，19:00 进入夜晚。首屏和运行时共用 `resolveSky`，恢复标签页时会重新校准。无需定位权限。
- 点页顶按钮按「白天 → 黄昏 → 夜晚 → 白天」循环。默认的临时选择可跨刷新保留，到下一个分界点自动失效。切回当前时段即可提前取消。也可以在「换景」里直接选择白天、黄昏或夜晚，关闭「跟随当地时间」即可长期固定。`sola-sky` 独立保存光照偏好，旧版未带到期时间的手动选择按临时选择处理。
- 在链接上加 `?sky=dusk` 可随时预览黄昏，不覆盖读者的光照偏好。例如 [海角灯塔的黄昏](https://blog.solaz.top/?scene=headland&sky=dusk) 同时指定了场景和光照。页顶手动切换光照后退出光照预览。
- [图标对比模板](design/marks.html)在 `npm run pages:build` 时生成独立的 `.vitepress/pages-mirror/marks/index.html`。可在 [Cloudflare 预览页](https://blog.nicelittle.app/marks/) 切换图标和昼夜、下载到本地。对比页使用静态风景，不读写博客的场景偏好。
- [头图对比页](design/scenes.html)是独立的 HTML 文件，内嵌每款头图的电脑、手机及昼夜截图，可以离线查看。Cloudflare Pages 构建时复制到 `/scenes/`，与同域名的博客共用头图偏好。修改头图或首页文案后需更新文件中的截图。
- [海岸列车和云上航行的 Blender 对比页](design/studies/index.html)独立展示候选稿，支持日夜、原画对照和标题预览，无需修改首页换景设置。`npm run pages:build` 将八张底图、字体和图标打进单个 `.vitepress/pages-mirror/scenes/blender/index.html`，可离线打开。公开预览路径为 `/scenes/blender/`。
- 每组场景在 `content/public/` 中有白天、黄昏、夜晚三张 3∶1 的 WebP 底图。`sceneImage()` 生成底图和 `scenes/` 下的缩略图地址。首屏先显示当前时段的底图，WebGL 按动画需要加载纹理，打开换景面板时再请求缩略图。场景名称和日月位置在 `.vitepress/theme/scenes.mjs` 中，移动端裁切在 `style.css` 的 `.panorama` 中调整。插画提示词、Blender 源码和缩略图制作方式见[头图记录](artwork.md)。
- 构建时，[签名脚本](scripts/sign-panoramas.mjs)把手写 [fbw](design/fbw.svg) 合入四个场景的白天、黄昏和夜晚发布图。落款分别在灯塔两扇窗之间、山岩、飞艇船壳和列车侧面。`content/public/` 保留未落款的原稿和缩略图，开发服务器用于制作原稿，`npm run build` 后用 `npm run preview` 查看发布效果。替换底图时核对落款坐标，并同步更新 `sceneImage()` 与两份样式表的版本号。
- 发布前会检查 OSS 和 Pages 两套产物，拦截常见的建模文件、Python 脚本和源码映射。浏览器端仍可查看图片和 WebGL 动画代码。灯塔的视差由 216 × 72 格的平面网格近似实现，深度由着色器按画面位置估算。Blender 建模脚本保存在公开仓库的 `design/blender/`。
- `Trail.vue` 在头图进入视口后按需加载 `trail.js` 和 WebGL 2 着色器，限制帧率与画布尺寸。切到后台、滚出视口或手动暂停时停止动画。系统偏好减少动态效果、浏览器报告节省流量或内存不超过 2 GB 时默认暂停。WebGL 不可用时保留对应时段的静态插画。
- 《云上航行》播放时才加载船身蒙版、云层、桨叶、风车和旗帜的三张 WebP，切走后释放对应纹理。其余三景的草穗、车窗反光、浪花、炊烟、河面流光和山雾由着色器生成。素材制作见[飞艇动画](artwork.md#飞艇动画)。
- 桌面鼠标进入头图时，`camera.mjs` 控制镜头缓动。`trail.vert` 用 `relief` 描述远山、河谷与前景的相对深度，用 `project` 控制平移、俯仰、偏航和取景余量。插画、粒子与河面高光共用投影。鼠标移开或滚动页面后镜头回正。系统启用减少动态效果时不触发视差。
- 调整黄昏着色器后，启动 `npm run dev`，使用已安装 Playwright 和 Chromium 的开发环境运行 `node scripts/render-dusk.mjs http://127.0.0.1:5173 /path/to/playwright-core`，按实际端口和模块位置替换参数。此工具沿用站点的 WebGL 日落轨迹，只保留底图与日轮，生成四张黄昏底图和缩略图，无需额外构建依赖。
- 首页通过 `sunCycle.mjs` 控制日月轨迹。白天、黄昏、夜晚分别停在进度 0、0.26 和 1，途中切换会从当前帧继续移向新目标。`trail.vert` 和 `trail.frag` 按各场景的地平线绘制日月轨迹和余晖，雪岭行者的山脊会遮挡日月。动画暂停或系统减少动态效果时直接切换。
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

## 自动发布

[Check blog](https://github.com/fangbinwei/blog/actions/workflows/check.yml) 对推送和 PR 运行构建、单元测试、静态检查和 Pages 路由验证。检查通过后保留两份产物 7 天。生产环境只允许 `master` 分支，生产任务串行执行，并拒绝发布落后于远端分支的构建。推送到其他分支只做检查。

| 站点 | 发布目录 | 构建产物 | 收录 |
| --- | --- | --- | --- |
| [阿里云 OSS 主站](https://blog.solaz.top/) | `.vitepress/dist` | `blog-<SHA>` | canonical 和 RSS 使用主域名 |
| [Cloudflare Pages 镜像](https://blog.nicelittle.app/) | `.vitepress/pages-mirror` | `pages-<SHA>` | 响应头设为 noindex |

- 仓库变量 `BLOG_PUBLISH=true` 开启发布。清除或关闭该变量可以暂停后续发布，检查继续执行。仅 `master` 推送或手动从 `master` 运行工作流时才会发布。手动运行可指定 `both`、`oss` 或 `pages`，用于单独重试某一端。
- 生产任务使用已验证的构建产物。先预检 OSS，再更新并验证 Pages，最后上传 OSS 并检查主域名。两端的检查均覆盖 HTML、脚本、样式、三个时段的底图和缩略图、订阅、站点地图和收录标记。跨平台切换期间两端可能短暂不同步。若 CDN 仍在返回旧文件，先对照源站和构建产物，再决定是否刷新缓存。
- OSS 使用仓库现有密钥 `ACCESS_KEY_ID` 和 `ACCESS_KEY_SECRET`。脚本只使用杭州区域的 HTTPS 端点，对 `solaz` 桶进行 GetObject 和 PutObject。建议使用限定博客对象范围的专用 RAM 身份。发布无需列桶、删除或修改访问控制的权限。
- Cloudflare 使用 `production` 环境变量 `CLOUDFLARE_ACCOUNT_ID` 和环境密钥 `CLOUDFLARE_API_TOKEN`。令牌仅授予账户级 Pages Write，工作流固定发布到 `sola-sleepwalker` 的 `main`。首次配置的令牌于 2027-12-27 到期，提前在 Cloudflare 和 GitHub 环境中轮换。

### OSS 迁移与回退

`scripts/publish_oss.py` 默认只读。安装 `alibabacloud-oss-v2==1.4.2` 后可运行 `python3 scripts/publish_oss.py --anonymous` 对公开对象预检。CI 使用锁定的 Linux 依赖。运行 `python3 -B -m unittest discover -s tests` 在内存中测试只读预检、冲突拦截、写入顺序和失败恢复。

首次发布只允许替换与 `scripts/vuepress-20260325.json` 摘要相符的旧版 HTML。后续发布只更新带有本站标记的对象或仍匹配旧版摘要的页面。所有待写路径先完成检查，先写资源，最后写首页，逐个回读。新对象禁止覆盖。脚本保留历史资源和无关文件，旧客户端可继续使用缓存链接。

写入异常时，脚本尝试还原本次已替换的旧对象，并保留新资源。进程被强制终止或上线后才发现问题时，检查两端当前版本，回退相关代码提交并正常推送到 `master`。需要恢复最初的 VuePress 时，先暂停自动发布，使用迁移前备份清单校验旧文件，恢复 18 个 HTML 页面，最后恢复首页。不要重新启用旧的 Docker 部署工作流。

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

**回退 Cloudflare 镜像**。在 Pages 部署历史中选择此前已验证的生产部署回退。也可以在独立工作目录检出此前已验证的提交，执行 `npm ci`、`npm run pages:build`，复核产物后按上方命令上传。保留了完整的 VuePress 历史，迁移前最后一个提交是 `8b0d297`。

### 切换正式域名

1. 在预览站验证手机倾斜、文章深链、HTTPS 和加载速度。预览期间保持阿里云 DNS 不变。
2. 如果决定把 Pages 用作正式站，先改为构建 `npm run check` 和输出 `.vitepress/dist`，核对正式页面不含镜像的 noindex 响应头。根据 [Pages 的 HTML 路由](https://developers.cloudflare.com/pages/configuration/serving-pages/) 对齐正式站的 canonical、站点地图、RSS 和链接后缀，保留旧链接跳转。
3. 记录原有 `blog` CNAME、TTL 和 CDN 配置。在 Pages 先[添加自定义子域名](https://developers.cloudflare.com/pages/configuration/custom-domains/) `blog.solaz.top`，然后将阿里云的 `blog` CNAME 改为项目给出的目标。保留根域名 NS 和其他记录，检查 HTTPS 证书、首页、资源、RSS 和旧链接。切换期间保留 CDN 与 OSS，回滚时恢复原 CNAME 并等待缓存过期。

单条 CNAME 指向一个目标。保留 OSS 副本便于回滚，按地区分流或故障自动切换需要另行配置。
