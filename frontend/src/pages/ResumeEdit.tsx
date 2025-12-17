import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Form,
  Input,
  Button,
  Space,
  message,
  Spin,
  Divider,
  Row,
  Col,
  Select,
  Modal,
  Upload,
  Avatar,
} from 'antd'
import {
  PlusOutlined,
  DeleteOutlined,
  SaveOutlined,
  EyeOutlined,
  RobotOutlined,
  UserOutlined,
  CameraOutlined,
  LoadingOutlined,
} from '@ant-design/icons'
import type { UploadProps } from 'antd'
import { resumeApi, templateApi, documentApi, llmApi } from '../services/api'
import AvatarCropper from '../components/AvatarCropper'

const { TextArea } = Input

interface Template {
  template_id: string
  name: string
  description: string
}

function ResumeEditPage() {
  const { profileId } = useParams<{ profileId: string }>()
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [optimizing, setOptimizing] = useState(false)
  const [profileData, setProfileData] = useState<any>(null)
  const [templates, setTemplates] = useState<Template[]>([])
  const [previewModalVisible, setPreviewModalVisible] = useState(false)
  const [selectedTemplate, setSelectedTemplate] = useState<string>('')
  const [generating, setGenerating] = useState(false)
  const [avatarUploading, setAvatarUploading] = useState(false)
  const [avatarUrl, setAvatarUrl] = useState<string | null>(null)
  // Cropper state
  const [cropperVisible, setCropperVisible] = useState(false)
  const [cropImageFile, setCropImageFile] = useState<File | null>(null)
  const navigate = useNavigate()

  const [form] = Form.useForm()

  useEffect(() => {
    fetchData()
  }, [profileId])

  const fetchData = async () => {
    setLoading(true)
    try {
      const [profileRes, templateRes] = await Promise.all([
        resumeApi.get(profileId!),
        templateApi.list(),
      ])
      const data = profileRes.data.data
      setProfileData(data)
      setTemplates(templateRes.data.data.list)
      // Use avatar_base64 if available, otherwise fall back to avatar_url
      const displayAvatar = data.basic_info?.avatar_base64 || data.basic_info?.avatar_url || null
      setAvatarUrl(displayAvatar)
      form.setFieldsValue(data)
    } catch (error) {
      // Error handled by interceptor
    } finally {
      setLoading(false)
    }
  }

  // Avatar upload handler - open cropper instead of direct upload
  const handleAvatarUpload = async (file: File) => {
    // Validate file type
    const isJpgOrPng = file.type === 'image/jpeg' || file.type === 'image/png'
    if (!isJpgOrPng) {
      message.error('只能上传 JPG/PNG 格式的图片')
      return false
    }

    // Validate file size (2MB)
    const isLt2M = file.size / 1024 / 1024 < 2
    if (!isLt2M) {
      message.error('图片大小不能超过 2MB')
      return false
    }

    // Open cropper modal
    setCropImageFile(file)
    setCropperVisible(true)
    return false // Prevent default upload behavior
  }

  // Handle cropped image upload
  const handleCropComplete = async (croppedImageData: string) => {
    setCropperVisible(false)
    setAvatarUploading(true)
    try {
      const response = await resumeApi.uploadCroppedAvatar(profileId!, croppedImageData)
      const { avatar_url, avatar_base64 } = response.data.data
      // Use base64 for display (works immediately without server request)
      setAvatarUrl(avatar_base64 || avatar_url)
      // Update form data with both url and base64
      const currentBasicInfo = form.getFieldValue('basic_info') || {}
      form.setFieldsValue({
        basic_info: { ...currentBasicInfo, avatar_url, avatar_base64 },
      })
      message.success('证件照上传成功')
      // Refresh to get new version
      fetchData()
    } catch (error) {
      // Error handled by interceptor
    } finally {
      setAvatarUploading(false)
      setCropImageFile(null)
    }
  }

  // Handle cropper cancel
  const handleCropCancel = () => {
    setCropperVisible(false)
    setCropImageFile(null)
  }

  // Avatar delete handler
  const handleAvatarDelete = async () => {
    Modal.confirm({
      title: '删除证件照',
      content: '确定要删除当前证件照吗？',
      okText: '确定',
      cancelText: '取消',
      onOk: async () => {
        try {
          await resumeApi.deleteAvatar(profileId!)
          setAvatarUrl(null)
          // Update form data - clear both url and base64
          const currentBasicInfo = form.getFieldValue('basic_info') || {}
          form.setFieldsValue({
            basic_info: { ...currentBasicInfo, avatar_url: null, avatar_base64: null },
          })
          message.success('证件照已删除')
          fetchData()
        } catch (error) {
          // Error handled by interceptor
        }
      },
    })
  }

  const uploadProps: UploadProps = {
    name: 'file',
    showUploadList: false,
    accept: 'image/jpeg,image/png',
    beforeUpload: handleAvatarUpload,
  }

  const handleSave = async () => {
    setSaving(true)
    try {
      const values = form.getFieldsValue()
      await resumeApi.update(profileId!, {
        ...values,
        version: profileData?.version,
      })
      message.success('保存成功')
      // Refresh to get new version
      fetchData()
    } catch (error) {
      // Error handled by interceptor
    } finally {
      setSaving(false)
    }
  }

  const handleAIOptimize = async () => {
    Modal.confirm({
      title: 'AI 智能优化',
      content: 'AI 将根据目标岗位优化你的简历内容，包括个人简介、工作经历、项目描述和技能列表。优化后会自动保存，是否继续？',
      okText: '开始优化',
      cancelText: '取消',
      onOk: async () => {
        setOptimizing(true)
        try {
          // Save current content first
          const values = form.getFieldsValue()
          await resumeApi.update(profileId!, {
            ...values,
            version: profileData?.version,
          })

          // Call AI optimize
          const response = await llmApi.optimize(profileId!)
          const { optimized_data } = response.data.data

          // Update form with optimized data
          if (optimized_data) {
            form.setFieldsValue({
              summary: optimized_data.summary,
              experience_list: optimized_data.experience_list,
              project_list: optimized_data.project_list,
              skill_list: optimized_data.skill_list,
            })
          }

          message.success('AI 优化完成！请检查优化后的内容')
          // Refresh to get updated version
          fetchData()
        } catch (error) {
          // Error handled by interceptor
        } finally {
          setOptimizing(false)
        }
      },
    })
  }

  const handleGeneratePreview = async () => {
    if (!selectedTemplate) {
      message.warning('请选择一个模板')
      return
    }

    setGenerating(true)
    try {
      // Save first
      await handleSave()

      // Generate document
      const response = await documentApi.generate({
        profile_id: profileId!,
        template_id: selectedTemplate,
      })

      const { doc_id } = response.data.data
      navigate(`/resume/preview/${doc_id}`)
    } catch (error) {
      // Error handled by interceptor
    } finally {
      setGenerating(false)
    }
  }

  // Dynamic list field renderer
  const renderListField = (
    name: string,
    label: string,
    fields: { name: string; label: string; type?: string }[]
  ) => (
    <Form.List name={name}>
      {(listFields, { add, remove }) => (
        <div className="section-card">
          <div className="section-header">
            <h3>{label}</h3>
            <Button
              type="dashed"
              icon={<PlusOutlined />}
              onClick={() => add()}
            >
              添加
            </Button>
          </div>
          <div className="section-body">
            {listFields.map(({ key, name: fieldName, ...restField }) => (
              <div key={key} className="list-item">
                <Row gutter={16}>
                  {fields.map((field) => (
                    <Col span={field.type === 'textarea' ? 24 : 12} key={field.name}>
                      <Form.Item
                        {...restField}
                        name={[fieldName, field.name]}
                        label={field.label}
                      >
                        {field.type === 'textarea' ? (
                          <TextArea rows={3} />
                        ) : (
                          <Input />
                        )}
                      </Form.Item>
                    </Col>
                  ))}
                </Row>
                <Button
                  type="link"
                  danger
                  icon={<DeleteOutlined />}
                  onClick={() => remove(fieldName)}
                  style={{ padding: 0 }}
                >
                  删除此项
                </Button>
              </div>
            ))}
            {listFields.length === 0 && (
              <div
                style={{
                  textAlign: 'center',
                  color: 'var(--color-stone)',
                  padding: 32,
                  background: 'var(--color-cream)',
                  borderRadius: 8,
                }}
              >
                暂无数据，点击上方按钮添加
              </div>
            )}
          </div>
        </div>
      )}
    </Form.List>
  )

  if (loading) {
    return (
      <div className="loading-container">
        <Spin size="large" />
      </div>
    )
  }

  return (
    <div className="resume-edit-page animate-fade-in">
      <div className="page-header">
        <div>
          <h1>{profileData?.title || '编辑简历'}</h1>
          <p className="page-description">完善你的简历信息，打造专业的个人简历</p>
        </div>
        <Space size={12}>
          <Button
            icon={<RobotOutlined />}
            size="large"
            onClick={handleAIOptimize}
            loading={optimizing}
          >
            AI 优化
          </Button>
          <Button
            icon={<SaveOutlined />}
            size="large"
            onClick={handleSave}
            loading={saving}
          >
            保存
          </Button>
          <Button
            type="primary"
            icon={<EyeOutlined />}
            size="large"
            onClick={() => setPreviewModalVisible(true)}
          >
            生成预览
          </Button>
        </Space>
      </div>

      <Form form={form} layout="vertical">
        {/* Basic Info */}
        <div className="section-card">
          <div className="section-header">
            <h3>基本信息</h3>
          </div>
          <div className="section-body">
            <Form.Item name={['basic_info', 'avatar_url']} hidden>
              <Input />
            </Form.Item>
            <Form.Item name={['basic_info', 'avatar_base64']} hidden>
              <Input />
            </Form.Item>
            {/* Avatar Upload */}
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: 24, marginBottom: 24 }}>
              <div style={{ textAlign: 'center' }}>
                <Upload {...uploadProps}>
                  <div
                    style={{
                      width: 120,
                      height: 150,
                      border: '2px dashed var(--color-pearl)',
                      borderRadius: 8,
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      justifyContent: 'center',
                      cursor: 'pointer',
                      overflow: 'hidden',
                      background: avatarUrl ? 'transparent' : 'var(--color-cream)',
                      transition: 'all 0.3s',
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.borderColor = 'var(--color-accent)'
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.borderColor = 'var(--color-pearl)'
                    }}
                  >
                    {avatarUploading ? (
                      <LoadingOutlined style={{ fontSize: 32, color: 'var(--color-accent)' }} />
                    ) : avatarUrl ? (
                      <img
                        src={avatarUrl}
                        alt="证件照"
                        style={{
                          width: '100%',
                          height: '100%',
                          objectFit: 'cover',
                        }}
                      />
                    ) : (
                      <>
                        <CameraOutlined style={{ fontSize: 32, color: 'var(--color-stone)' }} />
                        <span style={{ marginTop: 8, color: 'var(--color-stone)', fontSize: 12 }}>
                          上传证件照
                        </span>
                      </>
                    )}
                  </div>
                </Upload>
                {avatarUrl && (
                  <Button
                    type="link"
                    danger
                    size="small"
                    onClick={handleAvatarDelete}
                    style={{ marginTop: 8 }}
                  >
                    删除照片
                  </Button>
                )}
                <div style={{ fontSize: 11, color: 'var(--color-stone)', marginTop: 4 }}>
                  JPG/PNG, 最大 2MB, 支持裁剪
                </div>
              </div>
              <div style={{ flex: 1 }}>
                <Row gutter={16}>
                  <Col span={8}>
                    <Form.Item name="title" label="简历名称">
                      <Input placeholder="例如：前端开发-社招版" />
                    </Form.Item>
                  </Col>
                  <Col span={8}>
                    <Form.Item name="target_position" label="目标岗位">
                      <Input placeholder="例如：前端工程师" />
                    </Form.Item>
                  </Col>
                  <Col span={8}>
                    <Form.Item name="language" label="语言">
                      <Select>
                        <Select.Option value="zh-CN">中文</Select.Option>
                        <Select.Option value="en-US">English</Select.Option>
                      </Select>
                    </Form.Item>
                  </Col>
                </Row>
              </div>
            </div>

            <Divider style={{ borderColor: 'var(--color-pearl)' }}>个人信息</Divider>

            <Row gutter={16}>
              <Col span={8}>
                <Form.Item name={['basic_info', 'full_name']} label="姓名">
                  <Input />
                </Form.Item>
              </Col>
              <Col span={8}>
                <Form.Item name={['basic_info', 'email']} label="邮箱">
                  <Input type="email" />
                </Form.Item>
              </Col>
              <Col span={8}>
                <Form.Item name={['basic_info', 'phone']} label="电话">
                  <Input />
                </Form.Item>
              </Col>
              <Col span={8}>
                <Form.Item name={['basic_info', 'location']} label="所在城市">
                  <Input />
                </Form.Item>
              </Col>
              <Col span={8}>
                <Form.Item name={['basic_info', 'github']} label="GitHub">
                  <Input placeholder="https://github.com/xxx" />
                </Form.Item>
              </Col>
              <Col span={8}>
                <Form.Item name={['basic_info', 'linkedin']} label="LinkedIn">
                  <Input placeholder="https://linkedin.com/in/xxx" />
                </Form.Item>
              </Col>
            </Row>
          </div>
        </div>

        {/* Summary */}
        <div className="section-card">
          <div className="section-header">
            <h3>个人简介</h3>
          </div>
          <div className="section-body">
            <Form.Item name="summary" style={{ marginBottom: 0 }}>
              <TextArea
                rows={4}
                placeholder="简要介绍你的工作经验、技能特长和职业目标..."
                style={{ fontSize: 15, lineHeight: 1.7 }}
              />
            </Form.Item>
          </div>
        </div>

        {/* Education */}
        {renderListField('education_list', '教育背景', [
          { name: 'school_name', label: '学校名称' },
          { name: 'degree', label: '学位' },
          { name: 'major', label: '专业' },
          { name: 'start_date', label: '开始时间' },
          { name: 'end_date', label: '结束时间' },
          { name: 'gpa', label: 'GPA' },
          { name: 'description', label: '描述', type: 'textarea' },
        ])}

        {/* Experience */}
        {renderListField('experience_list', '工作经历', [
          { name: 'company_name', label: '公司名称' },
          { name: 'job_title', label: '职位' },
          { name: 'start_date', label: '开始时间' },
          { name: 'end_date', label: '结束时间' },
          { name: 'location', label: '工作地点' },
          { name: 'description', label: '工作描述', type: 'textarea' },
        ])}

        {/* Projects */}
        {renderListField('project_list', '项目经历', [
          { name: 'project_name', label: '项目名称' },
          { name: 'role', label: '担任角色' },
          { name: 'start_date', label: '开始时间' },
          { name: 'end_date', label: '结束时间' },
          { name: 'description', label: '项目描述', type: 'textarea' },
        ])}

        {/* Skills */}
        {renderListField('skill_list', '专业技能', [
          { name: 'name', label: '技能名称' },
          { name: 'level', label: '熟练程度' },
          { name: 'years', label: '使用年限' },
        ])}

        {/* Achievements */}
        {renderListField('achievement_list', '获奖经历', [
          { name: 'name', label: '奖项名称' },
          { name: 'date', label: '获奖时间' },
          { name: 'description', label: '描述', type: 'textarea' },
        ])}

        {/* Certificates */}
        {renderListField('certificate_list', '证书资质', [
          { name: 'name', label: '证书名称' },
          { name: 'date', label: '获得时间' },
        ])}
      </Form>

      {/* Preview Modal */}
      <Modal
        title="选择模板生成预览"
        open={previewModalVisible}
        onCancel={() => setPreviewModalVisible(false)}
        onOk={handleGeneratePreview}
        confirmLoading={generating}
        okText="生成预览"
        cancelText="取消"
      >
        <Form.Item label="选择模板" required style={{ marginTop: 16 }}>
          <Select
            value={selectedTemplate}
            onChange={setSelectedTemplate}
            placeholder="请选择一个模板"
            style={{ width: '100%' }}
            size="large"
          >
            {templates.map((tpl) => (
              <Select.Option key={tpl.template_id} value={tpl.template_id}>
                {tpl.name} - {tpl.description}
              </Select.Option>
            ))}
          </Select>
        </Form.Item>
      </Modal>

      {/* Avatar Cropper Modal */}
      <AvatarCropper
        visible={cropperVisible}
        imageFile={cropImageFile}
        onCancel={handleCropCancel}
        onCropComplete={handleCropComplete}
      />
    </div>
  )
}

export default ResumeEditPage
