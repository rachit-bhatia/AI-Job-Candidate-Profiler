import axios from 'axios'

const api = axios.create({ baseURL: '/candidate-matcher' })

export function getErrorMessage(error, fallback) {
  if (!axios.isAxiosError(error)) return error.message
  if (!error.response) return 'Could not reach the server'

  const detail = error.response.data?.detail
  return typeof detail === 'string' ? detail : fallback
}

export default api
