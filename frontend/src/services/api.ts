import axios, { AxiosInstance, AxiosResponse, InternalAxiosRequestConfig } from 'axios'
import { message } from 'antd'
import { apiLogger } from '../utils/logger'

// API response type
export interface ApiResponse<T = any> {
  code: number
  message: string
  data: T
}

// Extend axios config to include timing
interface RequestConfig extends InternalAxiosRequestConfig {
  metadata?: {
    startTime: number
    requestId: string
  }
}

// Generate simple request ID
const generateRequestId = () => Math.random().toString(36).substring(2, 10)

// Create axios instance
const api: AxiosInstance = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor - add auth token and logging
api.interceptors.request.use(
  (config: RequestConfig) => {
    // Add timing metadata
    const requestId = generateRequestId()
    config.metadata = {
      startTime: Date.now(),
      requestId,
    }

    // Add auth token
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }

    // Log request
    const method = config.method?.toUpperCase() || 'GET'
    const url = config.url || ''
    apiLogger.info(`>>> ${method} ${url}`, {
      requestId,
      params: config.params,
      data: config.data ? maskSensitiveData(config.data) : undefined,
    })

    return config
  },
  (error) => {
    apiLogger.error('Request setup failed', error)
    return Promise.reject(error)
  }
)

// Response interceptor - handle errors and logging
api.interceptors.response.use(
  (response: AxiosResponse<ApiResponse>) => {
    const config = response.config as RequestConfig
    const duration = config.metadata ? Date.now() - config.metadata.startTime : 0
    const requestId = config.metadata?.requestId || 'unknown'
    const { data } = response

    // Log successful response
    apiLogger.info(`<<< ${response.status} ${config.url}`, {
      requestId,
      duration: `${duration}ms`,
      code: data.code,
    })

    // Check business error codes
    if (data.code !== 0) {
      apiLogger.warn(`Business error: ${data.message}`, {
        requestId,
        code: data.code,
        data: data.data,
      })

      // Handle specific error codes
      if (data.code === 1002) {
        // Token expired or invalid
        apiLogger.warn('Token expired, redirecting to login')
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
    const config = error.config as RequestConfig
    const duration = config?.metadata ? Date.now() - config.metadata.startTime : 0
    const requestId = config?.metadata?.requestId || 'unknown'

    if (error.response) {
      const { status, data } = error.response

      // Log error response with full details
      apiLogger.error(`<<< ${status} ${config?.url}`, {
        requestId,
        duration: `${duration}ms`,
        error: data?.message || error.message,
        validationErrors: data?.data?.errors, // Show Pydantic validation errors
        responseData: data,
      })

      if (status === 401) {
        apiLogger.warn('Unauthorized, redirecting to login')
        localStorage.removeItem('access_token')
        localStorage.removeItem('user')
        window.location.href = '/login'
      } else if (data?.message) {
        message.error(data.message)
      } else {
        message.error(`请求失败: ${status}`)
      }
    } else if (error.request) {
      apiLogger.error('Network error - no response received', {
        requestId,
        duration: `${duration}ms`,
        error: error.message,
      })
      message.error('网络错误，请检查网络连接')
    } else {
      apiLogger.error('Request failed', {
        requestId,
        error: error.message,
      })
      message.error('请求失败')
    }
    return Promise.reject(error)
  }
)

// Mask sensitive data in logs
function maskSensitiveData(data: any): any {
  if (!data || typeof data !== 'object') return data

  const sensitiveFields = ['password', 'token', 'secret', 'api_key', 'authorization']
  const masked: any = Array.isArray(data) ? [] : {}

  for (const key in data) {
    if (sensitiveFields.some((f) => key.toLowerCase().includes(f))) {
      masked[key] = '***MASKED***'
    } else if (typeof data[key] === 'object' && data[key] !== null) {
      masked[key] = maskSensitiveData(data[key])
    } else {
      masked[key] = data[key]
    }
  }
  return masked
}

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

  // Avatar upload/delete
  uploadAvatar: (profileId: string, file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post<ApiResponse<{ avatar_url: string; version: number }>>(
      `/resume/profiles/${profileId}/avatar`,
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    )
  },

  // Upload cropped avatar (base64)
  uploadCroppedAvatar: (profileId: string, imageData: string) =>
    api.post<ApiResponse<{ avatar_url: string; avatar_base64: string; version: number }>>(
      `/resume/profiles/${profileId}/avatar/cropped`,
      { image_data: imageData }
    ),

  deleteAvatar: (profileId: string) =>
    api.delete<ApiResponse<{ version: number }>>(
      `/resume/profiles/${profileId}/avatar`
    ),
}

// LLM Guide APIs (use longer timeout for AI processing)
const LLM_TIMEOUT = 180000 // 3 minutes for LLM requests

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
    }>>('/resume/intake', { intake_data: data }, { timeout: LLM_TIMEOUT }),

  answer: (data: {
    session_id: string
    answers: { field_path: string; answer_text: string }[]
    auto_llm_review?: boolean
  }) =>
    api.post<ApiResponse<{
      structured_data: any
      missing_questions: any[]
      is_complete: boolean
    }>>('/resume/answer', { answer_data: data }, { timeout: LLM_TIMEOUT }),

  commit: (sessionId: string, data: { title?: string }) =>
    api.post<ApiResponse<{ profile_id: string }>>(
      `/resume/session/${sessionId}/commit`,
      { commit_data: data }
    ),

  optimize: (profileId: string) =>
    api.post<ApiResponse<{
      profile_id: string
      optimized_data: any
      version: number
    }>>(`/resume/optimize/${profileId}`, {}, { timeout: LLM_TIMEOUT }),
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
