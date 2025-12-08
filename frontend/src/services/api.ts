import axios, { AxiosInstance, AxiosResponse } from 'axios'
import { message } from 'antd'

// API response type
export interface ApiResponse<T = any> {
  code: number
  message: string
  data: T
}

// Create axios instance
const api: AxiosInstance = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor - add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor - handle errors
api.interceptors.response.use(
  (response: AxiosResponse<ApiResponse>) => {
    const { data } = response

    // Check business error codes
    if (data.code !== 0) {
      // Handle specific error codes
      if (data.code === 1002) {
        // Token expired or invalid
        localStorage.removeItem('access_token')
        localStorage.removeItem('user')
        window.location.href = '/login'
      }
      message.error(data.message || '请求失败')
      return Promise.reject(new Error(data.message))
    }

    return response
  },
  (error) => {
    if (error.response) {
      const { status, data } = error.response
      if (status === 401) {
        localStorage.removeItem('access_token')
        localStorage.removeItem('user')
        window.location.href = '/login'
      } else if (data?.message) {
        message.error(data.message)
      } else {
        message.error(`请求失败: ${status}`)
      }
    } else if (error.request) {
      message.error('网络错误，请检查网络连接')
    } else {
      message.error('请求失败')
    }
    return Promise.reject(error)
  }
)

// Auth APIs
export const authApi = {
  register: (data: { email: string; password: string; name?: string }) =>
    api.post<ApiResponse>('/auth/register', data),

  login: (data: { email: string; password: string }) =>
    api.post<ApiResponse<{
      user_id: string
      email: string
      name: string
      access_token: string
      expires_in: number
    }>>('/auth/login', data),

  getMe: () =>
    api.get<ApiResponse<{
      user_id: string
      email: string
      name: string
      preferences: any
      created_at: string
    }>>('/user/me'),
}

// Resume APIs
export const resumeApi = {
  list: (params?: { page?: number; pageSize?: number }) =>
    api.get<ApiResponse<{
      list: any[]
      total: number
      page: number
      pageSize: number
    }>>('/resume/profiles', { params }),

  get: (profileId: string) =>
    api.get<ApiResponse>(`/resume/profiles/${profileId}`),

  create: (data: any) =>
    api.post<ApiResponse<{ profile_id: string }>>('/resume/profiles', data),

  update: (profileId: string, data: any) =>
    api.put<ApiResponse<{ profile_id: string; version: number }>>(
      `/resume/profiles/${profileId}`,
      data
    ),

  delete: (profileId: string) =>
    api.delete<ApiResponse>(`/resume/profiles/${profileId}`),

  listDocs: (profileId: string) =>
    api.get<ApiResponse<{ list: any[]; total: number }>>(
      `/resume/profiles/${profileId}/docs`
    ),
}

// LLM Guide APIs
export const llmApi = {
  intake: (data: {
    raw_text: string
    language?: string
    target_position?: string
    target_industry?: string
    profile_id?: string
  }) =>
    api.post<ApiResponse<{
      session_id: string
      structured_data_draft: any
      missing_questions: any[]
    }>>('/resume/intake', { request: data }),

  answer: (data: {
    session_id: string
    answers: { field_path: string; answer_text: string }[]
    auto_llm_review?: boolean
  }) =>
    api.post<ApiResponse<{
      structured_data: any
      missing_questions: any[]
      is_complete: boolean
    }>>('/resume/answer', data),

  commit: (sessionId: string, data: { title?: string }) =>
    api.post<ApiResponse<{ profile_id: string }>>(
      `/resume/session/${sessionId}/commit`,
      data
    ),
}

// Template APIs
export const templateApi = {
  list: (params?: { language?: string; tag?: string }) =>
    api.get<ApiResponse<{ list: any[]; total: number }>>('/templates/list', {
      params,
    }),

  get: (templateId: string) =>
    api.get<ApiResponse>(`/templates/${templateId}`),
}

// Document APIs
export const documentApi = {
  generate: (data: { profile_id: string; template_id: string; options?: any }) =>
    api.post<ApiResponse<{ doc_id: string; preview_html: string }>>(
      '/resume/generate',
      data
    ),

  get: (docId: string) =>
    api.get<ApiResponse>(`/resume/doc/${docId}`),

  export: (docId: string, format: string = 'pdf') =>
    api.get<ApiResponse>(`/resume/doc/${docId}/export`, {
      params: { format },
    }),
}

export default api
