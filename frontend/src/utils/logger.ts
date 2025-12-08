/**
 * Frontend logging utility for debugging and monitoring.
 * Provides structured logging with different levels and formatters.
 */

type LogLevel = 'debug' | 'info' | 'warn' | 'error'

interface LogConfig {
  enabled: boolean
  level: LogLevel
  showTimestamp: boolean
  showCaller: boolean
  persistToStorage: boolean
  maxStoredLogs: number
}

interface LogEntry {
  timestamp: string
  level: LogLevel
  module: string
  message: string
  data?: any
}

// Check if in development mode
const isDev = (() => {
  try {
    return import.meta.env?.DEV ?? true
  } catch {
    return true
  }
})()

// Default configuration
const defaultConfig: LogConfig = {
  enabled: isDev, // Only enable in development
  level: 'debug',
  showTimestamp: true,
  showCaller: true,
  persistToStorage: true,
  maxStoredLogs: 100,
}

// Log level priority
const levelPriority: Record<LogLevel, number> = {
  debug: 0,
  info: 1,
  warn: 2,
  error: 3,
}

// Console styles for different log levels
const levelStyles: Record<LogLevel, string> = {
  debug: 'color: #6b7280; font-weight: normal',
  info: 'color: #059669; font-weight: normal',
  warn: 'color: #d97706; font-weight: bold',
  error: 'color: #dc2626; font-weight: bold',
}

// Badge styles for module names
const moduleBadgeStyle =
  'background: #1a1a1a; color: #c9a227; padding: 2px 6px; border-radius: 3px; font-weight: bold'

class Logger {
  private config: LogConfig
  private storedLogs: LogEntry[] = []

  constructor(config: Partial<LogConfig> = {}) {
    this.config = { ...defaultConfig, ...config }
    this.loadStoredLogs()
  }

  private shouldLog(level: LogLevel): boolean {
    if (!this.config.enabled) return false
    return levelPriority[level] >= levelPriority[this.config.level]
  }

  private formatTimestamp(): string {
    const now = new Date()
    const hours = String(now.getHours()).padStart(2, '0')
    const minutes = String(now.getMinutes()).padStart(2, '0')
    const seconds = String(now.getSeconds()).padStart(2, '0')
    const ms = String(now.getMilliseconds()).padStart(3, '0')
    return `${hours}:${minutes}:${seconds}.${ms}`
  }

  private log(level: LogLevel, module: string, message: string, data?: any) {
    if (!this.shouldLog(level)) return

    const timestamp = this.formatTimestamp()
    const entry: LogEntry = { timestamp, level, module, message, data }

    // Console output with styling
    const prefix = this.config.showTimestamp ? `${timestamp} ` : ''
    const consoleMethod = level === 'debug' ? 'log' : level

    console[consoleMethod](
      `%c${prefix}%c${module}%c ${message}`,
      'color: #888',
      moduleBadgeStyle,
      levelStyles[level],
      ...(data !== undefined ? [data] : [])
    )

    // Store log entry
    if (this.config.persistToStorage) {
      this.storeLog(entry)
    }
  }

  private storeLog(entry: LogEntry) {
    this.storedLogs.push(entry)
    if (this.storedLogs.length > this.config.maxStoredLogs) {
      this.storedLogs.shift()
    }
    try {
      sessionStorage.setItem('app_logs', JSON.stringify(this.storedLogs))
    } catch {
      // Storage full or unavailable
    }
  }

  private loadStoredLogs() {
    try {
      const stored = sessionStorage.getItem('app_logs')
      if (stored) {
        this.storedLogs = JSON.parse(stored)
      }
    } catch {
      this.storedLogs = []
    }
  }

  // Create a module-specific logger
  module(moduleName: string) {
    return {
      debug: (message: string, data?: any) => this.log('debug', moduleName, message, data),
      info: (message: string, data?: any) => this.log('info', moduleName, message, data),
      warn: (message: string, data?: any) => this.log('warn', moduleName, message, data),
      error: (message: string, data?: any) => this.log('error', moduleName, message, data),
    }
  }

  // Get stored logs for debugging
  getLogs(): LogEntry[] {
    return [...this.storedLogs]
  }

  // Clear stored logs
  clearLogs() {
    this.storedLogs = []
    sessionStorage.removeItem('app_logs')
  }

  // Export logs as JSON string
  exportLogs(): string {
    return JSON.stringify(this.storedLogs, null, 2)
  }

  // Update configuration
  setConfig(config: Partial<LogConfig>) {
    this.config = { ...this.config, ...config }
  }
}

// Create singleton instance
const logger = new Logger()

// Pre-defined module loggers
export const apiLogger = logger.module('API')
export const authLogger = logger.module('Auth')
export const resumeLogger = logger.module('Resume')
export const llmLogger = logger.module('LLM')
export const uiLogger = logger.module('UI')

// Export the main logger for custom modules
export default logger

// Expose logger to window for debugging in console
if (isDev) {
  ;(window as any).__logger = logger
  ;(window as any).__getLogs = () => logger.getLogs()
  ;(window as any).__exportLogs = () => {
    const logs = logger.exportLogs()
    console.log(logs)
    return logs
  }
  ;(window as any).__clearLogs = () => {
    logger.clearLogs()
    console.log('Logs cleared')
  }
}
