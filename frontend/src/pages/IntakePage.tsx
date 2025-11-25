import { useState } from 'react'
import { answerSession, commitSession, intake } from '../lib/api'
import { useAuth } from '../lib/useAuth'

export default function IntakePage() {
  const { token } = useAuth()
  const [rawText, setRawText] = useState('')
  const [targetPosition, setTargetPosition] = useState('前端开发')
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [missing, setMissing] = useState<any[]>([])
  const [structured, setStructured] = useState<any | null>(null)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState<string | null>(null)

  async function handleIntake() {
    if (!rawText) return
    setLoading(true)
    setMessage(null)
    try {
      const res = await intake({ raw_text: rawText, language: 'zh-CN', target_position: targetPosition }, token!)
      setSessionId(res.session_id)
      setMissing(res.missing_questions || [])
      setStructured(res.structured_data_draft)
      setMessage('已生成初稿，请补充缺失信息后提交。')
    } catch (e: any) {
      setMessage(e.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleSubmitAnswers() {
    if (!sessionId) return
    setLoading(true)
    try {
      const answers = missing.map((q) => ({ field_path: q.field_path, answer_text: q.user_answer || '' }))
      const res = await answerSession({ session_id: sessionId, answers }, token!)
      setMissing(res.missing_questions || [])
      setStructured(res.structured_data)
      setMessage(res.is_complete ? '信息较完整，可提交生成简历。' : '已更新，请继续补充。')
    } catch (e: any) {
      setMessage(e.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleCommit() {
    if (!sessionId) return
    setLoading(true)
    try {
      const profile = await commitSession(sessionId, token!)
      setMessage(`已创建简历：${profile.title || profile.profile_id}`)
    } catch (e: any) {
      setMessage(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card">
      <h2>AI 引导（Stub）</h2>
      <label>目标岗位</label>
      <input className="input" value={targetPosition} onChange={(e) => setTargetPosition(e.target.value)} />
      <label style={{ marginTop: 8 }}>原始文本 / 粘贴简历</label>
      <textarea className="textarea" value={rawText} onChange={(e) => setRawText(e.target.value)} placeholder="粘贴非结构化信息" />
      <button className="button" onClick={handleIntake} disabled={loading} style={{ marginTop: 12 }}>生成初稿</button>
      {message && <div style={{ marginTop: 10, color: '#0f4c81' }}>{message}</div>}

      {sessionId && (
        <div style={{ marginTop: 16 }}>
          <h3>缺失问题</h3>
          {missing.length === 0 && <div className="small">无缺失字段，可直接提交。</div>}
          {missing.map((q, idx) => (
            <div key={idx} className="card">
              <div><strong>{q.question}</strong></div>
              {q.hint && <div className="small">提示：{q.hint}</div>}
              <input
                className="input"
                value={q.user_answer || ''}
                onChange={(e) => {
                  const next = [...missing]
                  next[idx] = { ...q, user_answer: e.target.value }
                  setMissing(next)
                }}
                placeholder="填写答案"
              />
            </div>
          ))}
          <div style={{ display: 'flex', gap: 8 }}>
            <button className="button" onClick={handleSubmitAnswers} disabled={loading}>提交答案</button>
            <button className="button secondary" onClick={handleCommit} disabled={loading}>保存为简历</button>
          </div>
        </div>
      )}

      {structured && (
        <div style={{ marginTop: 16 }}>
          <h3>结构化草稿</h3>
          <pre>{JSON.stringify(structured, null, 2)}</pre>
        </div>
      )}
    </div>
  )
}
