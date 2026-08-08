import axios from 'axios'
import { clearAuth, authState } from '@/auth'

function getApiBaseUrl() {
  const configuredBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim()

  if (!configuredBaseUrl) {
    return '/api'
  }

  return configuredBaseUrl.replace(/\/+$/, '')
}

const api = axios.create({ baseURL: getApiBaseUrl() })

api.interceptors.request.use((config) => {
  if (authState.token) {
    config.headers = config.headers || {}
    config.headers.Authorization = `Bearer ${authState.token}`
  }
  return config
})

api.interceptors.response.use(
  response => response,
  error => {
    if (error?.response?.status === 401) {
      clearAuth()
    }
    return Promise.reject(error)
  }
)

export const registerUser = (data: { username: string; password: string }) =>
  api.post('/auth/register', data)

export const loginUser = (data: { username: string; password: string }) =>
  api.post('/auth/login', data)

export const getCurrentUser = () =>
  api.get('/auth/me')

export const extractPerson = (text: string, source_url?: string) =>
  api.post('/extract/', { text, source_url })

export const extractFromUrl = (url: string) =>
  api.post('/extract/from-url', { url })

export const extractFromPdf = (file: File) => {
  const fd = new FormData()
  fd.append('file', file)
  return api.post('/extract/from-pdf', fd)
}

export const extractOpinions = (person_name: string, text: string, topics: any[]) =>
  api.post('/extract/opinions', { person_name, text, topics })

export const generateTags = (data: any) =>
  api.post('/extract/tags', data)

export const getAiSettings = () =>
  api.get('/ai-settings/')

export const updateAiSettings = (data: any) =>
  api.put('/ai-settings/', data)

export const testAiSettings = (data: any) =>
  api.post('/ai-settings/test', data)

export const testCurrentAiSettings = () =>
  api.post('/ai-settings/test-current')

export const listPersons = (params: any) =>
  api.get('/persons/', { params })

export const getPerson = (id: number) =>
  api.get(`/persons/${id}`)

export const createPerson = (data: any) =>
  api.post('/persons/', data)

export const updatePerson = (id: number, data: any) =>
  api.put(`/persons/${id}`, data)

export const deletePerson = (id: number) =>
  api.delete(`/persons/${id}`)

export const confirmPerson = (id: number) =>
  api.post(`/persons/${id}/confirm`)

export const comparePersons = (ids: string) =>
  api.get('/persons/compare/batch', { params: { ids } })

export const getOpinions = (person_id: number) =>
  api.get(`/opinions/person/${person_id}`)

export const getOpinionTopics = () =>
  api.get('/opinions/topics')

export const createOpinionTopicCategory = (data: any) =>
  api.post('/opinions/topics/categories', data)

export const updateOpinionTopicCategory = (id: number, data: any) =>
  api.put(`/opinions/topics/categories/${id}`, data)

export const deleteOpinionTopicCategory = (id: number) =>
  api.delete(`/opinions/topics/categories/${id}`)

export const createOpinionTopic = (data: any) =>
  api.post('/opinions/topics', data)

export const deleteOpinionTopic = (id: number) =>
  api.delete(`/opinions/topics/${id}`)

export const getOpinionMaterials = (person_id: number) =>
  api.get(`/opinions/materials/person/${person_id}`)

export const createOpinionMaterial = (data: any) =>
  api.post('/opinions/materials', data)

export const getOpinionAuditLogs = (person_id: number) =>
  api.get(`/opinions/audit/person/${person_id}`)

export const createOpinion = (data: any) =>
  api.post('/opinions/', data)

export const createOpinionsBatch = (items: any[]) =>
  api.post('/opinions/batch', items)

export const updateOpinion = (id: number, data: any) =>
  api.put(`/opinions/${id}`, data)

export const deleteOpinion = (id: number) =>
  api.delete(`/opinions/${id}`)

export const verifyOpinionSource = (id: number, data: any = {}) =>
  api.post(`/opinions/${id}/verify-source`, data)

export const approveOpinion = (id: number, data: any = {}) =>
  api.post(`/opinions/${id}/approve`, data)

export const addRelationship = (person_id: number, data: any) =>
  api.post(`/persons/${person_id}/relationships`, data)

export const updateRelationship = (person_id: number, rel_id: number, data: any) =>
  api.put(`/persons/${person_id}/relationships/${rel_id}`, data)

export const confirmRelationship = (person_id: number, rel_id: number) =>
  api.post(`/persons/${person_id}/relationships/${rel_id}/confirm`)

export const deleteRelationship = (person_id: number, rel_id: number) =>
  api.delete(`/persons/${person_id}/relationships/${rel_id}`)

export const getNetworkData = (person_id: number, params?: any) =>
  api.get(`/reports/${person_id}/network`, { params })

export const getEgoNetwork = (person_id: number, params?: any) =>
  api.get(`/network/${person_id}`, { params })

export const downloadReport = (person_id: number) =>
  api.get(`/reports/${person_id}/docx`, { responseType: 'blob' })

export const getPortrait = (person_id: number) =>
  api.get(`/reports/${person_id}/portrait`)

export const generatePortrait = (person_id: number) =>
  api.post(`/reports/${person_id}/portrait/generate`)

export const updatePortrait = (person_id: number, data: any) =>
  api.put(`/reports/${person_id}/portrait`, data)

export const listReportTemplates = () =>
  api.get('/reports/templates')

export const createReportTemplate = (data: any) =>
  api.post('/reports/templates', data)

export const updateReportTemplate = (id: number, data: any) =>
  api.put(`/reports/templates/${id}`, data)

export const deleteReportTemplate = (id: number) =>
  api.delete(`/reports/templates/${id}`)

export const listGeneratedReports = (person_id: number) =>
  api.get(`/reports/person/${person_id}/generated`)

export const getGeneratedReport = (report_id: number) =>
  api.get(`/reports/generated/${report_id}`)

export const generateManagedReport = (person_id: number, data: any) =>
  api.post(`/reports/person/${person_id}/generate`, data)

export const updateReportSection = (report_id: number, section_id: number, data: any) =>
  api.put(`/reports/generated/${report_id}/sections/${section_id}`, data)

export const downloadGeneratedReportDocx = (report_id: number) =>
  api.get(`/reports/generated/${report_id}/docx`, { responseType: 'blob' })

export const downloadGeneratedReportPdf = (report_id: number) =>
  api.get(`/reports/generated/${report_id}/pdf`, { responseType: 'blob' })

export const exportCsv = (params: any) =>
  api.get('/export/csv', { params, responseType: 'blob' })

export const exportExcel = (params: any) =>
  api.get('/export/excel', { params, responseType: 'blob' })
