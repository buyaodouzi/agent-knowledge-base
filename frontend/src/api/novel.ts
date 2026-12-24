// frontend/src/api/novel.ts —— 小说创作台账：项目 + 四本台账（人物/事实/伏笔/章节摘要）。
import http from './http'

export interface NovelProject {
  id: number
  name: string
  genre: string | null
  style_anchor: Record<string, unknown> | null
  outline: Record<string, unknown> | null
  current_stage: string
  current_chapter: number
  status: number
  created_at: string
  updated_at: string
}

export interface NovelProjectList {
  items: NovelProject[]
  total: number
  page: number
  page_size: number
}

export interface NovelCharacter {
  id: number
  project_id: number
  name: string
  aliases: string[] | null
  personality: string | null
  relationships: Array<{ target: string; relation: string; note?: string }> | null
  abilities: string | null
  arc: string | null
  facts: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

export interface NovelFact {
  id: number
  project_id: number
  fact_key: string
  value: string | null
  source_chapter: number | null
  created_at: string
  updated_at: string
}

export interface NovelForeshadow {
  id: number
  project_id: number
  name: string
  form: string | null
  planted_chapter: number | null
  status: number
  recycled_chapter: number | null
  created_at: string
  updated_at: string
}

export interface NovelChapter {
  id: number
  project_id: number
  chapter_no: number
  title: string | null
  content: string | null
  summary: string | null
  tokens: number
  status: number
  created_at: string
  updated_at: string
}

export interface NovelLedgers {
  characters: NovelCharacter[]
  facts: NovelFact[]
  foreshadows: NovelForeshadow[]
  chapters: NovelChapter[]
}

// 项目
export function listNovels(params: { page?: number; page_size?: number } = {}) {
  return http.get<NovelProjectList>('/novels', { params }).then((r) => r.data)
}
export function createNovel(data: Partial<NovelProject>) {
  return http.post<NovelProject>('/novels', data).then((r) => r.data)
}
export function getNovel(id: number) {
  return http.get<NovelProject>(`/novels/${id}`).then((r) => r.data)
}
export function updateNovel(id: number, data: Partial<NovelProject>) {
  return http.patch<NovelProject>(`/novels/${id}`, data).then((r) => r.data)
}
export function deleteNovel(id: number) {
  return http.delete(`/novels/${id}`)
}

// 台账汇总
export function getNovelLedgers(id: number) {
  return http.get<NovelLedgers>(`/novels/${id}/ledgers`).then((r) => r.data)
}

// 人物
export function createNovelCharacter(id: number, data: Partial<NovelCharacter>) {
  return http.post<NovelCharacter>(`/novels/${id}/characters`, data).then((r) => r.data)
}
export function updateNovelCharacter(id: number, cid: number, data: Partial<NovelCharacter>) {
  return http.patch<NovelCharacter>(`/novels/${id}/characters/${cid}`, data).then((r) => r.data)
}
export function deleteNovelCharacter(id: number, cid: number) {
  return http.delete(`/novels/${id}/characters/${cid}`)
}

// 事实
export function upsertNovelFact(id: number, data: Partial<NovelFact>) {
  return http.post<NovelFact>(`/novels/${id}/facts`, data).then((r) => r.data)
}
export function deleteNovelFact(id: number, fid: number) {
  return http.delete(`/novels/${id}/facts/${fid}`)
}

// 伏笔
export function createNovelForeshadow(id: number, data: Partial<NovelForeshadow>) {
  return http.post<NovelForeshadow>(`/novels/${id}/foreshadows`, data).then((r) => r.data)
}
export function updateNovelForeshadow(id: number, fsid: number, data: Partial<NovelForeshadow>) {
  return http.patch<NovelForeshadow>(`/novels/${id}/foreshadows/${fsid}`, data).then((r) => r.data)
}
export function deleteNovelForeshadow(id: number, fsid: number) {
  return http.delete(`/novels/${id}/foreshadows/${fsid}`)
}

// 章节
export function listNovelChapters(id: number) {
  return http.get<NovelChapter[]>(`/novels/${id}/chapters`).then((r) => r.data)
}
export function getNovelChapter(id: number, no: number) {
  return http.get<NovelChapter>(`/novels/${id}/chapters/${no}`).then((r) => r.data)
}
export function upsertNovelChapter(id: number, no: number, data: Partial<NovelChapter>) {
  return http.put<NovelChapter>(`/novels/${id}/chapters/${no}`, data).then((r) => r.data)
}

// 状态机推进（SSE）
export type NovelAdvanceEvent =
  | { type: 'stage'; stage: string; chapter: number }
  | { type: 'delta'; content: string }
  | { type: 'stage_done'; stage: string; next_stage: string; next_chapter: number; summary: string }
  | { type: 'done'; next_stage: string; next_chapter: number }
  | { type: 'error'; content: string }

export async function advanceNovel(id: number, onEvent: (evt: NovelAdvanceEvent) => void): Promise<void> {
  const token = localStorage.getItem('kb_admin_token')
  const resp = await fetch(`/api/v1/novels/${id}/advance`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!resp.ok || !resp.body) {
    throw new Error(`推进失败：HTTP ${resp.status}`)
  }
  const reader = resp.body.getReader()
  const decoder = new TextDecoder()
  let buf = ''
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    buf += decoder.decode(value, { stream: true })
    let idx: number
    while ((idx = buf.indexOf('\n\n')) >= 0) {
      const chunk = buf.slice(0, idx)
      buf = buf.slice(idx + 2)
      for (const line of chunk.split('\n')) {
        if (line.startsWith('data: ')) {
          try {
            onEvent(JSON.parse(line.slice(6)) as NovelAdvanceEvent)
          } catch {
            /* 忽略无法解析的片段 */
          }
        }
      }
    }
  }
}
