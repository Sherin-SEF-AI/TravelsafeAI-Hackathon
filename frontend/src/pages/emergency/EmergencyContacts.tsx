import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Plus, Edit2, Trash2, Phone, Mail, Users, Star, Check } from 'lucide-react';
import './Emergency.css';

interface EmergencyContact {
    id: string;
    name: string;
    relationship: string;
    phone: string;
    email?: string;
    priority: number;
    share_location: boolean;
    send_sms_on_sos: boolean;
}

export function EmergencyContacts() {
    const navigate = useNavigate();
    const [contacts, setContacts] = useState<EmergencyContact[]>([]);
    const [showAddForm, setShowAddForm] = useState(false);
    const [editingContact, setEditingContact] = useState<EmergencyContact | null>(null);
    const [isLoading, setIsLoading] = useState(true);

    // Form state
    const [formData, setFormData] = useState({
        name: '',
        relationship: '',
        phone: '',
        email: '',
        priority: 2,
        share_location: true,
        send_sms_on_sos: true,
    });

    useEffect(() => {
        fetchContacts();
    }, []);

    const fetchContacts = async () => {
        setIsLoading(true);
        try {
            const res = await fetch('/api/v1/emergency/contacts?user_id=demo-user');
            if (res.ok) {
                const data = await res.json();
                setContacts(data.contacts || []);
            }
        } catch (e) {
            console.error('Failed to fetch contacts:', e);
        } finally {
            setIsLoading(false);
        }
    };

    const handleSubmit = async () => {
        try {
            const res = await fetch('/api/v1/emergency/contacts?user_id=demo-user', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(formData),
            });

            if (res.ok) {
                await fetchContacts();
                setShowAddForm(false);
                resetForm();
            }
        } catch (e) {
            console.error('Failed to add contact:', e);
        }
    };

    const handleDelete = async (contactId: string) => {
        if (!confirm('Delete this emergency contact?')) return;

        try {
            await fetch(`/api/v1/emergency/contacts/${contactId}`, { method: 'DELETE' });
            await fetchContacts();
        } catch (e) {
            console.error('Failed to delete contact:', e);
        }
    };

    const resetForm = () => {
        setFormData({
            name: '',
            relationship: '',
            phone: '',
            email: '',
            priority: 2,
            share_location: true,
            send_sms_on_sos: true,
        });
    };

    const getPriorityLabel = (priority: number) => {
        switch (priority) {
            case 1: return 'Primary';
            case 2: return 'Secondary';
            case 3: return 'Tertiary';
            default: return 'Contact';
        }
    };

    return (
        <div className="emergency-contacts-page">
            {/* Header */}
            <div className="page-header">
                <button className="back-button" onClick={() => navigate('/emergency')}>
                    <ArrowLeft size={24} />
                </button>
                <h1>Emergency Contacts</h1>
                <button className="add-button" onClick={() => setShowAddForm(true)}>
                    <Plus size={24} />
                </button>
            </div>

            {/* Info Banner */}
            <div className="info-banner">
                <Users size={20} />
                <p>These contacts will be notified automatically when you activate SOS.</p>
            </div>

            {/* Contacts List */}
            {isLoading ? (
                <div className="loading-state">Loading contacts...</div>
            ) : contacts.length === 0 ? (
                <div className="empty-state">
                    <Users size={48} />
                    <h3>No Emergency Contacts</h3>
                    <p>Add contacts who should be notified in an emergency.</p>
                    <button className="add-first-button" onClick={() => setShowAddForm(true)}>
                        Add Your First Contact
                    </button>
                </div>
            ) : (
                <div className="contacts-list">
                    {contacts.map((contact) => (
                        <div key={contact.id} className="contact-card">
                            <div className="contact-priority">
                                <Star size={16} fill={contact.priority === 1 ? 'currentColor' : 'none'} />
                                <span>{getPriorityLabel(contact.priority)}</span>
                            </div>

                            <div className="contact-info">
                                <h3>{contact.name}</h3>
                                <span className="relationship">{contact.relationship}</span>
                            </div>

                            <div className="contact-details">
                                <a href={`tel:${contact.phone}`} className="contact-phone">
                                    <Phone size={16} />
                                    {contact.phone}
                                </a>
                                {contact.email && (
                                    <a href={`mailto:${contact.email}`} className="contact-email">
                                        <Mail size={16} />
                                        {contact.email}
                                    </a>
                                )}
                            </div>

                            <div className="contact-features">
                                {contact.share_location && <span className="feature-tag">Location</span>}
                                {contact.send_sms_on_sos && <span className="feature-tag">SMS</span>}
                            </div>

                            <div className="contact-actions">
                                <button className="edit-btn" onClick={() => setEditingContact(contact)}>
                                    <Edit2 size={18} />
                                </button>
                                <button className="delete-btn" onClick={() => handleDelete(contact.id)}>
                                    <Trash2 size={18} />
                                </button>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* Add/Edit Form Modal */}
            {(showAddForm || editingContact) && (
                <div className="modal-overlay">
                    <div className="modal-content">
                        <h2>{editingContact ? 'Edit Contact' : 'Add Emergency Contact'}</h2>

                        <div className="form-group">
                            <label>Name</label>
                            <input
                                type="text"
                                value={formData.name}
                                onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                                placeholder="Full name"
                            />
                        </div>

                        <div className="form-group">
                            <label>Relationship</label>
                            <select
                                value={formData.relationship}
                                onChange={(e) => setFormData(prev => ({ ...prev, relationship: e.target.value }))}
                            >
                                <option value="">Select...</option>
                                <option value="spouse">Spouse</option>
                                <option value="parent">Parent</option>
                                <option value="sibling">Sibling</option>
                                <option value="child">Child</option>
                                <option value="friend">Friend</option>
                                <option value="other">Other</option>
                            </select>
                        </div>

                        <div className="form-group">
                            <label>Phone</label>
                            <input
                                type="tel"
                                value={formData.phone}
                                onChange={(e) => setFormData(prev => ({ ...prev, phone: e.target.value }))}
                                placeholder="+1 555-123-4567"
                            />
                        </div>

                        <div className="form-group">
                            <label>Email (optional)</label>
                            <input
                                type="email"
                                value={formData.email}
                                onChange={(e) => setFormData(prev => ({ ...prev, email: e.target.value }))}
                                placeholder="email@example.com"
                            />
                        </div>

                        <div className="form-group">
                            <label>Priority</label>
                            <div className="priority-options">
                                {[1, 2, 3].map((p) => (
                                    <button
                                        key={p}
                                        className={`priority-option ${formData.priority === p ? 'active' : ''}`}
                                        onClick={() => setFormData(prev => ({ ...prev, priority: p }))}
                                    >
                                        {getPriorityLabel(p)}
                                    </button>
                                ))}
                            </div>
                        </div>

                        <div className="form-group toggles">
                            <label className="toggle-item">
                                <input
                                    type="checkbox"
                                    checked={formData.share_location}
                                    onChange={(e) => setFormData(prev => ({ ...prev, share_location: e.target.checked }))}
                                />
                                <span>Share location during SOS</span>
                            </label>

                            <label className="toggle-item">
                                <input
                                    type="checkbox"
                                    checked={formData.send_sms_on_sos}
                                    onChange={(e) => setFormData(prev => ({ ...prev, send_sms_on_sos: e.target.checked }))}
                                />
                                <span>Send SMS during SOS</span>
                            </label>
                        </div>

                        <div className="modal-actions">
                            <button className="cancel-btn" onClick={() => { setShowAddForm(false); setEditingContact(null); resetForm(); }}>
                                Cancel
                            </button>
                            <button className="save-btn" onClick={handleSubmit}>
                                <Check size={18} />
                                Save Contact
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
