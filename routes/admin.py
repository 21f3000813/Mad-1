from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models.models import db, User, ParkingLot, ParkingSpot, Booking
from datetime import datetime
from functools import wraps

admin_bp = Blueprint('admin', __name__)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('Access denied. Admin privileges required.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    total_lots = ParkingLot.query.count()
    total_spots = ParkingSpot.query.count()
    occupied_spots = ParkingSpot.query.filter_by(status='O').count()
    available_spots = ParkingSpot.query.filter_by(status='A').count()
    total_users = User.query.filter_by(role='user').count()
    active_bookings = Booking.query.filter_by(leaving_timestamp=None).count()
    
    recent_bookings = Booking.query.order_by(Booking.parking_timestamp.desc()).limit(5).all()
    
    return render_template('admin/admin_dashboard.html',
                         total_lots=total_lots,
                         total_spots=total_spots,
                         occupied_spots=occupied_spots,
                         available_spots=available_spots,
                         total_users=total_users,
                         active_bookings=active_bookings,
                         recent_bookings=recent_bookings)

@admin_bp.route('/lots')
@login_required
@admin_required
def manage_lots():
    lots = ParkingLot.query.all()
    return render_template('admin/manage_lots.html', lots=lots)

@admin_bp.route('/lots/create', methods=['POST'])
@login_required
@admin_required
def create_lot():
    name = request.form['name']
    address = request.form['address']
    pin_code = request.form['pin_code']
    price = float(request.form['price'])
    max_spots = int(request.form['max_spots'])
    
    # Create parking lot
    lot = ParkingLot(
        prime_location_name=name,
        address=address,
        pin_code=pin_code,
        price=price,
        maximum_number_of_spots=max_spots
    )
    db.session.add(lot)
    db.session.flush()  # Get the lot ID
    
    # Create parking spots
    for i in range(1, max_spots + 1):
        spot = ParkingSpot(
            lot_id=lot.id,
            spot_number=f"S{i:03d}",
            status='A'
        )
        db.session.add(spot)
    
    db.session.commit()
    flash(f'Parking lot "{name}" created successfully with {max_spots} spots!', 'success')
    return redirect(url_for('admin.manage_lots'))

@admin_bp.route('/lots/<int:lot_id>/edit', methods=['POST'])
@login_required
@admin_required
def edit_lot(lot_id):
    lot = ParkingLot.query.get_or_404(lot_id)
    
    lot.prime_location_name = request.form['name']
    lot.address = request.form['address']
    lot.pin_code = request.form['pin_code']
    lot.price = float(request.form['price'])
    
    new_max_spots = int(request.form['max_spots'])
    current_spots = len(lot.spots)
    
    if new_max_spots > current_spots:
        # Add more spots
        for i in range(current_spots + 1, new_max_spots + 1):
            spot = ParkingSpot(
                lot_id=lot.id,
                spot_number=f"S{i:03d}",
                status='A'
            )
            db.session.add(spot)
    elif new_max_spots < current_spots:
        # Remove spots (only if they are available)
        spots_to_remove = ParkingSpot.query.filter_by(lot_id=lot.id, status='A').order_by(ParkingSpot.id.desc()).limit(current_spots - new_max_spots).all()
        for spot in spots_to_remove:
            db.session.delete(spot)
    
    lot.maximum_number_of_spots = new_max_spots
    db.session.commit()
    
    flash(f'Parking lot "{lot.prime_location_name}" updated successfully!', 'success')
    return redirect(url_for('admin.manage_lots'))

@admin_bp.route('/lots/<int:lot_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_lot(lot_id):
    lot = ParkingLot.query.get_or_404(lot_id)
    
    # Check if all spots are available (no active bookings)
    occupied_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status='O').count()
    if occupied_spots > 0:
        flash('Cannot delete parking lot. Some spots are currently occupied.', 'error')
        return redirect(url_for('admin.manage_lots'))
    
    # Check if there are any historical bookings for spots in this lot
    spots_in_lot = ParkingSpot.query.filter_by(lot_id=lot.id).all()
    spot_ids = [spot.id for spot in spots_in_lot]
    
    if spot_ids:
        existing_bookings = Booking.query.filter(Booking.spot_id.in_(spot_ids)).count()
        if existing_bookings > 0:
            flash('Cannot delete parking lot. There are historical bookings for this lot. Contact system administrator.', 'error')
            return redirect(url_for('admin.manage_lots'))
    
    db.session.delete(lot)
    db.session.commit()
    flash(f'Parking lot "{lot.prime_location_name}" deleted successfully!', 'success')
    return redirect(url_for('admin.manage_lots'))

@admin_bp.route('/spots')
@login_required
@admin_required
def view_spots():
    lot_id = request.args.get('lot_id')
    if lot_id:
        spots = ParkingSpot.query.filter_by(lot_id=lot_id).all()
        lot = ParkingLot.query.get(lot_id)
    else:
        spots = ParkingSpot.query.all()
        lot = None
    
    lots = ParkingLot.query.all()
    return render_template('admin/view_spots.html', spots=spots, lots=lots, selected_lot=lot)

@admin_bp.route('/api/dashboard-data')
@login_required
@admin_required
def dashboard_data():
    lots = ParkingLot.query.all()
    lot_data = []
    
    for lot in lots:
        available = lot.get_available_spots_count()
        occupied = lot.get_occupied_spots_count()
        lot_data.append({
            'name': lot.prime_location_name,
            'available': available,
            'occupied': occupied,
            'total': lot.maximum_number_of_spots
        })
    
    return jsonify({
        'lots': lot_data,
        'summary': {
            'total_lots': len(lots),
            'total_spots': sum([lot['total'] for lot in lot_data]),
            'occupied_spots': sum([lot['occupied'] for lot in lot_data]),
            'available_spots': sum([lot['available'] for lot in lot_data])
        }
    })
