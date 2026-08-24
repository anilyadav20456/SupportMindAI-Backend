from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, jwt_required
from models import db, User, KnowledgeArticle, Category

kb_bp = Blueprint('kb', __name__, url_prefix='/api/kb')

def get_current_user_obj():
    try:
        user_id = get_jwt_identity()
        return User.query.get(int(user_id)) if user_id else None
    except Exception:
        return None

@kb_bp.route('/articles', methods=['GET'])
def get_articles():
    category_id = request.args.get('category_id')
    search = request.args.get('search')
    status = request.args.get('status', 'published')

    query = KnowledgeArticle.query

    if status != 'all':
        query = query.filter_by(status=status)

    if category_id and category_id != 'all':
        try:
            query = query.filter_by(category_id=int(category_id))
        except ValueError:
            pass

    if search:
        term = f"%{search}%"
        query = query.filter(
            (KnowledgeArticle.title.ilike(term)) |
            (KnowledgeArticle.content.ilike(term))
        )

    articles = query.order_by(KnowledgeArticle.created_at.desc()).all()
    return jsonify({'articles': [a.to_dict() for a in articles]}), 200

@kb_bp.route('/articles/<int:article_id>', methods=['GET'])
def get_article(article_id):
    article = KnowledgeArticle.query.get(article_id)
    if not article:
        return jsonify({'error': 'Article not found'}), 404

    # Increment view count
    article.views = (article.views or 0) + 1
    db.session.commit()

    return jsonify({'article': article.to_dict()}), 200

@kb_bp.route('/articles', methods=['POST'])
@jwt_required()
def create_article():
    current_user = get_current_user_obj()
    if not current_user or current_user.role not in ['admin', 'agent']:
        return jsonify({'error': 'Unauthorized'}), 403

    data = request.get_json() or {}
    title = data.get('title', '').strip()
    content = data.get('content', '').strip()
    category_id = data.get('category_id')
    status = data.get('status', 'published')

    if not title or not content:
        return jsonify({'error': 'Title and content are required'}), 400

    article = KnowledgeArticle(
        title=title,
        content=content,
        excerpt=data.get('excerpt'),
        category_id=category_id,
        status=status,
        author_id=current_user.id
    )

    db.session.add(article)
    db.session.commit()

    return jsonify({'message': 'Article created successfully', 'article': article.to_dict()}), 201

@kb_bp.route('/articles/<int:article_id>', methods=['PUT'])
@jwt_required()
def update_article(article_id):
    current_user = get_current_user_obj()
    if not current_user or current_user.role not in ['admin', 'agent']:
        return jsonify({'error': 'Unauthorized'}), 403

    article = KnowledgeArticle.query.get(article_id)
    if not article:
        return jsonify({'error': 'Article not found'}), 404

    data = request.get_json() or {}
    if 'title' in data:
        article.title = data['title'].strip()
    if 'content' in data:
        article.content = data['content'].strip()
    if 'category_id' in data:
        article.category_id = data['category_id']
    if 'status' in data:
        article.status = data['status']
    if 'excerpt' in data:
        article.excerpt = data['excerpt']

    db.session.commit()
    return jsonify({'message': 'Article updated successfully', 'article': article.to_dict()}), 200

@kb_bp.route('/articles/<int:article_id>/feedback', methods=['POST'])
def article_feedback(article_id):
    article = KnowledgeArticle.query.get(article_id)
    if not article:
        return jsonify({'error': 'Article not found'}), 404

    data = request.get_json() or {}
    helpful = data.get('helpful', True)

    if helpful:
        article.helpful_count = (article.helpful_count or 0) + 1
    else:
        article.unhelpful_count = (article.unhelpful_count or 0) + 1

    db.session.commit()
    return jsonify({'message': 'Feedback recorded', 'article': article.to_dict()}), 200

@kb_bp.route('/articles/<int:article_id>', methods=['DELETE'])
@jwt_required()
def delete_article(article_id):
    current_user = get_current_user_obj()
    if not current_user or current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    article = KnowledgeArticle.query.get(article_id)
    if not article:
        return jsonify({'error': 'Article not found'}), 404

    db.session.delete(article)
    db.session.commit()
    return jsonify({'message': 'Article deleted successfully'}), 200
