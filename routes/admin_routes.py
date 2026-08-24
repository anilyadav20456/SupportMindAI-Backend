from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, User, Ticket, Category, KnowledgeArticle

admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')

def verify_admin():
    user_id = get_jwt_identity()
    user = User.query.get(int(user_id)) if user_id else None
    if not user or user.role != 'admin':
        return None
    return user

@admin_bp.route('/users', methods=['GET'])
@jwt_required()
def get_users():
    admin = verify_admin()
    if not admin:
        return jsonify({'error': 'Admin access required'}), 403

    role_filter = request.args.get('role')
    query = User.query

    if role_filter:
        query = query.filter_by(role=role_filter)

    users = query.order_by(User.created_at.desc()).all()
    return jsonify({'users': [u.to_dict() for u in users]}), 200

@admin_bp.route('/users', methods=['POST'])
@jwt_required()
def create_user():
    admin = verify_admin()
    if not admin:
        return jsonify({'error': 'Admin access required'}), 403

    data = request.get_json() or {}
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '').strip()
    role = data.get('role', 'agent')

    if not name or not email or not password:
        return jsonify({'error': 'Name, email, and password required'}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Email already registered'}), 409

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({'message': f'User ({role}) created successfully', 'user': user.to_dict()}), 201

@admin_bp.route('/users/<int:user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    admin = verify_admin()
    if not admin:
        return jsonify({'error': 'Admin access required'}), 403

    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    data = request.get_json() or {}
    if 'role' in data and data['role'] in ['admin', 'agent', 'customer']:
        user.role = data['role']
    if 'is_active' in data:
        user.is_active = bool(data['is_active'])
    if 'name' in data:
        user.name = data['name'].strip()

    db.session.commit()
    return jsonify({'message': 'User updated successfully', 'user': user.to_dict()}), 200

@admin_bp.route('/analytics', methods=['GET'])
@jwt_required()
def get_analytics():
    admin = verify_admin()
    if not admin:
        return jsonify({'error': 'Admin access required'}), 403

    total_tickets = Ticket.query.count()
    open_tickets = Ticket.query.filter_by(status='open').count()
    in_progress_tickets = Ticket.query.filter_by(status='in_progress').count()
    resolved_tickets = Ticket.query.filter_by(status='resolved').count()
    closed_tickets = Ticket.query.filter_by(status='closed').count()

    # Priority breakdown
    priority_counts = {
        'low': Ticket.query.filter_by(priority='low').count(),
        'medium': Ticket.query.filter_by(priority='medium').count(),
        'high': Ticket.query.filter_by(priority='high').count(),
        'urgent': Ticket.query.filter_by(priority='urgent').count(),
    }

    # Category breakdown
    categories = Category.query.all()
    category_stats = []
    for cat in categories:
        cnt = Ticket.query.filter_by(category_id=cat.id).count()
        category_stats.append({
            'name': cat.name,
            'count': cnt,
            'color': cat.color
        })

    # Sentiment breakdown
    sentiment_stats = {
        'positive': Ticket.query.filter_by(sentiment='positive').count(),
        'neutral': Ticket.query.filter_by(sentiment='neutral').count(),
        'negative': Ticket.query.filter_by(sentiment='negative').count(),
    }

    # Agent Performance
    agents = User.query.filter_by(role='agent').all()
    agent_stats = []
    for ag in agents:
        assigned = Ticket.query.filter_by(agent_id=ag.id).count()
        resolved = Ticket.query.filter_by(agent_id=ag.id, status='resolved').count()
        closed = Ticket.query.filter_by(agent_id=ag.id, status='closed').count()
        agent_stats.append({
            'id': ag.id,
            'name': ag.name,
            'email': ag.email,
            'assigned': assigned,
            'resolved': resolved + closed,
            'avatar': ag.to_dict()['avatar']
        })

    return jsonify({
        'summary': {
            'total_tickets': total_tickets,
            'open_tickets': open_tickets,
            'in_progress_tickets': in_progress_tickets,
            'resolved_tickets': resolved_tickets,
            'closed_tickets': closed_tickets,
            'resolution_rate': round((resolved_tickets + closed_tickets) / total_tickets * 100, 1) if total_tickets > 0 else 0
        },
        'priority_stats': priority_counts,
        'category_stats': category_stats,
        'sentiment_stats': sentiment_stats,
        'agent_stats': agent_stats
    }), 200

@admin_bp.route('/categories', methods=['GET', 'POST'])
@jwt_required()
def manage_categories():
    admin = verify_admin()
    if not admin:
        return jsonify({'error': 'Admin access required'}), 403

    if request.method == 'POST':
        data = request.get_json() or {}
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        icon = data.get('icon', 'HelpCircle')
        color = data.get('color', 'indigo')

        if not name:
            return jsonify({'error': 'Category name is required'}), 400

        if Category.query.filter_by(name=name).first():
            return jsonify({'error': 'Category name already exists'}), 409

        cat = Category(name=name, description=description, icon=icon, color=color)
        db.session.add(cat)
        db.session.commit()
        return jsonify({'message': 'Category created', 'category': cat.to_dict()}), 201

    categories = Category.query.all()
    return jsonify({'categories': [c.to_dict() for c in categories]}), 200
