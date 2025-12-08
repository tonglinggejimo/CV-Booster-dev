import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Button, Space, Spin, message, Divider } from 'antd'
import {
  ArrowLeftOutlined,
  DownloadOutlined,
  PrinterOutlined,
  EditOutlined,
} from '@ant-design/icons'
import { documentApi } from '../services/api'

function ResumePreviewPage() {
  const { docId } = useParams<{ docId: string }>()
  const [loading, setLoading] = useState(true)
  const [exporting, setExporting] = useState(false)
  const [documentData, setDocumentData] = useState<any>(null)
  const navigate = useNavigate()

  useEffect(() => {
    fetchDocument()
  }, [docId])

  const fetchDocument = async () => {
    setLoading(true)
    try {
      const response = await documentApi.get(docId!)
      setDocumentData(response.data.data)
    } catch (error) {
      // Error handled by interceptor
    } finally {
      setLoading(false)
    }
  }

  const handleExportPDF = async () => {
    setExporting(true)
    try {
      const response = await documentApi.export(docId!, 'pdf')
      const data = response.data.data

      if (data.pdf_url) {
        // Download from URL
        window.open(data.pdf_url, '_blank')
      } else if (data.html) {
        // Use browser print
        handlePrint()
      } else {
        message.error('PDF导出失败')
      }
    } catch (error) {
      // Error handled by interceptor
    } finally {
      setExporting(false)
    }
  }

  const handlePrint = () => {
    const printWindow = window.open('', '_blank')
    if (printWindow && documentData?.render_data?.html) {
      printWindow.document.write(documentData.render_data.html)
      printWindow.document.close()
      printWindow.focus()
      setTimeout(() => {
        printWindow.print()
      }, 500)
    }
  }

  if (loading) {
    return (
      <div className="loading-container">
        <Spin size="large" />
      </div>
    )
  }

  return (
    <div className="preview-page">
      <div className="preview-content">
        <div className="preview-frame">
          {documentData?.render_data?.html ? (
            <iframe
              srcDoc={documentData.render_data.html}
              style={{
                width: '100%',
                height: '100%',
                minHeight: '800px',
                border: 'none',
              }}
              title="Resume Preview"
            />
          ) : (
            <div
              style={{
                padding: 60,
                textAlign: 'center',
                color: 'var(--color-stone)',
              }}
            >
              无法加载预览内容
            </div>
          )}
        </div>
      </div>

      <div className="preview-actions">
        <h3>操作</h3>
        <Divider style={{ borderColor: 'var(--color-pearl)', margin: '16px 0' }} />

        <Space direction="vertical" style={{ width: '100%' }} size="middle">
          <Button
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate(-1)}
            block
            size="large"
          >
            返回编辑
          </Button>

          <Button
            type="primary"
            icon={<DownloadOutlined />}
            onClick={handleExportPDF}
            loading={exporting}
            block
            size="large"
          >
            导出 PDF
          </Button>

          <Button
            icon={<PrinterOutlined />}
            onClick={handlePrint}
            block
            size="large"
          >
            打印
          </Button>

          <Divider style={{ borderColor: 'var(--color-pearl)', margin: '16px 0' }} />

          <Button
            icon={<EditOutlined />}
            onClick={() => {
              if (documentData?.profile_id) {
                navigate(`/resume/edit/${documentData.profile_id}`)
              }
            }}
            block
            size="large"
          >
            继续编辑简历
          </Button>
        </Space>

        <Divider style={{ borderColor: 'var(--color-pearl)', margin: '24px 0 16px' }} />

        <div
          style={{
            color: 'var(--color-stone)',
            fontSize: 13,
            lineHeight: 1.6,
          }}
        >
          <p style={{ fontWeight: 500, marginBottom: 8 }}>提示：</p>
          <ul style={{ paddingLeft: 16, margin: 0 }}>
            <li>点击「导出 PDF」下载简历文件</li>
            <li>点击「打印」直接打印简历</li>
            <li>如需修改内容，点击「返回编辑」</li>
          </ul>
        </div>
      </div>
    </div>
  )
}

export default ResumePreviewPage
