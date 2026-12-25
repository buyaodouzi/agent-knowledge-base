// novel.ts —— 小说台账只读 API（M2 三视图 + 台账浏览，管理后台侧）。
import http from './http'

export interface NovelProject {
  id: number
  name: string
  genre: string | null
  theme: string | null
  style_anchor: string | null
  platform_user_id: number | null
  current_stage: string
  current_chapter: number
  main_model: string | null
  status: number
  created_at?: string | null
  updated_at?: string | null
}

export interface NovelCharacter {
  id: number
  name: string
  role: string | null
  goal: string | null
  obstacle: string | null
  arc: string | null
  personality: string | null
  relations: Record<string, unknown>[] | null
  belief_note: string | null
}

export interface NovelFact {
  id: number
  fact_key: string
  content: string
  fact_type: number | null
  source_character_id: number | null
  source_span: string | null
  belief_status: number | null
  updated_at?: string | null
}

export interface NovelForeshadow {
  id: number
  name: string
  content: string | null
  planted_chapter: number
  status: number
  recycled_chapter: number | null
  recycled_note: string | null
}

export interface NovelChapter {
  id: number
  chapter_no: number
  title: string | null
  outline: Record<string, unknown> | null
  content: string | null
  review_note: Record<string, unknown> | null
  summary: string | null
  tokens: number | null
  status: number
}

export interface BeliefItem {
  fact_key: string
  content: string
  character_id: number | null
  character_name: string | null
  belief_status: number | null
  source_span: string | null
  updated_at: string | null
}

export interface BeliefTopic {
  topic: string
  contradiction: boolean
  items: BeliefItem[]
}

export interface NovelBranch {
  id: number
  project_id?: number
  decision_point: string | null
  chosen: string | null
  alternatives: Record<string, unknown>[] | null
}

export interface NovelLedgers {
  project: NovelProject
  characters: NovelCharacter[]
  facts: NovelFact[]
  foreshadows: NovelForeshadow[]
  chapters: NovelChapter[]
}

export function listNovelProjects() {
  return http.get<NovelProject[]>('/novels').then((r) => r.data)
}

export function getNovelProject(id: number) {
  return http.get<NovelProject>(`/novels/${id}`).then((r) => r.data)
}

export function getNovelLedgers(id: number) {
  return http.get<NovelLedgers>(`/novels/${id}/ledgers`).then((r) => r.data)
}

export function getNovelBeliefs(id: number) {
  return http
    .get<{ topics: BeliefTopic[]; total: number }>(`/novels/${id}/beliefs`)
    .then((r) => r.data)
}

export function getNovelClues(id: number) {
  return http
    .get<{ open: NovelForeshadow[]; recycled: NovelForeshadow[]; open_count: number }>(
      `/novels/${id}/clues`,
    )
    .then((r) => r.data)
}

export function getNovelBranches(id: number) {
  return http.get<NovelBranch[]>(`/novels/${id}/branches`).then((r) => r.data)
}
