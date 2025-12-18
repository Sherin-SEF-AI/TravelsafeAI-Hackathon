import { useState, useRef } from 'react'
import { Camera, Upload, Shield, AlertTriangle, CheckCircle, Eye, RefreshCw } from 'lucide-react'
import './SafetySentinel.css'

interface VisionResult {
    safety_score: number
    risk_level: string
    observations: string[]
    recommendation: string
}

export const SafetySentinel = () => {
    const [image, setImage] = useState<string | null>(null)
    const [analyzing, setAnalyzing] = useState(false)
    const [result, setResult] = useState<VisionResult | null>(null)
    const [cameraActive, setCameraActive] = useState(false)

    const videoRef = useRef<HTMLVideoElement>(null)
    const fileInputRef = useRef<HTMLInputElement>(null)

    const startCamera = async () => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } })
            if (videoRef.current) {
                videoRef.current.srcObject = stream
                setCameraActive(true)
                setResult(null)
                setImage(null)
            }
        } catch (err) {
            console.error("Camera error:", err)
            alert("Could not access camera. Please upload a photo.")
        }
    }

    const capturePhoto = () => {
        if (videoRef.current) {
            const canvas = document.createElement('canvas')
            canvas.width = videoRef.current.videoWidth
            canvas.height = videoRef.current.videoHeight
            canvas.getContext('2d')?.drawImage(videoRef.current, 0, 0)

            const dataUrl = canvas.toDataURL('image/jpeg')
            setImage(dataUrl)
            stopCamera()
        }
    }

    const stopCamera = () => {
        if (videoRef.current && videoRef.current.srcObject) {
            const stream = videoRef.current.srcObject as MediaStream
            stream.getTracks().forEach(track => track.stop())
            setCameraActive(false)
        }
    }

    const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (file) {
            const reader = new FileReader()
            reader.onloadend = () => {
                setImage(reader.result as string)
                setResult(null)
            }
            reader.readAsDataURL(file)
        }
    }

    const analyzeImage = async () => {
        if (!image) return

        setAnalyzing(true)

        // Strip prefix for base64
        const base64Image = image.split(',')[1]

        try {
            const response = await fetch(`${import.meta.env.VITE_API_URL}/api/v1/ai/vision`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ image: base64Image })
            })

            if (response.ok) {
                const data = await response.json()
                setResult(data)
            } else {
                throw new Error("Analysis failed")
            }
        } catch (error) {
            alert("Safety analysis failed. Please try again.")
        } finally {
            setAnalyzing(false)
        }
    }

    const reset = () => {
        setImage(null)
        setResult(null)
        setCameraActive(false)
    }

    return (
        <div className="sentinel-page">
            <div className="sentinel-header">
                <div className="agent-badge">
                    <Eye size={20} />
                    <span>AGENT: SENTINEL</span>
                </div>
                <h1>Safety Vision</h1>
                <p>AI-Powered Visual Risk Assessment</p>
            </div>

            <div className="sentinel-viewport">
                {!image && !cameraActive && (
                    <div className="sentinel-emptystate">
                        <div className="scan-grid-bg"></div>
                        <Shield size={64} className="hero-icon" />
                        <h2>Analyze Your Surroundings</h2>
                        <p>Upload a photo or use camera to detect safety risks instantly.</p>

                        <div className="action-buttons">
                            <button className="btn-primary" onClick={startCamera}>
                                <Camera size={20} />
                                Open Camera
                            </button>
                            <button className="btn-secondary" onClick={() => fileInputRef.current?.click()}>
                                <Upload size={20} />
                                Upload Photo
                            </button>
                            <input
                                type="file"
                                ref={fileInputRef}
                                hidden
                                accept="image/*"
                                onChange={handleFileUpload}
                            />
                        </div>
                    </div>
                )}

                {cameraActive && (
                    <div className="camera-view">
                        <video ref={videoRef} autoPlay playsInline muted />
                        <div className="camera-overlay">
                            <div className="scan-line"></div>
                            <div className="corner tl"></div>
                            <div className="corner tr"></div>
                            <div className="corner bl"></div>
                            <div className="corner br"></div>
                        </div>
                        <button className="capture-btn" onClick={capturePhoto}>
                            <div className="inner-circle"></div>
                        </button>
                    </div>
                )}

                {image && (
                    <div className="image-preview">
                        <img src={image} alt="Analysis Target" />
                        {analyzing && (
                            <div className="scanning-overlay">
                                <div className="radar-sweep"></div>
                                <div className="scan-text">ANALYZING SAFETY PARAMETERS...</div>
                            </div>
                        )}
                    </div>
                )}
            </div>

            {image && !analyzing && !result && (
                <div className="control-panel">
                    <button className="btn-primary" onClick={analyzeImage}>
                        <Shield size={20} />
                        Run Safety Analysis
                    </button>
                    <button className="btn-text" onClick={reset}>
                        Retake
                    </button>
                </div>
            )}

            {result && (
                <div className="analysis-result fade-in">
                    <div className={`score-ring risk-${result.risk_level.toLowerCase()}`}>
                        <div className="score-value">{result.safety_score}</div>
                        <div className="score-label">SAFETY SCORE</div>
                    </div>

                    <div className="result-details">
                        <h3 className={`risk-badge risk-${result.risk_level.toLowerCase()}`}>
                            RISK LEVEL: {result.risk_level}
                        </h3>

                        <div className="recommendation">
                            <AlertTriangle size={20} />
                            <p>{result.recommendation}</p>
                        </div>

                        <ul className="observations-list">
                            {result.observations.map((obs, idx) => (
                                <li key={idx}>
                                    <CheckCircle size={16} />
                                    {obs}
                                </li>
                            ))}
                        </ul>

                        <button className="btn-secondary full-width" onClick={reset}>
                            <RefreshCw size={18} />
                            New Scan
                        </button>
                    </div>
                </div>
            )}
        </div>
    )
}
