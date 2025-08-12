from flask import Flask, render_template, redirect, url_for
from flask_login import LoginManager, login_required, current_user
from config import Config
from models.models import db, User, ParkingLot, ParkingSpot
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.user import user_bp

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Initialize extensions
    db.init_app(app)
    
    # Login Manager
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(user_bp, url_prefix='/user')
    
    # Home route
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            if current_user.is_admin():
                return redirect(url_for('admin.dashboard'))
            else:
                return redirect(url_for('user.dashboard'))
        return render_template('login.html')
    
    # Create database tables and admin user
    with app.app_context():
        db.create_all()
        
        # Create admin user if doesn't exist
        admin = User.query.filter_by(username=Config.ADMIN_USERNAME).first()
        if not admin:
            admin = User(
                username=Config.ADMIN_USERNAME,
                email='admin@parking.com',
                role='admin'
            )
            admin.set_password(Config.ADMIN_PASSWORD)
            db.session.add(admin)
            db.session.commit()
            print("Admin user created successfully!")
    
    return app

if __name__ == '__main__':
    import socket
    
    def find_free_port():
        """Find a free port to run the Flask app"""
        ports_to_try = [5000, 5001, 5002, 8000, 8080]
        
        for port in ports_to_try:
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.bind(('127.0.0.1', port))
                    return port
            except OSError:
                continue
        return None
    
    app = create_app()
    
    # Try to find an available port
    port = find_free_port()
    if port:
        print(f"🚗 Vehicle Parking App starting on http://127.0.0.1:{port}")
        print(f"📝 Admin Login - Username: admin, Password: admin123")
        app.run(host='127.0.0.1', port=port, debug=True)
    else:
        print("❌ No available ports found. Please use 'python run.py' instead.")
        print("💡 Port 5000 might be used by Windows AirPlay Receiver.")
        print("   You can disable it in Settings > Privacy & Security > AirPlay Receiver")
