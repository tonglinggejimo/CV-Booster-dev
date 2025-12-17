import { useState, useRef, useCallback, useEffect } from 'react'
import { Modal, Button, message } from 'antd'
import ReactCrop, { Crop, PixelCrop, centerCrop, makeAspectCrop } from 'react-image-crop'
import 'react-image-crop/dist/ReactCrop.css'

interface AvatarCropperProps {
  visible: boolean
  imageFile: File | null
  onCancel: () => void
  onCropComplete: (croppedImageData: string) => void
}

// Standard ID photo aspect ratio (width:height = 295:413 ≈ 0.714)
const ASPECT_RATIO = 295 / 413

function centerAspectCrop(
  mediaWidth: number,
  mediaHeight: number,
  aspect: number
): Crop {
  return centerCrop(
    makeAspectCrop(
      {
        unit: '%',
        width: 90,
      },
      aspect,
      mediaWidth,
      mediaHeight
    ),
    mediaWidth,
    mediaHeight
  )
}

function AvatarCropper({ visible, imageFile, onCancel, onCropComplete }: AvatarCropperProps) {
  const [imgSrc, setImgSrc] = useState<string>('')
  const [crop, setCrop] = useState<Crop>()
  const [completedCrop, setCompletedCrop] = useState<PixelCrop>()
  const [loading, setLoading] = useState(false)
  const imgRef = useRef<HTMLImageElement>(null)

  // Load image when file changes
  useEffect(() => {
    if (imageFile && visible) {
      const reader = new FileReader()
      reader.addEventListener('load', () => {
        setImgSrc(reader.result?.toString() || '')
        setCrop(undefined)
        setCompletedCrop(undefined)
      })
      reader.readAsDataURL(imageFile)
    } else if (!visible) {
      setImgSrc('')
      setCrop(undefined)
      setCompletedCrop(undefined)
    }
  }, [imageFile, visible])

  // Reset state when modal opens with new image
  const handleImageLoad = useCallback(
    (e: React.SyntheticEvent<HTMLImageElement>) => {
      const { width, height } = e.currentTarget
      setCrop(centerAspectCrop(width, height, ASPECT_RATIO))
    },
    []
  )

  // Generate cropped image
  const getCroppedImg = useCallback(async (): Promise<string> => {
    const image = imgRef.current
    if (!image || !completedCrop) {
      throw new Error('No image or crop data')
    }

    const canvas = document.createElement('canvas')
    const ctx = canvas.getContext('2d')
    if (!ctx) {
      throw new Error('No 2d context')
    }

    const scaleX = image.naturalWidth / image.width
    const scaleY = image.naturalHeight / image.height

    // Set output size (standard ID photo size)
    const outputWidth = 295
    const outputHeight = 413

    canvas.width = outputWidth
    canvas.height = outputHeight

    // Fill with white background
    ctx.fillStyle = '#ffffff'
    ctx.fillRect(0, 0, outputWidth, outputHeight)

    // Calculate source coordinates
    const sourceX = completedCrop.x * scaleX
    const sourceY = completedCrop.y * scaleY
    const sourceWidth = completedCrop.width * scaleX
    const sourceHeight = completedCrop.height * scaleY

    // Draw the cropped region
    ctx.drawImage(
      image,
      sourceX,
      sourceY,
      sourceWidth,
      sourceHeight,
      0,
      0,
      outputWidth,
      outputHeight
    )

    // Convert to base64
    return canvas.toDataURL('image/jpeg', 0.9)
  }, [completedCrop])

  const handleConfirm = async () => {
    if (!completedCrop) {
      message.warning('请先选择裁剪区域')
      return
    }

    setLoading(true)
    try {
      const croppedImage = await getCroppedImg()
      onCropComplete(croppedImage)
    } catch (error) {
      console.error('Crop failed:', error)
      message.error('裁剪失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  const handleCancel = () => {
    setImgSrc('')
    setCrop(undefined)
    setCompletedCrop(undefined)
    onCancel()
  }

  return (
    <Modal
      title="裁剪证件照"
      open={visible}
      onCancel={handleCancel}
      width={600}
      footer={[
        <Button key="cancel" onClick={handleCancel}>
          取消
        </Button>,
        <Button
          key="confirm"
          type="primary"
          loading={loading}
          onClick={handleConfirm}
        >
          确认裁剪
        </Button>,
      ]}
      destroyOnClose
    >
      <div style={{ marginBottom: 16 }}>
        <p style={{ color: '#666', fontSize: 13, marginBottom: 8 }}>
          拖动选择框调整裁剪区域，将自动裁剪为标准证件照尺寸（295×413像素）
        </p>
      </div>

      {imgSrc && (
        <div
          style={{
            display: 'flex',
            justifyContent: 'center',
            background: '#f5f5f5',
            borderRadius: 8,
            padding: 16,
            maxHeight: 450,
            overflow: 'auto',
          }}
        >
          <ReactCrop
            crop={crop}
            onChange={(_, percentCrop) => setCrop(percentCrop)}
            onComplete={(c) => setCompletedCrop(c)}
            aspect={ASPECT_RATIO}
            minWidth={50}
            minHeight={70}
          >
            <img
              ref={imgRef}
              alt="Crop preview"
              src={imgSrc}
              style={{
                maxWidth: '100%',
                maxHeight: 400,
              }}
              onLoad={handleImageLoad}
            />
          </ReactCrop>
        </div>
      )}

      {!imgSrc && (
        <div
          style={{
            textAlign: 'center',
            padding: 60,
            color: '#999',
          }}
        >
          加载图片中...
        </div>
      )}
    </Modal>
  )
}

export default AvatarCropper
