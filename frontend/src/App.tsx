import { Link, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import LoginPage from './pages/LoginPage'
import ProfilesPage from './pages/ProfilesPage'
import IntakePage from './pages/IntakePage'
import ProfileDetailPage from './pages/ProfileDetailPage'
import TemplatesPage from './pages/TemplatesPage'
import { AuthProvider, useAuth } from './lib/useAuth'

const Header = () => {
  const { user, logout } = useAuth()
  const location = useLocation()
  return (
    <div className="header">
      <div>
        <strong>CV-Booster</strong>
        <nav style={{ display: 'inline-block', marginLeft: 16 }}>
          <Link to="/profiles">简历列表</Link>
          <Link to="/intake">AI 引导</Link>
          <Link to="/templates">模板</Link>
        </nav>
      </div>
      <div className="small">
        {user ? (
          <>
            {user.email} <button className="button secondary" onClick={logout} style={{ marginLeft: 8 }}>退出</button>
          </>
        ) : (
          location.pathname !== '/login' && <Link to="/login">登录/注册</Link>
        )}
      </div>
    </div>
  )
}

const RequireAuth: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { token, ready } = useAuth()
  const location = useLocation()
  if (!ready) return <div className="card">加载中...</div>
  if (!token) return <Navigate to="/login" state={{ from: location }} replace />
  return <>{children}</>
}

export default function App() {
  return (
    <AuthProvider>
      <div className="app-shell">
        <Header />
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/profiles"
            element={
              <RequireAuth>
                <ProfilesPage />
              </RequireAuth>
            }
          />
          <Route
            path="/intake"
            element={
              <RequireAuth>
                <IntakePage />
              </RequireAuth>
            }
          />
          <Route
            path="/profiles/:profileId"
            element={
              <RequireAuth>
                <ProfileDetailPage />
              </RequireAuth>
            }
          />
          <Route
            path="/templates"
            element={
              <RequireAuth>
                <TemplatesPage />
              </RequireAuth>
            }
          />
          <Route path="*" element={<Navigate to="/profiles" />} />
        </Routes>
      </div>
    </AuthProvider>
  )
}
