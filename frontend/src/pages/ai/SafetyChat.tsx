import { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Send, Bot, User, ThumbsUp, ThumbsDown, Loader2, Sparkles, Eye, Mic, MicOff, Shield, Gamepad2 } from 'lucide-react';
import './SafetyChat.css';

interface Message {
    role: 'user' | 'assistant';
    content: string;
    sources?: { type: string; source: string; title: string }[];
    timestamp: string;
}

interface ConversationState {
    id: string | null;
    messages: Message[];
    isLoading: boolean;
}

const SUGGESTED_QUESTIONS = [
    "Is Paris safe to travel to right now?",
    "What are the cultural customs in Japan?",
    "Emergency numbers in Thailand",
    "Is it safe for solo female travelers in Dubai?",
];

export function SafetyChat() {
    const navigate = useNavigate();
    const messagesEndRef = useRef<HTMLDivElement>(null);
    const inputRef = useRef<HTMLInputElement>(null);

    const [input, setInput] = useState('');
    const [conversation, setConversation] = useState<ConversationState>({
        id: null,
        messages: [],
        isLoading: false,
    });
    const [feedbackGiven, setFeedbackGiven] = useState<Set<number>>(new Set());

    // Auto-scroll to bottom when messages change
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [conversation.messages]);

    const sendMessage = async (message: string) => {
        if (!message.trim() || conversation.isLoading) return;

        const userMessage: Message = {
            role: 'user',
            content: message,
            timestamp: new Date().toISOString(),
        };

        setConversation(prev => ({
            ...prev,
            messages: [...prev.messages, userMessage],
            isLoading: true,
        }));
        setInput('');

        try {
            const response = await fetch('/api/v1/ai/chat?user_id=demo-user', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message,
                    conversation_id: conversation.id,
                }),
            });

            if (response.ok) {
                const data = await response.json();

                const assistantMessage: Message = {
                    role: 'assistant',
                    content: data.message,
                    sources: data.sources,
                    timestamp: new Date().toISOString(),
                };

                setConversation(prev => ({
                    id: data.conversation_id,
                    messages: [...prev.messages, assistantMessage],
                    isLoading: false,
                }));
            } else {
                throw new Error('Failed to get response');
            }
        } catch (error) {
            // Add error message
            setConversation(prev => ({
                ...prev,
                messages: [...prev.messages, {
                    role: 'assistant',
                    content: 'Sorry, I encountered an error. Please try again.',
                    timestamp: new Date().toISOString(),
                }],
                isLoading: false,
            }));
        }
    };

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        sendMessage(input);
    };

    const handleSuggestedQuestion = (question: string) => {
        sendMessage(question);
    };

    const handleFeedback = async (messageIndex: number, helpful: boolean) => {
        if (!conversation.id || feedbackGiven.has(messageIndex)) return;

        try {
            await fetch('/api/v1/ai/feedback', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    conversation_id: conversation.id,
                    message_index: messageIndex,
                    helpful,
                }),
            });

            setFeedbackGiven(prev => new Set([...prev, messageIndex]));
        } catch (error) {
            console.error('Failed to submit feedback:', error);
        }
    };

    const renderMarkdown = (content: string) => {
        // Simple markdown rendering
        return content
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/^## (.*$)/gm, '<h3>$1</h3>')
            .replace(/^- (.*$)/gm, '<li>$1</li>')
            .replace(/\n/g, '<br />');
    };

    const [isListening, setIsListening] = useState(false);
    const recognitionRef = useRef<any>(null);

    useEffect(() => {
        if ('webkitSpeechRecognition' in window) {
            const SpeechRecognition = (window as any).webkitSpeechRecognition;
            recognitionRef.current = new SpeechRecognition();
            recognitionRef.current.continuous = false;
            recognitionRef.current.interimResults = false;

            recognitionRef.current.onresult = (event: any) => {
                const transcript = event.results[0][0].transcript;
                setInput(transcript);
                // Optional: Auto-send
                // sendMessage(transcript);
            };

            recognitionRef.current.onend = () => {
                setIsListening(false);
            };
        }
    }, []);

    const toggleListening = () => {
        if (!recognitionRef.current) {
            alert("Voice input not supported in this browser.");
            return;
        }

        if (isListening) {
            recognitionRef.current.stop();
            setIsListening(false);
        } else {
            recognitionRef.current.start();
            setIsListening(true);
        }
    };

    return (
        <div className="safety-chat-page">
            {/* Header */}
            <div className="chat-header">
                <button className="back-button" onClick={() => navigate(-1)}>
                    <ArrowLeft size={24} />
                </button>
                <div className="header-title">
                    <Sparkles size={20} />
                    <h1>Safety Assistant</h1>
                </div>
                <button className="vision-mode-btn" onClick={() => navigate('/ai/vision')} title="Switch to Vision Mode">
                    <Eye size={20} />
                    <span>Vision</span>
                </button>
                <button className="vision-mode-btn" style={{ marginLeft: 8 }} onClick={() => navigate('/ai/guardian')} title="Guardian Mode">
                    <Shield size={20} />
                    <span>Guardian</span>
                </button>
                <button className="vision-mode-btn" style={{ marginLeft: 8 }} onClick={() => navigate('/ai/simulator')} title="Training Sim">
                    <Gamepad2 size={20} />
                    <span>Sim</span>
                </button>
            </div>

            {/* Messages Area */}
            <div className="messages-container">
                {/* Welcome message if no messages */}
                {conversation.messages.length === 0 && (
                    <div className="welcome-section">
                        <div className="welcome-icon">
                            <Bot size={48} />
                        </div>
                        <h2>Ask me anything about travel safety</h2>
                        <p>I can help with safety information, cultural guidance, emergency contacts, and more.</p>

                        <div className="suggested-questions">
                            <span className="suggestions-label">Try asking:</span>
                            {SUGGESTED_QUESTIONS.map((question, i) => (
                                <button
                                    key={i}
                                    className="suggestion-chip"
                                    onClick={() => handleSuggestedQuestion(question)}
                                >
                                    {question}
                                </button>
                            ))}
                        </div>
                    </div>
                )}

                {/* Messages */}
                {conversation.messages.map((message, index) => (
                    <div
                        key={index}
                        className={`message ${message.role}`}
                    >
                        <div className="message-avatar">
                            {message.role === 'user' ? <User size={20} /> : <Bot size={20} />}
                        </div>
                        <div className="message-content">
                            <div
                                className="message-text"
                                dangerouslySetInnerHTML={{ __html: renderMarkdown(message.content) }}
                            />

                            {/* Sources */}
                            {message.sources && message.sources.length > 0 && (
                                <div className="message-sources">
                                    <span>Sources:</span>
                                    {message.sources.map((source, i) => (
                                        <span key={i} className="source-tag">
                                            {source.source}
                                        </span>
                                    ))}
                                </div>
                            )}

                            {/* Feedback buttons for assistant messages */}
                            {message.role === 'assistant' && !feedbackGiven.has(index) && (
                                <div className="message-feedback">
                                    <button onClick={() => handleFeedback(index, true)}>
                                        <ThumbsUp size={16} />
                                    </button>
                                    <button onClick={() => handleFeedback(index, false)}>
                                        <ThumbsDown size={16} />
                                    </button>
                                </div>
                            )}
                            {message.role === 'assistant' && feedbackGiven.has(index) && (
                                <span className="feedback-thanks">Thanks for the feedback!</span>
                            )}
                        </div>
                    </div>
                ))}

                {/* Loading indicator */}
                {conversation.isLoading && (
                    <div className="message assistant loading">
                        <div className="message-avatar">
                            <Bot size={20} />
                        </div>
                        <div className="message-content">
                            <div className="typing-indicator">
                                <Loader2 size={20} className="spin" />
                                <span>Thinking...</span>
                            </div>
                        </div>
                    </div>
                )}

                <div ref={messagesEndRef} />
            </div>

            {/* Input Area */}
            <form className="input-container" onSubmit={handleSubmit}>
                <button
                    type="button"
                    className={`mic-btn ${isListening ? 'listening' : ''}`}
                    onClick={toggleListening}
                    title="Voice Input"
                >
                    {isListening ? <MicOff size={20} /> : <Mic size={20} />}
                </button>
                <input
                    ref={inputRef}
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder={isListening ? "Listening..." : "Ask about travel safety..."}
                    disabled={conversation.isLoading}
                />
                <button
                    type="submit"
                    disabled={!input.trim() || conversation.isLoading}
                >
                    <Send size={20} />
                </button>
            </form>
        </div>
    );
}
