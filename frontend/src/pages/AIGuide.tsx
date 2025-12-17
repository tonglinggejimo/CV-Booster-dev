import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Card,
  Input,
  Button,
  Select,
  Steps,
  Form,
  message,
  Space,
  Spin,
} from 'antd'
import { RobotOutlined, CheckCircleOutlined } from '@ant-design/icons'
// 修改点1：引入 resumeApi
import { llmApi, resumeApi } from '../services/api'
import { llmLogger } from '../utils/logger'

const { TextArea } = Input
const { Option } = Select

interface MissingQuestion {
  field_path: string
  question: string
  required: boolean
  hint?: string
  field_type: string
}

function AIGuidePage() {
  const [currentStep, setCurrentStep] = useState(0)
  const [loading, setLoading] = useState(false)
  const [sessionId, setSessionId] = useState<string>('')
  
  // 修改点2：正确解构 state，我们需要读取 structuredData
  const [structuredData, setStructuredData] = useState<any>(null)
  
  const [missingQuestions, setMissingQuestions] = useState<MissingQuestion[]>([])
  const [answers, setAnswers] = useState<Record<string, string>>({})
  const [isComplete, setIsComplete] = useState(false)
  const navigate = useNavigate()

  const [form] = Form.useForm()

  // Step 1: Submit raw text
  const handleIntake = async (values: {
    raw_text: string
    target_position?: string
    target_industry?: string
  }) => {
    llmLogger.info('Starting intake', {
      textLength: values.raw_text.length,
      targetPosition: values.target_position,
      targetIndustry: values.target_industry,
    })

    setLoading(true)
    try {
      const response = await llmApi.intake({
        raw_text: values.raw_text,
        language: 'zh-CN',
        target_position: values.target_position,
        target_industry: values.target_industry,
      })

      const { session_id, structured_data_draft, missing_questions } = response.data.data
      llmLogger.info('Intake complete', {
        sessionId: session_id,
        questionsCount: missing_questions.length,
      })

      setSessionId(session_id)
      setStructuredData(structured_data_draft)
      setMissingQuestions(missing_questions)
      setCurrentStep(1)

      if (missing_questions.length === 0) {
        llmLogger.info('No questions needed, moving to complete')
        setIsComplete(true)
        setCurrentStep(2)
      }
    } catch (error) {
      llmLogger.error('Intake failed', error)
    } finally {
      setLoading(false)
    }
  }

  // Step 2: Submit answers
  const handleAnswerSubmit = async () => {
    // 检查必填项 - 使用带 index 的 key 格式
    const missingAnswers = missingQuestions
      .filter((q) => q.required)
      .filter((q, index) => {
        const answerKey = `${q.field_path}_${index}`
        return !answers[answerKey]?.trim()
      })

    if (missingAnswers.length > 0) {
      llmLogger.warn('Missing required answers', {
        missingFields: missingAnswers.map((q) => q.field_path),
      })
      message.error('请填写所有必填项')
      return
    }

    setLoading(true)
    try {
      // 将带 index 的 key 转换回原始的 field_path
      const answersArray = missingQuestions
        .map((q, index) => {
          const answerKey = `${q.field_path}_${index}`
          const value = answers[answerKey]?.trim()
          if (value) {
            return { field_path: q.field_path, answer_text: value }
          }
          return null
        })
        .filter((item): item is { field_path: string; answer_text: string } => item !== null)

      const response = await llmApi.answer({
        session_id: sessionId,
        answers: answersArray,
        auto_llm_review: true,
      })

      const { structured_data, missing_questions, is_complete } = response.data.data
      
      // 这里 structured_data 里包含了完整的手机号和邮箱，我们将它存入 state
      setStructuredData(structured_data)
      setMissingQuestions(missing_questions)
      setAnswers({})
      setIsComplete(is_complete)

      if (is_complete || missing_questions.length === 0) {
        setCurrentStep(2)
      }
    } catch (error) {
      llmLogger.error('Answer submission failed', error)
    } finally {
      setLoading(false)
    }
  }

  // Step 3: Commit and save (修改点3：实现双重保存策略)
  const handleCommit = async () => {
    const title = form.getFieldValue('title') || 'AI生成的简历'
    llmLogger.info('Committing session', {
      sessionId: sessionId,
      title: title,
    })

    setLoading(true)
    try {
      // 1. 先调用 commit 创建档案 (这一步可能会丢数据，但能拿到 ID)
      const response = await llmApi.commit(sessionId, { title })
      const { profile_id } = response.data.data

      llmLogger.info('Session committed, starting double-save strategy', {
        profileId: profile_id,
      })

      // 2. 双重保险：利用前端手里完整的 structuredData，再次强制更新一次
      if (structuredData) {
        // 合并 title，防止 update 覆盖掉标题
        const finalData = {
          ...structuredData,
          title: title,
          // 确保语言等元数据也带上
          language: 'zh-CN', 
          target_position: form.getFieldValue('target_position'),
          target_industry: form.getFieldValue('target_industry')
        }
        
        await resumeApi.update(profile_id, finalData)
        llmLogger.info('Double-save completed successfully')
      }

      message.success('简历创建成功')
      navigate(`/resume/edit/${profile_id}`)
    } catch (error) {
      llmLogger.error('Commit failed', error)
    } finally {
      setLoading(false)
    }
  }

  const steps = [
    { title: '输入信息', description: '粘贴简历内容' },
    { title: 'AI补充', description: '回答追问问题' },
    { title: '保存简历', description: '确认并保存' },
  ]

  return (
    <div className="ai-guide-page animate-fade-in">
      <Card className="guide-card">
        <Steps
          current={currentStep}
          items={steps}
          style={{ marginBottom: 40 }}
        />

        <Spin spinning={loading}>
          {currentStep === 0 && (
            <Form form={form} layout="vertical" onFinish={handleIntake}>
              <div className="ai-banner">
                <div className="ai-banner-icon">
                  <RobotOutlined />
                </div>
                <div className="ai-banner-content">
                  <h3>AI 简历生成助手</h3>
                  <p>
                    将你的简历内容或个人经历粘贴到下方，AI 将自动整理成结构化简历，并引导你补充缺失信息。
                  </p>
                </div>
              </div>

              <Form.Item
                name="raw_text"
                label="简历内容"
                rules={[
                  { required: true, message: '请输入简历内容' },
                  { min: 10, message: '内容太短，请提供更多信息' },
                ]}
              >
                <TextArea
                  rows={12}
                  placeholder={`请粘贴你的简历内容，例如：
我叫张三，2022年毕业于北京大学计算机科学与技术专业，获得本科学位。
工作经历：2022年7月至今在某互联网公司担任前端工程师，主要负责公司核心产品的前端开发工作。主导了首页重构项目，将页面加载时间降低了30%。
技能：熟悉 JavaScript、TypeScript、React、Vue 等前端技术栈。`}
                  style={{
                    fontSize: '15px',
                    lineHeight: 1.7,
                  }}
                />
              </Form.Item>

              <Space size={24} wrap>
                <Form.Item name="target_position" label="目标岗位" style={{ marginBottom: 0 }}>
                  <Input placeholder="例如：前端工程师" style={{ width: 200 }} />
                </Form.Item>
                <Form.Item name="target_industry" label="目标行业" style={{ marginBottom: 0 }}>
                  <Select placeholder="选择行业" style={{ width: 200 }} allowClear>
                    <Option value="互联网">互联网</Option>
                    <Option value="金融">金融</Option>
                    <Option value="教育">教育</Option>
                    <Option value="医疗">医疗</Option>
                    <Option value="制造业">制造业</Option>
                    <Option value="其他">其他</Option>
                  </Select>
                </Form.Item>
              </Space>

              <Form.Item style={{ marginTop: 32 }}>
                <Button type="primary" htmlType="submit" size="large">
                  开始 AI 分析
                </Button>
              </Form.Item>
            </Form>
          )}

          {currentStep === 1 && (
            <div>
              <div className="ai-banner">
                <div className="ai-banner-icon">
                  <RobotOutlined />
                </div>
                <div className="ai-banner-content">
                  <h3>请补充以下信息</h3>
                  <p>
                    AI 已分析你的简历，以下问题可以帮助完善简历内容。
                  </p>
                </div>
              </div>

              {missingQuestions.length > 0 ? (
                <div className="questions-section">
                  {missingQuestions.map((question, index) => {
                    // 使用 index 作为 key 的一部分，避免重复 field_path 导致的 key 冲突
                    // 同时使用带 index 的 key 来存储答案，确保每个输入框独立
                    const answerKey = `${question.field_path}_${index}`
                    return (
                      <div key={answerKey} className="question-item">
                        <div className="question-label">
                          <span className="question-number">{index + 1}.</span>
                          {question.question}
                          {question.required && (
                            <span className="required">*</span>
                          )}
                        </div>
                        <Input
                          value={answers[answerKey] || ''}
                          onChange={(e) =>
                            setAnswers({
                              ...answers,
                              [answerKey]: e.target.value,
                            })
                          }
                          placeholder={question.hint || '请输入（可选）'}
                          size="large"
                        />
                        {question.hint && (
                          <div className="question-hint">{question.hint}</div>
                        )}
                      </div>
                    )
                  })}
                </div>
              ) : (
                <div className="no-questions">
                  <CheckCircleOutlined style={{ fontSize: 48, color: '#52c41a', marginBottom: 16 }} />
                  <h3>信息已足够完整</h3>
                  <p>AI 认为你提供的信息已经比较完整，可以直接保存简历。</p>
                </div>
              )}

              <Space style={{ marginTop: 32 }}>
                <Button size="large" onClick={() => setCurrentStep(0)}>
                  上一步
                </Button>
                {missingQuestions.length > 0 && (
                  <Button type="primary" size="large" onClick={handleAnswerSubmit}>
                    提交答案
                  </Button>
                )}
                <Button
                  type={missingQuestions.length === 0 ? "primary" : "default"}
                  size="large"
                  onClick={() => {
                    setIsComplete(missingQuestions.length === 0)
                    setCurrentStep(2)
                  }}
                >
                  {missingQuestions.length === 0 ? '继续' : '跳过，直接保存'}
                </Button>
              </Space>
            </div>
          )}

          {currentStep === 2 && (
            <div className="complete-state">
              <div className="complete-state-icon">
                <CheckCircleOutlined />
              </div>
              <h2>简历信息收集完成</h2>
              <p>
                {isComplete
                  ? 'AI 已完成简历信息整理，点击下方按钮保存你的简历。'
                  : '你选择了跳过部分问题，简历可能不够完整，但你可以稍后继续编辑。'}
              </p>

              <Form.Item
                label="简历名称"
                style={{ maxWidth: 320, margin: '0 auto 32px', textAlign: 'left' }}
              >
                <Input
                  value={form.getFieldValue('title')}
                  onChange={(e) => form.setFieldValue('title', e.target.value)}
                  placeholder="例如：前端开发-社招版"
                  size="large"
                />
              </Form.Item>

              <Space size={16}>
                <Button size="large" onClick={() => setCurrentStep(1)}>
                  返回修改
                </Button>
                <Button type="primary" size="large" onClick={handleCommit}>
                  保存简历
                </Button>
              </Space>
            </div>
          )}
        </Spin>
      </Card>
    </div>
  )
}

export default AIGuidePage