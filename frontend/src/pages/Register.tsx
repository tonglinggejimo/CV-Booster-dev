import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Form, Input, Button, message } from 'antd'
import { MailOutlined, LockOutlined, UserOutlined } from '@ant-design/icons'
import { useAuth } from '../store/AuthContext'

function RegisterPage() {
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()
  const { register } = useAuth()

  const onFinish = async (values: {
    email: string
    password: string
    confirm: string
    name?: string
  }) => {
    setLoading(true)
    try {
      await register(values.email, values.password, values.name)
      message.success('注册成功')
      navigate('/resume')
    } catch (error: any) {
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
          <h2>创建账户</h2>
          <p className="auth-subtitle">注册开始你的简历之旅</p>

          <Form
            name="register"
            onFinish={onFinish}
            autoComplete="off"
            size="large"
            layout="vertical"
          >
            <Form.Item
              name="name"
              label="姓名"
              rules={[{ max: 100, message: '姓名最多100个字符' }]}
            >
              <Input
                prefix={<UserOutlined style={{ color: 'var(--color-stone)' }} />}
                placeholder="你的姓名（选填）"
              />
            </Form.Item>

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
                placeholder="至少6位密码"
              />
            </Form.Item>

            <Form.Item
              name="confirm"
              label="确认密码"
              dependencies={['password']}
              rules={[
                { required: true, message: '请确认密码' },
                ({ getFieldValue }) => ({
                  validator(_, value) {
                    if (!value || getFieldValue('password') === value) {
                      return Promise.resolve()
                    }
                    return Promise.reject(new Error('两次输入的密码不一致'))
                  },
                }),
              ]}
            >
              <Input.Password
                prefix={<LockOutlined style={{ color: 'var(--color-stone)' }} />}
                placeholder="再次输入密码"
              />
            </Form.Item>

            <Form.Item style={{ marginTop: 32 }}>
              <Button type="primary" htmlType="submit" loading={loading} block>
                注册
              </Button>
            </Form.Item>
          </Form>

          <div className="auth-link">
            已有账号？<Link to="/login">立即登录</Link>
          </div>
        </div>
      </div>
    </div>
  )
}

export default RegisterPage
