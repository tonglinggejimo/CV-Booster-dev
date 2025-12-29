import { useState } from 'react'
import { Outlet, useNavigate, useLocation } from 'react-router-dom'
import { Layout, Menu, Avatar, Dropdown } from 'antd'
import {
  FileTextOutlined,
  AppstoreOutlined,
  PlusOutlined,
  UserOutlined,
  LogoutOutlined,
} from '@ant-design/icons'
import Encouragement from '../Common/Encouragement'
import { useAuth } from '../../store/AuthContext'

const { Header, Sider, Content } = Layout

function MainLayout() {
  const [collapsed, setCollapsed] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()
  const { user, logout } = useAuth()

  const menuItems = [
    {
      key: '/resume',
      icon: <FileTextOutlined />,
      label: '我的简历',
    },
    {
      key: '/resume/new',
      icon: <PlusOutlined />,
      label: 'AI生成简历',
    },
    {
      key: '/templates',
      icon: <AppstoreOutlined />,
      label: '模板库',
    },
  ]

  const userMenuItems = [
    {
      key: 'profile',
      icon: <UserOutlined />,
      label: '个人信息',
    },
    {
      type: 'divider' as const,
    },
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: '退出登录',
      danger: true,
    },
  ]

  const handleMenuClick = (key: string) => {
    navigate(key)
  }

  const handleUserMenuClick = ({ key }: { key: string }) => {
    if (key === 'logout') {
      logout()
      navigate('/login')
    }
  }

  // Get current selected key
  const getSelectedKey = () => {
    const path = location.pathname
    if (path.startsWith('/resume/edit') || path.startsWith('/resume/preview')) {
      return '/resume'
    }
    return path
  }

  return (
    <Layout className="main-layout">
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        width={260}
        theme="dark"
        className="glass-effect"
        style={{
          background: 'rgba(26, 27, 30, 0.95)',
          overflow: 'hidden',
          height: '100vh',
          position: 'sticky',
          top: 0,
          left: 0,
          borderRight: '1px solid rgba(255, 255, 255, 0.05)',
          display: 'flex',
          flexDirection: 'column'
        }}
      >
        <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
          <div className="logo animate-fade-in" style={{ flexShrink: 0 }}>
            {collapsed ? (
              <span style={{ color: 'var(--color-accent)' }}>A</span>
            ) : (
              <>
                AI<span className="accent">简历</span>
              </>
            )}
          </div>
          <Menu
            theme="dark"
            mode="inline"
            selectedKeys={[getSelectedKey()]}
            items={menuItems}
            onClick={({ key }) => handleMenuClick(key)}
            style={{
              background: 'transparent',
              borderRight: 'none',
              flex: 1
            }}
          />
          {!collapsed && <Encouragement />}
        </div>
      </Sider>
      <Layout className="site-layout">
        <Header className="site-layout-header">
          <Dropdown
            menu={{ items: userMenuItems, onClick: handleUserMenuClick }}
            placement="bottomRight"
          >
            <div className="user-dropdown">
              <Avatar
                icon={<UserOutlined />}
                style={{
                  backgroundColor: 'var(--color-accent)',
                  color: 'var(--color-ink)',
                }}
              />
              <span className="user-name">{user?.name || user?.email}</span>
            </div>
          </Dropdown>
        </Header>
        <Content className="site-layout-content">
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}

export default MainLayout
