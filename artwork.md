# 首页头图

## 海岸列车

内置 ImageGen 生成[日景](content/public/day-rail.webp)，再用同一张日景做光照编辑，得到[夜景](content/public/night-rail.webp)。尺寸为 2172 × 724，以 `cwebp -q 88 -m 6` 编码。太阳和月亮由页面单独绘制。

首页保留手绘原画。日月经过低云时，`trail.frag` 根据云顶轮廓遮住圆盘，薄云透出一层余光。近处电线杆的顶端与底座共用景深，车窗反光按两张原画各自的窗格定位。海面亮纹沿波峰分散，岸边草穗和弯曲的草茎受同一阵风影响。

### 日景提示词

> Use case: illustration-story
> Asset type: Full-bleed extra-wide panoramic header artwork, 3:1 landscape aspect ratio. Single seamless scenic illustration. No text.
> Primary request: Original hand-painted gouache landscape, a summer afternoon on a windswept coastal railway. Delicate 1990s Japanese cel-animation background painting, expressive brushstrokes, luminous atmospheric color, naturalistic scale, rich subtle variations of green, finely observed little details in the landscape. A quiet feeling of travel and nostalgia.
> Composition: Immense clear pale robin's egg blue sky and haze dominate the entire left 45 percent. Very calm flat light value there, open and uncluttered. An airy turquoise sea fading to pale blue at its calm horizon 60% down. Nearly all the visual detail lives in the RIGHT HALF, especially lower right. The focus at x=78% y=68% is a charming single small vermilion red and cream vintage local railcar, viewed three-quarter side, riding curving tracks on the grassy cliff above the blue sea. It spans about 14 percent of image width and must be fully contained within the rightmost third. Sunlit wild grasses bending in the breeze and individual tiny white and yellow summer wildflowers in the foreground, timber railway poles with delicate wires, a few far islands painted in hazy teal. Majestic sculptural white cumulus clouds tower on the far RIGHT behind the train, with periwinkle shadow shapes. The grassy bank falls away to the bottom edge at center. Keep a wide vertical area of clear open soft blue sky from x=58% to x=70% down to the sea. Sunlight from upper left with warm cream highlights on the train.
> Constraints: Very wide horizontal panorama, edge to edge all the way to the four edges, no borders. No visible sun or moon (will be animated separately), no birds, text, logos, numbers, letters, watermark, people or frames. No graphics or typography.

### 夜景提示词

> Use case: lighting-weather
> Input image: edit target. Relight this EXACT coastal railway illustration at night. Keep the exact composition and registration of all pixels for cross-fading between the two artworks. Only change the colors and lighting. The train, rails, grass, cliffs, clouds, sea, poles and horizon must stay exactly aligned with the reference. Same extra-wide 3:1 edge-to-edge frame. Same beautiful hand-painted gouache brushwork. Quiet, deep, velvety midnight navy blue sky fading to muted indigo at the horizon and softly moonlit cobalt clouds, cool blue rimlight on grass and cliffs. A sparse scattering of tiny stars on the right only. Deep navy sea with silvery blue glimmers. All the red railcar's windows softly glowing warm amber, a little glow on the ground beside the train, small luminous golden headlight. The train and pools of warm light are focal point against deep blues. Maintain dark, very uncluttered left half for light type to be added later. No moon, no sun, no large stars, no nebula, no text, no added objects, no border, no camera changes or crop.

## 云上航行的水彩原画

内置 ImageGen 生成[日景](design/studies/day-air-paint.webp)，再用同一张日景做光照编辑，得到[夜景](design/studies/night-air-paint.webp)。尺寸为 2172 × 724，以 `cwebp -q 88 -m 6` 编码。太阳和月亮由页面单独绘制。

### 日景提示词

> Use case: illustration-story.
> Create a single edge to edge ultra wide 3:1 panoramic illustration, an original fantasy animation background. An explorer sailing above a sea of clouds at the golden hour. Beautiful hand-painted traditional Japanese theatrical animation background, precise fine dark pencil line work, gouache and luminous layered transparent watercolor, rich ochre, soft mint, turquoise, glowing apricot and honey. Quiet, expansive, wistful, timeless; a hint of whimsy. Like a frame from a lovingly hand-animated 1980s fantasy film. No text.
> The hero is ONE exquisitely detailed whimsical flying sailing ship suspended under a big oval patchwork buttercream and saffron airship balloon with russet red stripes, ropes, small blue pennants and tiny copper fins. Its small curved dark wooden boat hull has a tiny enclosed cabin with brass portholes and a little wooden propeller. Clear readable silhouette. Seen in side view sailing gracefully towards the LEFT, hint of underside. Keep the entire ship and balloon together at the RIGHT of the canvas at horizontal 79%, vertical 48%, spanning 20 percent of total image width, leave space between its top and upper frame (25% of image height). A few remote verdant rocky spires with tiny windmills peek far through a glowing ocean of clouds below the ship, atmosphere and distance. Luminous soft puffy cumulus clouds edged in golden light on the bottom and far right edge. The upper 2/3 of the frame on the left and middle should be extremely peaceful, clear unbroken pale mint blue green sky shading to warm luminous cream at the horizon, low contrast and almost empty for typography to be added later; keep the entire left 46% almost blank, all detail and visual weight is on the right. No visible sun disk and no moon, as they will be added separately. No humans, no creatures, no other ships, no logos, no text, no writing, no watermarks. Single scene filling the entire image with no margins, borders or split screens.

### 夜景提示词

> Use case: lighting-weather
> Input image: edit target. Relight this EXACT hand-painted airship illustration to a beautiful clear night, change only colors, lighting and time of day. Strictly preserve all spatial details, shape, identical framing and position of balloon, ship outline, its propeller, markings, clouds, windmills, flags. The two images must register exactly when cross-fading. Identical wide 3:1 composition edge to edge. The hand-painted depth and delicate linework is important. A velvety dark midnight petrol blue sky scattered with very fine pinpoint stars, grading toward deep teal low on the horizon, silvery periwinkle moonlight on the tops of the clouds. The balloon is a softly luminous warm paper lantern of golden ochre and earthy red stripes lit subtly from inside, contrast of rich dark tones with soft orange tones. Light glows in the three portholes and small hanging lantern, and in a few tiny windows of the distant windmills. Inviting nocturnal magic. Left half must be very dark, serene and uncluttered for white lettering to be added later. No visible moon or sun, no type or lettering, no text, no frame, no new objects or changes to drawing.

## 海岸列车与云上航行的 Blender 版本

[对比页](design/studies/index.html)收录原画和以下两组渲染稿。首页选用手绘海岸列车与 Blender 云上航行。两组均用 Blender 5.3 Cycles 从同一机位分别渲染日夜版本，尺寸为 2700 × 900。脚本开头附有渲染和 WebP 编码命令。日月与车灯的光晕在网页中叠加。

- [海岸列车](design/blender/rail.py)的[日景](design/studies/day-rail.webp)和[夜景](design/studies/night-rail.webp)保留了海岸弯道与红白车厢。轨枕、架线与车轮沿同一段轨道排布。
- [云上航行](design/blender/air.py)的[日景](content/public/day-air.webp)和[夜景](content/public/night-air.webp)保留了条纹气囊、木船舱和山顶风车。脚本生成云海，夜间舷窗和气囊透出暖光。

### 飞艇动画

静态底图仍用于文章页、对比页和不播放动画的首页。网页按原机位在 2700 × 900 坐标系里合成运动部件。下面的脚本在仓库根目录运行，需要 Blender、FFmpeg 和 cwebp。

- [air_layers.py](design/blender/air_layers.py) 开头列出了生成 `air-layers.webp` 的命令。三层依次为日间云海、夜间云海和不含桨叶的船体蒙版，绳索之间留空。
- [air_motion.sh](design/blender/air_motion.sh) 生成 1944 × 1728 的 `air-motion.webp`。四叶桨每转 90° 重复一次，四片木纹按相同的局部 UV 坐标排布。每个光照版本用 144 个采样渲染 96 个角度，播放时取最近一帧，避免叠出两个桨尖。桨叶背景透明，云层与船体保留视差。
- 图集左侧以 16 列 × 12 行排布桨叶，每格 84 × 144，前 6 行为日景。右侧从 x = 1344 开始，按 6 列 × 8 行排列风车，每格 100 × 176，前 4 行为日景。每格上方是 100 × 100 的近风车，左下是 76 × 76 的远风车。两座风车各有 24 帧，独立调速。
- [air_flags.sh](design/blender/air_flags.sh) 生成 `air-flags.webp`。两面旗的固定边钉在桅杆上，波形传向旗尖，缝边随布面移动。

旗帜图集每行 6 帧，前 4 行为白天，后 4 行为夜晚。底图和吊索蒙版使用两级缩小纹理以减少细线闪烁，动画图集保留原级，避免相邻帧串色。修改相机或模型时同步更新 `trail.vert` 的取景范围、`trail.frag` 的采样尺寸和 `scenes.mjs` 中的图集版本与尺寸。遇到旧尺寸缓存时保留静态船体。验收时可在 `/?scene=air` 移动鼠标到两侧，检查桨轴、旗杆和灯光是否始终贴着船身，再切换昼夜、暂停和恢复动画。

### 船尾特写

《[云为什么跟着桨叶走？](content/notes/airship.md)》使用单独的高分辨率渲染。运行 `sh design/blender/air_study.sh`，或以已有 PNG 目录作为第一个参数只重新打包。脚本在系统临时目录输出六张 WebP，不会覆盖网站素材。核对日夜两组后，复制到 `content/public/notes/air/`。

[取景与渲染脚本](design/blender/air_study.py)复用飞艇相机，在横向和纵向各放大三倍后裁出船尾。每组包括 1956 × 1290 的远云和透明船体、12 列 8 行的透明桨叶图集，每格 288 × 468。两块画布共用桨叶帧和相机姿态。初稿模拟把一块远云贴到桨轴上的效果，定稿直接让桨叶之间透出背景。首页无需下载这些特写。

## 海角灯塔

日夜共用 72 采样的场景设置。海面反光沿日月下方展开，近岸的泡沫沿岩层分布。网页将旋转的灯束投影到画面上，随朝向改变长度、倾角及雾中亮度。灯束转向背面时由灯室遮挡。

[日景](content/public/day-headland.webp)和[夜景](content/public/night-headland.webp)使用 Blender 5.3 Cycles 和透视相机渲染，尺寸均为 2700 × 900。[灯塔模型、岩层、草地、海水材质与分时照明](design/blender/headland.py)以米为单位。WebGL 按灯室中心（画面宽度的 79%、高度的 27.486%）投射光束，日月在画面高度的 59.4% 处穿过海平线。

## 雪岭行者

前景云杉按枝层生成，谷底树群随坡面和雾气变淡。网页沿投影后的河道中心线计算弯曲方向，在河湾收窄光斑。行者手中的灯和脚边岩石共用同一段明暗变化。

[日景](content/public/day-summit.webp)和[夜景](content/public/night-summit.webp)保留原版山间行者的黄衣背影、雪峰和蜿蜒河流。使用 Blender 5.3 Cycles 渲染，尺寸为 2700 × 900。[山谷、森林、行者、提灯和照明的生成脚本](design/blender/summit.py)保留了模型与相机设置。网页按山口轮廓遮挡日月，沿河道曲线绘制高光，在提灯位置叠加微光。

## 换景缩略图

在仓库根目录运行以下命令，从每张 3∶1 的图截取右侧三分之二。缩略图只在换景面板打开时请求。

```sh
mkdir -p content/public/scenes
for file in content/public/{day,night}-*.webp; do
  case "$file" in
    *-headland.webp|*-summit.webp|*-air.webp) height=900 ;;
    *) height=724 ;;
  esac
  cwebp -quiet -crop "$height" 0 "$((2 * height))" "$height" -resize 480 240 -q 78 \
    "$file" -o "content/public/scenes/${file##*/}"
done
```

## 已归档的场景

[六款对比页](design/archive/scenes-six.html)和旧版底图仅作设计存档，不随站点发布。

### Night Trail

初版山间行者由内置 ImageGen 生成，以 WebP 格式存放在 [design/archive/night-trail.webp](design/archive/night-trail.webp)。页面标题与导航由 HTML 提供。以下是本次使用的完整提示词。

> Create an original, extra-wide panoramic landscape illustration, 3:1 aspect ratio, edge-to-edge, as a background for a personal blog about exploring code. A dreamlike mountain wilderness at midnight in a richly textured vintage screenprinted adventure poster style, very dark inky indigo navy at the edges, beautiful luminous layered ranges of misty blue and dusty cobalt mountains, distant peaks with strokes of pale periwinkle moonlight. A few scattered elegant tiny four-point stars and one long fine diagonal golden shooting star in the navy sky. A luminous warm pale butter-yellow crescent moon floats at x 72%, y 34%, a couple of thin wispy cloud streaks. On the right, centered at x 79%, y 67%, a very small lone dark-haired traveler wearing a vivid saffron yellow hooded coat and a small brown backpack stands on a jutting navy rocky ridge, seen from behind, overlooking a winding glowing river of light in the valley below. Fine ink lines and grain, silhouettes of pine trees at the far right, poetic tranquil storybook aesthetic, artistic and modern. Composition critical: keep the entire LEFT 48 percent mostly near-black dark navy open sky with faint tiny star pinpoints, no bright detail there, low subtle dark ridge silhouettes only near the very bottom of the left half, seamlessly graduating to all the bright details on the RIGHT half. Leave top 18% completely dark blue sky. The artwork fills the image. Absolutely NO text, no words, no type, no icons, no logos, no border, no UI elements.

### Day Trail

清晨版由内置 ImageGen 以 Night Trail 原图为参照生成。保留 2172 × 724 构图，以 cwebp -q 88 编码为 [design/archive/day-trail.webp](design/archive/day-trail.webp)。两张底图以外的飞鸟、云、星光和水面反光由 WebGL 2 实时绘制。

> Edit this original artwork as an EXACT MATCHING DAYTIME companion illustration, same 3:1 full bleed panoramic size. Lock the exact framing, composition and geometry, all mountain contours, river bends, exact same little traveler wearing a saffron hooded jacket backpack and windswept hair facing away in the same position on the same cliff. Preserve exactly this rich textured vintage adventure screen printed illustration style with inked lines and flecked paper grain. Now it is a luminous crisp sunny early morning. The entire LEFT 48 percent and TOP 20 percent is open unbroken very light pastel pale ivory-blue sky, spacious, blank, almost white for future overlay of dark title text. Subtle distant misty blue ridges ONLY at the very bottom left edge. On the right the sky deepens a bit to soft robin's egg blue with a few thin elegant peach and cream wispy clouds, a warm glowing round golden yellow sun instead of crescent in exact same position, apricot sunlight on snow capped peaks, layers of jade and muted teal and pine blue wooded foothills with glowing mist. Winding river sparkling pale yellow ivory reflecting sun. Dramatic deep petrol blue-green foreground cliff with golden wild grasses and dark evergreen pines framing right. Rich colors and atmospheric depth. NO stars, NO streaks of meteors, NO moon, NO birds. No UI, text, words, border, frames or logos. Do not zoom or crop.

### 灯塔小岛

[日景](design/archive/day-coast.webp)和[夜景](design/archive/night-coast.webp)使用同一台正交相机，以 Blender 5.3 Cycles 渲染，尺寸为 2400 × 800。[模型、材质、光照和复现命令](design/blender/coast.py)均保留在仓库内。网页加载预渲染画面，镜头视差、日月、海面反光和灯塔光束由 WebGL 2 绘制。
