import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from config import Config
from models import db

def create_app():
    app = Flask(__name__, static_folder='../frontend/dist', static_url_path='')
    app.config.from_object(Config)

    # Ensure uploads directory exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    JWTManager(app)

    with app.app_context():
        db.create_all()

    # Register Blueprints
    from routes.auth_routes import auth_bp
    from routes.ticket_routes import ticket_bp
    from routes.ai_routes import ai_bp
    from routes.kb_routes import kb_bp
    from routes.admin_routes import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(ticket_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(kb_bp)
    app.register_blueprint(admin_bp)

    @app.route('/api/health')
    def health_check():
        return jsonify({
            'status': 'online',
            'platform': 'AI-Powered Customer Support & Helpdesk Platform',
            'version': '1.0.0'
        }), 200

    # Catch-all route to serve React frontend SPA or fallback API status
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_frontend(path):
        if path.startswith('api/'):
            return jsonify({'error': 'API endpoint not found'}), 404
            
        dist_folder = app.static_folder
        if dist_folder and os.path.exists(dist_folder):
            target_file = os.path.join(dist_folder, path)
            if path and os.path.exists(target_file) and os.path.isfile(target_file):
                return send_from_directory(dist_folder, path)
            
            index_file = os.path.join(dist_folder, 'index.html')
            if os.path.exists(index_file):
                return send_from_directory(dist_folder, 'index.html')
        
        return jsonify({
            'message': 'AI-Powered Customer Support Backend API is running successfully!',
            'docs': 'Access frontend at http://localhost:5173 or run production build.'
        }), 200

    return app

if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        db.create_all()
    print("Starting Flask Backend Server on http://127.0.0.1:5000...")
    app.run(host='0.0.0.0', port=5000, debug=True)
