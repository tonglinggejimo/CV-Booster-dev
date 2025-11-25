import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { createProfile, deleteProfile, listProfiles } from '../lib/api'
import { useAuth } from '../lib/useAuth'

export default function ProfilesPage() {
  const { token } = useAuth()
  const [profiles, setProfiles] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [title, setTitle] = useState('')
  const [language, setLanguage] = useState('zh-CN')
  const [error, setError] = useState<string | null>(null)

  async function load() {
    if (!token) return
    setLoading(true)
    try {
      const data = await listProfiles(token)
      setProfiles(data)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [token])

  async function handleCreate() {
    if (!title) return
    await createProfile({ title, language }, token!)
    setTitle('')
    load()
  }

  async function handleDelete(profileId: string) {
    await deleteProfile(profileId, token!)
    load()
  }

  return (
    <div>
      <div className="card">
        <h2>新建简历</h2>
        <div className="form-grid">
          <input className="input" placeholder="简历标题" value={title} onChange={(e) => setTitle(e.target.value)} />
          <select className="input" value={language} onChange={(e) => setLanguage(e.target.value)}>
            <option value="zh-CN">中文</option>
            <option value="en-US">English</option>
          </select>
        </div>
        <button className="button" style={{ marginTop: 12 }} onClick={handleCreate}>创建空白简历</button>
      </div>

      <div className="card">
        <h2>我的简历</h2>
        {loading && <div>加载中...</div>}
        {error && <div style={{ color: 'tomato' }}>{error}</div>}
        <div className="list">
          {profiles.map((p) => (
            <div className="card" key={p.profile_id}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <strong>{p.title || '未命名'}</strong>
                  <div className="small">{p.language} · v{p.version}</div>
                </div>
                <div>
                  <Link className="button secondary" to={`/profiles/${p.profile_id}`}>详情</Link>
                  <button className="button secondary" style={{ marginLeft: 8 }} onClick={() => handleDelete(p.profile_id)}>删除</button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
