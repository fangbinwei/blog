import { createContentLoader } from 'vitepress'
import { listPosts } from '../posts.mjs'
export default createContentLoader('**/*.md', { transform: listPosts })
