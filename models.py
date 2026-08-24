from datetime import datetime
import uuid
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='customer') # admin, agent, customer
    avatar = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    customer_tickets = db.relationship('Ticket', foreign_keys='Ticket.customer_id', backref='customer', lazy='dynamic')
    assigned_tickets = db.relationship('Ticket', foreign_keys='Ticket.agent_id', backref='agent', lazy='dynamic')
    replies = db.relationship('TicketReply', backref='user', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'avatar': self.avatar or f"https://api.dicebear.com/7.x/avataaars/svg?seed={self.email}",
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    description = db.Column(db.String(255), nullable=True)
    icon = db.Column(db.String(50), default='HelpCircle')
    color = db.Column(db.String(20), default='indigo')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    tickets = db.relationship('Ticket', backref='category', lazy='dynamic')
    articles = db.relationship('KnowledgeArticle', backref='category', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'icon': self.icon,
            'color': self.color,
            'ticket_count': self.tickets.count(),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Ticket(db.Model):
    __tablename__ = 'tickets'

    id = db.Column(db.Integer, primary_key=True)
    ticket_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    agent_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    
    subject = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(20), nullable=False, default='medium') # low, medium, high, urgent
    status = db.Column(db.String(20), nullable=False, default='open') # open, in_progress, pending_customer, resolved, closed
    sentiment = db.Column(db.String(20), default='neutral') # positive, neutral, negative
    tags = db.Column(db.String(255), nullable=True) # comma separated
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    resolved_at = db.Column(db.DateTime, nullable=True)

    replies = db.relationship('TicketReply', backref='ticket', cascade='all, delete-orphan', order_by='TicketReply.created_at.asc()')
    attachments = db.relationship('Attachment', backref='ticket', cascade='all, delete-orphan')

    @staticmethod
    def generate_ticket_number():
        return f"TICK-{uuid.uuid4().hex[:6].upper()}"

    def to_dict(self, include_replies=False):
        data = {
            'id': self.id,
            'ticket_number': self.ticket_number,
            'customer_id': self.customer_id,
            'customer': self.customer.to_dict() if self.customer else None,
            'agent_id': self.agent_id,
            'agent': self.agent.to_dict() if self.agent else None,
            'category_id': self.category_id,
            'category': self.category.to_dict() if self.category else None,
            'subject': self.subject,
            'description': self.description,
            'priority': self.priority,
            'status': self.status,
            'sentiment': self.sentiment,
            'tags': self.tags.split(',') if self.tags else [],
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'reply_count': len(self.replies),
            'attachment_count': len(self.attachments)
        }
        
        if include_replies:
            data['replies'] = [r.to_dict() for r in self.replies]
            data['attachments'] = [a.to_dict() for a in self.attachments]
            
        return data

class TicketReply(db.Model):
    __tablename__ = 'ticket_replies'

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('tickets.id', ondelete='CASCADE'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_internal = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    attachments = db.relationship('Attachment', backref='reply', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'ticket_id': self.ticket_id,
            'user_id': self.user_id,
            'user': self.user.to_dict() if self.user else None,
            'message': self.message,
            'is_internal': self.is_internal,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'attachments': [a.to_dict() for a in self.attachments]
        }

class Attachment(db.Model):
    __tablename__ = 'attachments'

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('tickets.id', ondelete='CASCADE'), nullable=True)
    reply_id = db.Column(db.Integer, db.ForeignKey('ticket_replies.id', ondelete='CASCADE'), nullable=True)
    uploaded_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    filename = db.Column(db.String(255), nullable=False)
    original_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer, default=0)
    file_type = db.Column(db.String(100), default='application/octet-stream')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'ticket_id': self.ticket_id,
            'reply_id': self.reply_id,
            'filename': self.filename,
            'original_name': self.original_name,
            'file_size': self.file_size,
            'file_type': self.file_type,
            'url': f"/api/attachments/{self.id}/download",
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class KnowledgeArticle(db.Model):
    __tablename__ = 'knowledge_articles'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    content = db.Column(db.Text, nullable=False)
    excerpt = db.Column(db.String(500), nullable=True)
    status = db.Column(db.String(20), default='published') # draft, published
    views = db.Column(db.Integer, default=0)
    helpful_count = db.Column(db.Integer, default=0)
    unhelpful_count = db.Column(db.Integer, default=0)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    author = db.relationship('User', foreign_keys=[author_id])

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'category_id': self.category_id,
            'category': self.category.to_dict() if self.category else None,
            'content': self.content,
            'excerpt': self.excerpt or (self.content[:150] + '...' if len(self.content) > 150 else self.content),
            'status': self.status,
            'views': self.views,
            'helpful_count': self.helpful_count,
            'unhelpful_count': self.unhelpful_count,
            'author_name': self.author.name if self.author else 'System',
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
