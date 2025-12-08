import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Form, Input, Button, message } from 'antd'
import { MailOutlined, LockOutlined } from '@ant-design/icons'
import { useAuth } from '../store/AuthContext'
import { authLogger } from '../utils/logger'

function LoginPage() {
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()
  const { login } = useAuth()

  const onFinish = async (values: { email: string; password: string }) => {
    authLogger.info('Login attempt', { email: values.email })
    setLoading(true)
    try {
      await login(values.email, values.password)
      authLogger.info('Login successful', { email: values.email })
      message.success('登录成功')
      navigate('/resume')
    } catch (error: any) {
      authLogger.error('Login failed', { email: values.email, error: error.message })
      // Error handled by API interceptor
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-container">
      {/* Brand Panel */}
      <div className="auth-brand">
        <div className="auth-brand-content">
          <h1>
            AI<span className="auth-brand-accent">简历</span>
          </h1>
          <p>
            智能简历生成平台，助你在10分钟内打造一份专业、精致的个人简历
          </p>
        </div>
      </div>

      {/* Form Panel */}
      <div className="auth-form-container">
        <div className="auth-card animate-slide-up">
          <h2>欢迎回来</h2>
          <p className="auth-subtitle">登录你的账户，继续打造完美简历</p>

          <Form
            name="login"
            onFinish={onFinish}
            autoComplete="off"
            size="large"
            layout="vertical"
          >
            <Form.Item
              name="email"
              label="邮箱地址"
              rules={[
                { required: true, message: '请输入邮箱' },
                { type: 'email', message: '请输入有效的邮箱地址' },
              ]}
            >
              <Input
                prefix={<MailOutlined style={{ color: 'var(--color-stone)' }} />}
                placeholder="your@email.com"
              />
            </Form.Item>

            <Form.Item
              name="password"
              label="密码"
              rules={[
                { required: true, message: '请输入密码' },
                { min: 6, message: '密码至少6位' },
              ]}
            >
              <Input.Password
                prefix={<LockOutlined style={{ color: 'var(--color-stone)' }} />}
                placeholder="输入密码"
              />
            </Form.Item>

            <Form.Item style={{ marginTop: 32 }}>
              <Button type="primary" htmlType="submit" loading={loading} block>
                登录
              </Button>
            </Form.Item>
          </Form>

          <div className="auth-link">
            还没有账号？<Link to="/register">立即注册</Link>
          </div>
        </div>
      </div>
    </div>
  )
}

export default LoginPage
