from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models.models import db, ParkingLot, ParkingSpot, Booking
from datetime import datetime

user_bp = Blueprint('user', __name__)

@user_bp.route('/dashboard')
@login_required
def dashboard():
    # Get user's active bookings
    active_bookings = Booking.query.filter_by(user_id=current_user.id, leaving_timestamp=None).all()
    
    # Get user's booking history
    booking_history = Booking.query.filter_by(user_id=current_user.id).filter(Booking.leaving_timestamp != None).order_by(Booking.leaving_timestamp.desc()).limit(5).all()
    
    # Get available lots
    available_lots = []
    lots = ParkingLot.query.all()
    for lot in lots:
        available_spots = lot.get_available_spots_count()
        if available_spots > 0:
            available_lots.append({
                'lot': lot,
                'available_spots': available_spots
            })
    
    return render_template('user/user_dashboard.html',
                         active_bookings=active_bookings,
                         booking_history=booking_history,
                         available_lots=available_lots)

@user_bp.route('/book')
@login_required
def book_parking():
    lots = ParkingLot.query.all()
    available_lots = []
    
    for lot in lots:
        available_spots = lot.get_available_spots_count()
        if available_spots > 0:
            available_lots.append({
                'lot': lot,
                'available_spots': available_spots
            })
    
    return render_template('user/book_parking.html', lots=available_lots)

@user_bp.route('/book/<int:lot_id>', methods=['POST'])
@login_required
def book_spot(lot_id):
    lot = ParkingLot.query.get_or_404(lot_id)
    vehicle_number = request.form['vehicle_number']
    
    # Check if user already has an active booking
    existing_booking = Booking.query.filter_by(user_id=current_user.id, leaving_timestamp=None).first()
    if existing_booking:
        flash('You already have an active booking. Please release it first.', 'error')
        return redirect(url_for('user.book_parking'))
    
    # Find first available spot
    available_spot = ParkingSpot.query.filter_by(lot_id=lot_id, status='A').first()
    
    if not available_spot:
        flash('No available spots in this parking lot.', 'error')
        return redirect(url_for('user.book_parking'))
    
    # Create booking
    booking = Booking(
        spot_id=available_spot.id,
        user_id=current_user.id,
        vehicle_number=vehicle_number,
        parking_timestamp=datetime.utcnow()
    )
    
    # Update spot status
    available_spot.status = 'O'
    
    db.session.add(booking)
    db.session.commit()
    
    flash(f'Parking spot {available_spot.spot_number} booked successfully at {lot.prime_location_name}!', 'success')
    return redirect(url_for('user.dashboard'))

@user_bp.route('/bookings')
@login_required
def my_bookings():
    active_bookings = Booking.query.filter_by(user_id=current_user.id, leaving_timestamp=None).all()
    completed_bookings = Booking.query.filter_by(user_id=current_user.id).filter(Booking.leaving_timestamp != None).order_by(Booking.leaving_timestamp.desc()).all()
    
    return render_template('user/my_bookings.html',
                         active_bookings=active_bookings,
                         completed_bookings=completed_bookings)

@user_bp.route('/release/<int:booking_id>', methods=['POST'])
@login_required
def release_spot(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    
    # Check if booking belongs to current user
    if booking.user_id != current_user.id:
        flash('Unauthorized access.', 'error')
        return redirect(url_for('user.my_bookings'))
    
    # Check if booking is active
    if booking.leaving_timestamp:
        flash('This booking has already been completed.', 'error')
        return redirect(url_for('user.my_bookings'))
    
    # Update booking
    booking.leaving_timestamp = datetime.utcnow()
    booking.parking_cost = booking.calculate_cost()
    
    # Update spot status
    booking.spot.status = 'A'
    
    db.session.commit()
    
    flash(f'Parking spot {booking.spot.spot_number} released successfully. Total cost: ₹{booking.parking_cost}', 'success')
    return redirect(url_for('user.my_bookings'))

@user_bp.route('/api/user-stats')
@login_required
def user_stats():
    total_bookings = Booking.query.filter_by(user_id=current_user.id).count()
    active_bookings = Booking.query.filter_by(user_id=current_user.id, leaving_timestamp=None).count()
    completed_bookings = Booking.query.filter_by(user_id=current_user.id).filter(Booking.leaving_timestamp != None).count()
    
    total_spent = db.session.query(db.func.sum(Booking.parking_cost)).filter_by(user_id=current_user.id).scalar() or 0
    
    return jsonify({
        'total_bookings': total_bookings,
        'active_bookings': active_bookings,
        'completed_bookings': completed_bookings,
        'total_spent': float(total_spent)
    })
