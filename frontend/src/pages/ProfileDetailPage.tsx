import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { generateDoc, getDocsForProfile, getProfile, listTemplates } from '../lib/api'
import { useAuth } from '../lib/useAuth'

export default function ProfileDetailPage() {
  const { profileId } = useParams()
  const { token } = useAuth()
  const [profile, setProfile] = useState<any | null>(null)
  const [templates, setTemplates] = useState<any[]>([])
  const [docs, setDocs] = useState<any[]>([])
  const [selectedTemplate, setSelectedTemplate] = useState<string>('')
  const [previewHtml, setPreviewHtml] = useState<string>('')
  const [message, setMessage] = useState<string | null>(null)

  useEffect(() => {
    if (!token || !profileId) return
    getProfile(profileId, token).then(setProfile)
    listTemplates(token).then((t) => {
      setTemplates(t)
      if (t.length) setSelectedTemplate(t[0].template_id)
    })
    getDocsForProfile(profileId, token).then(setDocs)
  }, [profileId, token])

  async function handleGenerate() {
    if (!profileId || !selectedTemplate) return
    setMessage(null)
    const res = await generateDoc({ profile_id: profileId, template_id: selectedTemplate }, token!)
    setPreviewHtml(res.preview_html)
    setMessage(`已生成预览 doc_id=${res.doc_id}`)
    getDocsForProfile(profileId, token!).then(setDocs)
  }

  return (
    <div className="card">
      <h2>简历详情</h2>
      {!profile && <div>加载中...</div>}
      {profile && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <strong>{profile.title || '未命名'}</strong>
              <div className="small">语言: {profile.language} · 版本 {profile.version}</div>
            </div>
            <Link className="button secondary" to="/profiles">返回列表</Link>
          </div>
          <h4>概要</h4>
          <pre>{JSON.stringify(profile.summary || profile.basic_info, null, 2)}</pre>
        </div>
      )}

      <div className="card">
        <h3>选择模板生成预览</h3>
        <select className="input" value={selectedTemplate} onChange={(e) => setSelectedTemplate(e.target.value)}>
          {templates.map((t) => (
            <option value={t.template_id} key={t.template_id}>{t.name} ({t.supported_language})</option>
          ))}
        </select>
        <button className="button" style={{ marginTop: 10 }} onClick={handleGenerate}>生成预览</button>
        {message && <div className="small" style={{ marginTop: 8 }}>{message}</div>}
        {previewHtml && (
          <div style={{ marginTop: 12, border: '1px solid #e5e7eb', borderRadius: 10, overflow: 'hidden' }}>
            <iframe title="preview" srcDoc={previewHtml} style={{ width: '100%', minHeight: 500, border: 'none' }} />
          </div>
        )}
      </div>

      <div className="card">
        <h3>历史文档</h3>
        {docs.length === 0 && <div className="small">暂无</div>}
        {docs.map((d) => (
          <div key={d.doc_id} className="card">
            <div><strong>{d.template_id}</strong> · {d.status}</div>
            <div className="small">创建: {d.created_at}</div>
            <div className="small">doc_id: {d.doc_id}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
