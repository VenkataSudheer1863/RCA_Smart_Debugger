import axios from 'axios'

const API_BASE_URL = '/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json'
  }
})

// Projects
export const createProject = (data) => api.post('/projects/create', data)
export const listProjects = () => api.get('/projects/list')
export const getProject = (projectName) => api.get(`/projects/${projectName}`)
export const deleteProject = (projectName) => api.delete(`/projects/${projectName}`)
export const renameProject = (projectName, newName) => api.patch(`/projects/${projectName}/rename`, { new_name: newName })

// Repository
export const ingestGithub = (projectName, data) => 
  api.post(`/projects/${projectName}/ingest/github`, data)

// Business Docs
export const ingestBusinessDocs = (projectName, files) => {
  const formData = new FormData()
  files.forEach(file => formData.append('files', file))
  return api.post(`/projects/${projectName}/ingest/business-docs`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

// Context
export const buildContext = (projectName) => 
  api.post(`/projects/${projectName}/context/build`)

// Tickets
export const processJiraTickets = (projectName, tickets) => 
  api.post(`/projects/${projectName}/jira/process`, tickets)

export const listTickets = (projectName, state = null) => {
  const params = state ? { state } : {}
  return api.get(`/projects/${projectName}/tickets/list`, { params })
}

export const getTicketDetails = (projectName, ticketId) => 
  api.get(`/projects/${projectName}/tickets/${ticketId}`)

export const syncGithubIssues = (projectName) =>
  api.post(`/projects/${projectName}/sync-issues`)

// RCA
export const runRCAAnalysis = (projectName, ticketIds = null) => {
  const data = ticketIds ? { ticket_ids: ticketIds } : {}
  return api.post(`/projects/${projectName}/rca/analyze`, data)
}

export const getRCAResult = (projectName, ticketId) => 
  api.get(`/projects/${projectName}/rca/${ticketId}`)

// Test Cases
export const generateTestCases = (projectName, ticketId) =>
  api.post(`/projects/${projectName}/tickets/${ticketId}/generate-tests`)

export default api
