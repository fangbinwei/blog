export const github = 'https://github.com/fangbinwei'
export const iconVersion = '?v=4'
export const mark = '/mark.svg' + iconVersion
export const guide = '/Algorithm/LeetCode/top100/leetcode-hot-100-guide.html'
const screenBridge = {
  title: 'ScreenBridge',
  repo: 'ScreenBridge',
  platform: 'macOS',
  icon: '/screenbridge.png',
  url: 'https://screenbridge.nicelittle.app/zh-Hans/',
  description: '两块屏幕大小不同，鼠标也能沿直线滑过去，不再突然跳高或掉下去。'
}

export const apps = [screenBridge]

// Opt in individually after review. Star counts are a local snapshot (2026-12-27).
const showProjects = false
export const projects = showProjects
  ? [
      {
        repo: 'aliyun-oss-uploader',
        title: 'Aliyun OSS Uploader',
        platform: 'VS Code 扩展',
        description: '在 VS Code 里把图片上传到阿里云 OSS，直接在 Markdown 中插入图片链接。',
        language: 'TypeScript',
        stars: 13,
        url: 'https://marketplace.visualstudio.com/items?itemName=fangbinwei.aliyun-oss-uploader',
        action: '查看扩展'
      },
      {
        ...screenBridge,
        language: 'Swift',
        stars: 0,
        action: '在线体验'
      }
    ].sort((a, b) => b.stars - a.stars)
  : []

// The homepage and search already have a dedicated apps section.
export const featuredTools = projects.filter((p) => !apps.some((app) => app.repo === p.repo))
