from flask import Blueprint, request, jsonify, session
from db_models import User
from extensions import db

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.json

    exist = User.query.filter_by(username=data['username']).first()

    if exist:
        return jsonify({'success': False, 'msg': '用户已存在'})

    user = User(
        username=data['username'],
        email=data.get('email'),
        password=data['password'],
        role='user'
    )

    db.session.add(user)
    db.session.commit()

    return jsonify({
        'success': True,
        'role': user.role
    })


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.json

    user = User.query.filter_by(username=data['username']).first()

    if not user:
        return jsonify({'success': False, 'msg': '用户不存在'})

    if user.password != data['password']:
        return jsonify({'success': False, 'msg': '密码错误'})

    session['logged_in'] = True
    session['username'] = user.username
    session['role'] = user.role

    return jsonify({
        'success': True,
        'role': user.role
    })

@auth_bp.route('/logout')
def logout():
    session.clear()
    return jsonify({'success': True})

