import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Card,
  Row,
  Col,
  Button,
  Modal,
  Input,
  message,
  Dropdown,
  Tag,
  Spin,
} from 'antd'
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  MoreOutlined,
  FileTextOutlined,
  FontSizeOutlined,
} from '@ant-design/icons'
import { resumeApi } from '../services/api'
import dayjs from 'dayjs'

// 引入 MenuProps 类型用于类型检查 (可选，但为了解决你的报错，下面的 getMenuItems 写法最关键)
import type { MenuProps } from 'antd'

interface ResumeItem {
  profile_id: string
  title: string
  language: string
  target_position: string
  updated_at: string
}

function ResumeListPage() {
  const [loading, setLoading] = useState(true)
  const [resumes, setResumes] = useState<ResumeItem[]>([])
  const [deleteModalVisible, setDeleteModalVisible] = useState(false)
  const [selectedResume, setSelectedResume] = useState<ResumeItem | null>(null)
  const [renameModalVisible, setRenameModalVisible] = useState(false)
  const [newTitle, setNewTitle] = useState('')
  const navigate = useNavigate()

  const fetchResumes = async () => {
    setLoading(true)
    try {
      const response = await resumeApi.list({ page: 1, pageSize: 50 })
      setResumes(response.data.data.list)
    } catch (error) {
      // Error handled by interceptor
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchResumes()
  }, [])

  const handleDelete = async () => {
    if (!selectedResume) return

    try {
      await resumeApi.delete(selectedResume.profile_id)
      message.success('删除成功')
      setDeleteModalVisible(false)
      fetchResumes()
    } catch (error) {
      // Error handled by interceptor
    }
  }

  const handleRename = async () => {
    if (!selectedResume || !newTitle.trim()) return

    try {
      await resumeApi.update(selectedResume.profile_id, { title: newTitle })
      message.success('重命名成功')
      setRenameModalVisible(false)
      fetchResumes()
    } catch (error) {
      // Error handled by interceptor
    }
  }

  // [关键修复]：将 domEvent 类型改为 any，解决 MouseEvent 和 KeyboardEvent 的类型冲突
  const getMenuItems = (resume: ResumeItem): MenuProps['items'] => [
    {
      key: 'edit',
      icon: <EditOutlined />,
      label: '编辑内容',
      // 这里使用 any 是最简单有效的，因为我们只关心 stopPropagation
      onClick: ({ domEvent }: { domEvent: any }) => {
        domEvent.stopPropagation()
        navigate(`/resume/edit/${resume.profile_id}`)
      },
    },
    {
      key: 'rename',
      icon: <FontSizeOutlined />,
      label: '重命名',
      onClick: ({ domEvent }: { domEvent: any }) => {
        domEvent.stopPropagation()
        setSelectedResume(resume)
        setNewTitle(resume.title || '')
        setRenameModalVisible(true)
      },
    },
    {
      type: 'divider',
    },
    {
      key: 'delete',
      icon: <DeleteOutlined />,
      label: '删除简历',
      danger: true,
      onClick: ({ domEvent }: { domEvent: any }) => {
        domEvent.stopPropagation()
        setSelectedResume(resume)
        setDeleteModalVisible(true)
      },
    },
  ]

  return (
    <div className="resume-list-page animate-fade-in">
      <div className="page-header">
        <div>
          <h1>我的简历</h1>
          <p className="page-description">管理你的所有简历，随时编辑和导出</p>
        </div>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          size="large"
          onClick={() => navigate('/resume/new')}
        >
          AI生成简历
        </Button>
      </div>

      <Spin spinning={loading}>
        {resumes.length === 0 && !loading ? (
          <div className="empty-state">
            <div className="empty-state-icon">
              <FileTextOutlined />
            </div>
            <h3>暂无简历</h3>
            <p>开始创建你的第一份专业简历吧</p>
            <Button
              type="primary"
              icon={<PlusOutlined />}
              size="large"
              onClick={() => navigate('/resume/new')}
            >
              创建第一份简历
            </Button>
          </div>
        ) : (
          <Row gutter={[24, 24]}>
            {resumes.map((resume, index) => (
              <Col
                xs={24}
                sm={12}
                md={8}
                lg={6}
                key={resume.profile_id}
                className={`animate-fade-in-up delay-${Math.min((index + 1) * 100, 500)}`}
              >
                <Card
                  className="resume-card"
                  hoverable
                  // 点击卡片主体仍然跳转
                  onClick={() => navigate(`/resume/edit/${resume.profile_id}`)}
                  actions={[
                    <EditOutlined
                      key="edit"
                      onClick={(e) => {
                        e.stopPropagation()
                        navigate(`/resume/edit/${resume.profile_id}`)
                      }}
                    />,
                    <Dropdown
                      key="more"
                      menu={{ items: getMenuItems(resume) }}
                      trigger={['click']}
                    >
                      <MoreOutlined onClick={(e) => e.stopPropagation()} />
                    </Dropdown>,
                  ]}
                >
                  <Card.Meta
                    avatar={
                      <div className="resume-icon">
                        <FileTextOutlined />
                      </div>
                    }
                    title={resume.title || '未命名简历'}
                    description={
                      <div>
                        <div className="resume-meta">
                          {resume.target_position && (
                            <Tag
                              style={{
                                background: 'var(--color-accent-soft)',
                                color: 'var(--color-accent)',
                                border: 'none',
                              }}
                            >
                              {resume.target_position}
                            </Tag>
                          )}
                          <Tag
                            style={{
                              background: 'var(--color-cream)',
                              color: 'var(--color-stone)',
                              border: '1px solid var(--color-pearl)',
                            }}
                          >
                            {resume.language === 'zh-CN' ? '中文' : 'English'}
                          </Tag>
                        </div>
                        <div className="resume-date">
                          更新于 {dayjs(resume.updated_at).format('YYYY-MM-DD HH:mm')}
                        </div>
                      </div>
                    }
                  />
                </Card>
              </Col>
            ))}
          </Row>
        )}
      </Spin>

      {/* Delete Modal */}
      <Modal
        title="确认删除"
        open={deleteModalVisible}
        onOk={handleDelete}
        onCancel={() => setDeleteModalVisible(false)}
        okText="删除"
        cancelText="取消"
        okButtonProps={{ danger: true }}
      >
        <p>确定要删除「{selectedResume?.title || '未命名简历'}」吗？此操作不可恢复。</p>
      </Modal>

      {/* Rename Modal */}
      <Modal
        title="重命名简历"
        open={renameModalVisible}
        onOk={handleRename}
        onCancel={() => setRenameModalVisible(false)}
        okText="保存"
        cancelText="取消"
      >
        <Input
          value={newTitle}
          onChange={(e) => setNewTitle(e.target.value)}
          placeholder="请输入简历名称"
          size="large"
          onPressEnter={handleRename}
        />
      </Modal>
    </div>
  )
}

export default ResumeListPage