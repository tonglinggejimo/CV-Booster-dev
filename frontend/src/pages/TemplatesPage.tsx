import { useEffect, useState } from 'react'
import { listTemplates } from '../lib/api'
import { useAuth } from '../lib/useAuth'

export default function TemplatesPage() {
  const { token } = useAuth()
  const [templates, setTemplates] = useState<any[]>([])

  useEffect(() => {
    if (!token) return
    listTemplates(token).then(setTemplates)
  }, [token])

  return (
    <div className="card">
      <h2>模板列表</h2>
      <div className="list">
        {templates.map((t) => (
          <div key={t.template_id} className="card">
            <strong>{t.name}</strong>
            <div className="small">ID: {t.template_id}</div>
            <div className="small">语言: {t.supported_language}</div>
            <div className="small">标签: {Array.isArray(t.tags) ? t.tags.join(', ') : ''}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
