import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, Row, Col, Tag, Spin, message } from 'antd'
import { FileTextOutlined } from '@ant-design/icons'
import { templateApi } from '../services/api'

interface Template {
  template_id: string
  name: string
  description: string
  supported_language: string
  tags: string[]
  thumbnail_url?: string
}

function TemplatesPage() {
  const [loading, setLoading] = useState(true)
  const [templates, setTemplates] = useState<Template[]>([])
  const navigate = useNavigate()

  useEffect(() => {
    fetchTemplates()
  }, [])

  const fetchTemplates = async () => {
    setLoading(true)
    try {
      const response = await templateApi.list()
      setTemplates(response.data.data.list)
    } catch (error) {
      // Error handled by interceptor
    } finally {
      setLoading(false)
    }
  }

  const getLanguageLabel = (lang: string) => {
    const map: Record<string, string> = {
      'zh-CN': '中文',
      'en-US': 'English',
      multi: '多语言',
    }
    return map[lang] || lang
  }

  const getTagStyle = (tag: string) => {
    const styles: Record<string, { bg: string; color: string }> = {
      professional: { bg: 'rgba(58, 107, 140, 0.1)', color: '#3a6b8c' },
      tech: { bg: 'rgba(61, 140, 100, 0.1)', color: '#3d8c64' },
      campus: { bg: 'rgba(140, 100, 61, 0.1)', color: '#8c6a3d' },
      student: { bg: 'rgba(100, 140, 61, 0.1)', color: '#648c3d' },
      english: { bg: 'rgba(107, 58, 140, 0.1)', color: '#6b3a8c' },
      modern: { bg: 'rgba(140, 58, 107, 0.1)', color: '#8c3a6b' },
      creative: { bg: 'rgba(201, 162, 39, 0.12)', color: '#c9a227' },
      design: { bg: 'rgba(196, 69, 54, 0.1)', color: '#c44536' },
    }
    return styles[tag] || { bg: 'var(--color-cream)', color: 'var(--color-stone)' }
  }

  return (
    <div className="templates-page animate-fade-in">
      <div className="page-header">
        <div>
          <h1>模板库</h1>
          <p className="page-description">选择一个精美模板来生成你的专业简历</p>
        </div>
      </div>

      <Spin spinning={loading}>
        {templates.length === 0 && !loading ? (
          <div className="empty-state">
            <div className="empty-state-icon">
              <FileTextOutlined />
            </div>
            <h3>暂无可用模板</h3>
            <p>模板库正在准备中，请稍后再来</p>
          </div>
        ) : (
          <Row gutter={[24, 24]}>
            {templates.map((template, index) => (
              <Col
                xs={24}
                sm={12}
                md={8}
                lg={6}
                key={template.template_id}
                className={`animate-slide-up stagger-${Math.min(index + 1, 6)}`}
              >
                <Card
                  className="template-card"
                  hoverable
                  cover={
                    <div className="template-thumbnail">
                      {template.thumbnail_url ? (
                        <img
                          src={template.thumbnail_url}
                          alt={template.name}
                          style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                        />
                      ) : (
                        <FileTextOutlined />
                      )}
                    </div>
                  }
                  onClick={() => {
                    message.info(`模板「${template.name}」已选择，请在简历编辑页面生成预览`)
                    navigate('/resume')
                  }}
                >
                  <Card.Meta
                    title={template.name}
                    description={
                      <div>
                        <p className="template-description">
                          {template.description}
                        </p>
                        <div className="template-tags">
                          <Tag
                            style={{
                              background: 'var(--color-accent-soft)',
                              color: 'var(--color-accent)',
                              border: 'none',
                            }}
                          >
                            {getLanguageLabel(template.supported_language)}
                          </Tag>
                          {template.tags?.slice(0, 2).map((tag) => {
                            const style = getTagStyle(tag)
                            return (
                              <Tag
                                key={tag}
                                style={{
                                  background: style.bg,
                                  color: style.color,
                                  border: 'none',
                                }}
                              >
                                {tag}
                              </Tag>
                            )
                          })}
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
    </div>
  )
}

export default TemplatesPage
