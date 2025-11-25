import { FormEvent, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../lib/useAuth'

export default function LoginPage() {
  const { login, register } = useAuth()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [name, setName] = useState('')
  const [error, setError] = useState<string | null>(null)
  const navigate = useNavigate()
  const location = useLocation()
  const from = (location.state as any)?.from?.pathname || '/profiles'

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    try {
      if (mode === 'login') {
        await login(email, password)
      } else {
        await register(email, password, name)
      }
      navigate(from, { replace: true })
    } catch (err: any) {
      setError(err.message || '操作失败')
    }
  }

  return (
    <div className="card" style={{ maxWidth: 480, margin: '40px auto' }}>
      <h2>{mode === 'login' ? '登录' : '注册'}</h2>
      <form onSubmit={handleSubmit}>
        {mode === 'register' && (
          <div style={{ marginBottom: 12 }}>
            <label>昵称/姓名</label>
            <input className="input" value={name} onChange={(e) => setName(e.target.value)} placeholder="可选" />
          </div>
        )}
        <div style={{ marginBottom: 12 }}>
          <label>邮箱</label>
          <input className="input" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </div>
        <div style={{ marginBottom: 12 }}>
          <label>密码</label>
          <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </div>
        {error && <div style={{ color: 'tomato', marginBottom: 12 }}>{error}</div>}
        <button className="button" type="submit" style={{ width: '100%' }}>
          {mode === 'login' ? '登录' : '注册并登录'}
        </button>
      </form>
      <div style={{ marginTop: 12 }}>
        {mode === 'login' ? (
          <span className="small">没有账号？ <button className="button secondary" onClick={() => setMode('register')}>去注册</button></span>
        ) : (
          <span className="small">已有账号？ <button className="button secondary" onClick={() => setMode('login')}>去登录</button></span>
        )}
      </div>
    </div>
  )
}
