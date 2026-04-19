import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export async function testConnection(creds) {
  const { data } = await api.post('/jira/test-connection', creds)
  return data
}

export async function fetchIssue(credentials, issue_id) {
  const { data } = await api.post('/jira/fetch-issue', { credentials, issue_id })
  return data
}

export async function generateTestCases(credentials, issue_id, template, custom_template_yaml, llm_provider) {
  const { data } = await api.post('/testcases/generate', {
    credentials,
    issue_id,
    template,
    custom_template_yaml: custom_template_yaml || null,
    llm_provider: llm_provider || 'claude-sonnet-4-5',
  })
  return data
}

export async function exportTestCases(test_cases, issue_id, format) {
  const response = await api.post(
    '/testcases/export',
    { test_cases, issue_id, format },
    { responseType: 'blob' }
  )
  const ext = format === 'md' ? 'md' : 'csv'
  const url = URL.createObjectURL(response.data)
  const a = document.createElement('a')
  a.href = url
  a.download = `test-cases-${issue_id}.${ext}`
  a.click()
  URL.revokeObjectURL(url)
}
