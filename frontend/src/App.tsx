import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from './store/AuthContext'
import MainLayout from './components/Layout/MainLayout'
import LoginPage from './pages/Login'
import RegisterPage from './pages/Register'
import ResumeListPage from './pages/ResumeList'
import ResumeEditPage from './pages/ResumeEdit'
import ResumePreviewPage from './pages/ResumePreview'
import TemplatesPage from './pages/Templates'
import AIGuidePage from './pages/AIGuide'

// Protected route wrapper
function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, loading } = useAuth()

  if (loading) {
    return <div className="loading-container">加载中...</div>
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  return <>{children}</>
}

// Public route wrapper (redirect to home if authenticated)
function PublicRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, loading } = useAuth()

  if (loading) {
    return <div className="loading-container">加载中...</div>
  }

  if (isAuthenticated) {
    return <Navigate to="/resume" replace />
  }

  return <>{children}</>
}

function App() {
  return (
    <Routes>
      {/* Public routes */}
      <Route path="/login" element={
        <PublicRoute>
          <LoginPage />
        </PublicRoute>
      } />
      <Route path="/register" element={
        <PublicRoute>
          <RegisterPage />
        </PublicRoute>
      } />

      {/* Protected routes */}
      <Route path="/" element={
        <ProtectedRoute>
          <MainLayout />
        </ProtectedRoute>
      }>
        <Route index element={<Navigate to="/resume" replace />} />
        <Route path="resume" element={<ResumeListPage />} />
        <Route path="resume/new" element={<AIGuidePage />} />
        <Route path="resume/edit/:profileId" element={<ResumeEditPage />} />
        <Route path="resume/preview/:docId" element={<ResumePreviewPage />} />
        <Route path="templates" element={<TemplatesPage />} />
      </Route>

      {/* Catch all */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default App
