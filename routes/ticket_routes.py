import os
import werkzeug
from datetime import datetime
from flask import Blueprint, request, jsonify, send_from_directory, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, User, Ticket, TicketReply, Category, Attachment
from services.ai_service import AIService

ticket_bp = Blueprint('ticket', __name__, url_prefix='/api')

def get_current_user_obj():
    user_id = get_jwt_identity()
    return User.query.get(int(user_id)) if user_id else None

@ticket_bp.route('/tickets', methods=['GET'])
@jwt_required()
def get_tickets():
    current_user = get_current_user_obj()
    if not current_user:
        return jsonify({'error': 'Unauthorized'}), 401

    status = request.args.get('status')
    priority = request.args.get('priority')
    category_id = request.args.get('category_id')
    search = request.args.get('search')
    assigned_filter = request.args.get('assigned')

    query = Ticket.query

    # Role-based scoping
    if current_user.role == 'customer':
        query = query.filter_by(customer_id=current_user.id)
    elif current_user.role == 'agent':
        if assigned_filter == 'me':
            query = query.filter_by(agent_id=current_user.id)
        elif assigned_filter == 'unassigned':
            query = query.filter_by(agent_id=None)

    # Filters
    if status and status != 'all':
        query = query.filter_by(status=status)
    if priority and priority != 'all':
        query = query.filter_by(priority=priority)
    if category_id and category_id != 'all':
        try:
            query = query.filter_by(category_id=int(category_id))
        except ValueError:
            pass

    if search:
        search_term = f"%{search}%"
        query = query.filter(
            (Ticket.subject.ilike(search_term)) |
            (Ticket.description.ilike(search_term)) |
            (Ticket.ticket_number.ilike(search_term))
        )

    tickets = query.order_by(Ticket.updated_at.desc()).all()
    return jsonify({'tickets': [t.to_dict() for t in tickets]}), 200

@ticket_bp.route('/tickets', methods=['POST'])
@jwt_required()
def create_ticket():
    current_user = get_current_user_obj()
    if not current_user:
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.get_json() or {}
    subject = data.get('subject', '').strip()
    description = data.get('description', '').strip()
    category_id = data.get('category_id')
    priority = data.get('priority')

    if not subject or not description:
        return jsonify({'error': 'Subject and description are required'}), 400

    # Auto AI assistance for categorization & priority if missing
    categories = Category.query.all()
    ai_result = AIService.categorize_and_prioritize(subject, description, categories)

    if not priority or priority not in ['low', 'medium', 'high', 'urgent']:
        priority = ai_result['priority']

    if not category_id and ai_result['category_id']:
        category_id = ai_result['category_id']

    ticket = Ticket(
        ticket_number=Ticket.generate_ticket_number(),
        customer_id=current_user.id,
        category_id=category_id,
        subject=subject,
        description=description,
        priority=priority,
        status='open',
        sentiment=ai_result['sentiment'],
        tags=','.join(ai_result['tags'])
    )

    db.session.add(ticket)
    db.session.commit()

    return jsonify({
        'message': 'Ticket created successfully',
        'ticket': ticket.to_dict(include_replies=True),
        'ai_analysis': ai_result
    }), 201

@ticket_bp.route('/tickets/<int:ticket_id>', methods=['GET'])
@jwt_required()
def get_ticket_detail(ticket_id):
    current_user = get_current_user_obj()
    ticket = Ticket.query.get(ticket_id)

    if not ticket:
        return jsonify({'error': 'Ticket not found'}), 404

    if current_user.role == 'customer' and ticket.customer_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403

    ticket_data = ticket.to_dict(include_replies=True)

    # If customer viewing, filter out internal notes
    if current_user.role == 'customer':
        ticket_data['replies'] = [r for r in ticket_data['replies'] if not r.get('is_internal')]

    return jsonify({'ticket': ticket_data}), 200

@ticket_bp.route('/tickets/<int:ticket_id>', methods=['PUT'])
@jwt_required()
def update_ticket(ticket_id):
    current_user = get_current_user_obj()
    ticket = Ticket.query.get(ticket_id)

    if not ticket:
        return jsonify({'error': 'Ticket not found'}), 404

    # Only agents or admins or owner customer closing their own ticket can update
    if current_user.role == 'customer' and ticket.customer_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403

    data = request.get_json() or {}

    if 'status' in data:
        new_status = data['status']
        if new_status in ['open', 'in_progress', 'pending_customer', 'resolved', 'closed']:
            ticket.status = new_status
            if new_status in ['resolved', 'closed'] and not ticket.resolved_at:
                ticket.resolved_at = datetime.utcnow()

    if current_user.role in ['agent', 'admin']:
        if 'priority' in data and data['priority'] in ['low', 'medium', 'high', 'urgent']:
            ticket.priority = data['priority']
        if 'category_id' in data:
            ticket.category_id = data['category_id']
        if 'agent_id' in data:
            agent_id = data['agent_id']
            if agent_id == 'me':
                ticket.agent_id = current_user.id
            elif agent_id is None:
                ticket.agent_id = None
            else:
                ticket.agent_id = int(agent_id)

    ticket.updated_at = datetime.utcnow()
    db.session.commit()

    return jsonify({'message': 'Ticket updated successfully', 'ticket': ticket.to_dict(include_replies=True)}), 200

@ticket_bp.route('/tickets/<int:ticket_id>/reply', methods=['POST'])
@jwt_required()
def add_reply(ticket_id):
    current_user = get_current_user_obj()
    ticket = Ticket.query.get(ticket_id)

    if not ticket:
        return jsonify({'error': 'Ticket not found'}), 404

    if current_user.role == 'customer' and ticket.customer_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403

    data = request.get_json() or {}
    message = data.get('message', '').strip()
    is_internal = data.get('is_internal', False)

    if not message:
        return jsonify({'error': 'Reply message cannot be empty'}), 400

    # Only agents/admins can post internal notes
    if is_internal and current_user.role not in ['agent', 'admin']:
        is_internal = False

    reply = TicketReply(
        ticket_id=ticket.id,
        user_id=current_user.id,
        message=message,
        is_internal=is_internal
    )

    # Auto update ticket status
    if current_user.role in ['agent', 'admin']:
        if not is_internal:
            ticket.status = 'pending_customer'
            if not ticket.agent_id:
                ticket.agent_id = current_user.id
    elif current_user.role == 'customer':
        if ticket.status in ['resolved', 'pending_customer']:
            ticket.status = 'open'

    ticket.updated_at = datetime.utcnow()
    db.session.add(reply)
    db.session.commit()

    return jsonify({
        'message': 'Reply added successfully',
        'reply': reply.to_dict(),
        'ticket_status': ticket.status
    }), 201

@ticket_bp.route('/tickets/<int:ticket_id>/attachment', methods=['POST'])
@jwt_required()
def upload_attachment(ticket_id):
    current_user = get_current_user_obj()
    ticket = Ticket.query.get(ticket_id)

    if not ticket:
        return jsonify({'error': 'Ticket not found'}), 404

    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    upload_folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(upload_folder, exist_ok=True)

    filename = werkzeug.utils.secure_filename(file.filename)
    unique_filename = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{filename}"
    file_path = os.path.join(upload_folder, unique_filename)
    file.save(file_path)

    attachment = Attachment(
        ticket_id=ticket.id,
        uploaded_by_id=current_user.id,
        filename=unique_filename,
        original_name=filename,
        file_path=file_path,
        file_size=os.path.getsize(file_path),
        file_type=file.content_type or 'application/octet-stream'
    )

    db.session.add(attachment)
    db.session.commit()

    return jsonify({
        'message': 'File uploaded successfully',
        'attachment': attachment.to_dict()
    }), 201

@ticket_bp.route('/attachments/<int:attachment_id>/download', methods=['GET'])
def download_attachment(attachment_id):
    attachment = Attachment.query.get(attachment_id)
    if not attachment or not os.path.exists(attachment.file_path):
        return jsonify({'error': 'Attachment not found'}), 404

    upload_folder = current_app.config['UPLOAD_FOLDER']
    return send_from_directory(upload_folder, attachment.filename, download_name=attachment.original_name)
