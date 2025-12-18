import { useState, useRef, useEffect } from 'react'
import { Send, Loader2, User, Sparkles } from 'lucide-react'
import './ChatInterface.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

interface ChatInterfaceProps {
    location?: { lat: number; lng: number } | null
    initialMessage?: string
}

interface Message {
    id: string
    role: 'user' | 'assistant'
    content: string
    timestamp: Date
}

export default function ChatInterface({ location, initialMessage }: ChatInterfaceProps) {
    const [messages, setMessages] = useState<Message[]>([
        {
            id: 'initial',
            role: 'assistant',
            content: initialMessage || "Hi! I'm your AI safety assistant powered by GPT-4. Ask me anything about travel safety, cultural guidance, or emergency information.",
            timestamp: new Date()
        }
    ])
    const [input, setInput] = useState('')
    const [loading, setLoading] = useState(false)
    const messagesEndRef = useRef<HTMLDivElement>(null)

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }

    useEffect(() => {
        scrollToBottom()
    }, [messages])

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault()
        if (!input.trim() || loading) return

        const userMessage: Message = {
            id: `user-${Date.now()}`,
            role: 'user',
            content: input.trim(),
            timestamp: new Date()
        }

        setMessages(prev => [...prev, userMessage])
        const currentInput = input.trim()
        setInput('')
        setLoading(true)

        try {
            const response = await fetch(`${API_URL}/api/chat/`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: currentInput,
                    user_id: 'web_user',
                    location: location ? { lat: location.lat, lng: location.lng } : null
                })
            })

            if (response.ok) {
                const data = await response.json()
                const assistantMessage: Message = {
                    id: `assistant-${Date.now()}`,
                    role: 'assistant',
                    content: data.response,
                    timestamp: new Date()
                }
                setMessages(prev => [...prev, assistantMessage])
            } else {
                const errorData = await response.json().catch(() => ({}))
                const assistantMessage: Message = {
                    id: `assistant-${Date.now()}`,
                    role: 'assistant',
                    content: `I encountered an issue connecting to the AI service. Error: ${errorData.detail || response.statusText}. Please ensure the backend server is running.`,
                    timestamp: new Date()
                }
                setMessages(prev => [...prev, assistantMessage])
            }
        } catch (error) {
            const assistantMessage: Message = {
                id: `assistant-${Date.now()}`,
                role: 'assistant',
                content: `Unable to connect to the server. Please make sure the backend is running on ${API_URL}. Error: ${error}`,
                timestamp: new Date()
            }
            setMessages(prev => [...prev, assistantMessage])
        }

        setLoading(false)
    }

    const suggestedQuestions = [
        "Is Japan safe for tourists?",
        "Cultural tips for Saudi Arabia",
        "Emergency numbers in Thailand",
    ]

    return (
        <div className="chat-interface">
            <div className="chat-messages">
                {messages.map(message => (
                    <div
                        key={message.id}
                        className={`chat-message ${message.role}`}
                    >
                        <div className="message-avatar">
                            {message.role === 'user' ? (
                                <User size={18} />
                            ) : (
                                <Sparkles size={18} />
                            )}
                        </div>
                        <div className="message-content">
                            <div className="message-text" dangerouslySetInnerHTML={{
                                __html: message.content
                                    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                                    .replace(/\n/g, '<br/>')
                            }} />
                            <span className="message-time">
                                {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                            </span>
                        </div>
                    </div>
                ))}

                {loading && (
                    <div className="chat-message assistant">
                        <div className="message-avatar">
                            <Sparkles size={18} />
                        </div>
                        <div className="message-content">
                            <div className="typing-indicator">
                                <span></span>
                                <span></span>
                                <span></span>
                            </div>
                        </div>
                    </div>
                )}

                <div ref={messagesEndRef} />
            </div>

            {messages.length === 1 && (
                <div className="suggested-questions">
                    {suggestedQuestions.map(q => (
                        <button
                            key={q}
                            className="suggestion-btn"
                            onClick={() => setInput(q)}
                        >
                            {q}
                        </button>
                    ))}
                </div>
            )}

            <form className="chat-input-form" onSubmit={handleSubmit}>
                <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder="Ask about travel safety..."
                    disabled={loading}
                    className="chat-input"
                />
                <button
                    type="submit"
                    className="send-btn"
                    disabled={!input.trim() || loading}
                >
                    {loading ? <Loader2 size={20} className="animate-spin" /> : <Send size={20} />}
                </button>
            </form>
        </div>
    )
}
