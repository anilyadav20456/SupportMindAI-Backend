from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from models import Ticket, Category, KnowledgeArticle
from services.ai_service import AIService

ai_bp = Blueprint('ai', __name__, url_prefix='/api/ai')

@ai_bp.route('/categorize', methods=['POST'])
def categorize():
    data = request.get_json() or {}
    subject = data.get('subject', '')
    description = data.get('description', '')

    if not subject and not description:
        return jsonify({'error': 'Subject or description is required'}), 400

    categories = [c.to_dict() for c in Category.query.all()]
    result = AIService.categorize_and_prioritize(subject, description, categories)

    return jsonify(result), 200

@ai_bp.route('/suggest-reply', methods=['POST'])
@jwt_required()
def suggest_reply():
    data = request.get_json() or {}
    ticket_id = data.get('ticket_id')

    if not ticket_id:
        return jsonify({'error': 'ticket_id is required'}), 400

    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return jsonify({'error': 'Ticket not found'}), 404

    kb_articles = [a.to_dict() for a in KnowledgeArticle.query.filter_by(status='published').all()]
    customer_name = ticket.customer.name if ticket.customer else "Customer"

    result = AIService.generate_suggested_reply(
        ticket.subject,
        ticket.description,
        kb_articles=kb_articles,
        customer_name=customer_name
    )

    return jsonify(result), 200

@ai_bp.route('/faq-chat', methods=['POST'])
def faq_chat():
    data = request.get_json() or {}
    query = data.get('query', '').strip()

    if not query:
        return jsonify({'error': 'Query string is required'}), 400

    kb_articles = [a.to_dict() for a in KnowledgeArticle.query.filter_by(status='published').all()]
    result = AIService.faq_assistant_chat(query, kb_articles)

    return jsonify(result), 200
