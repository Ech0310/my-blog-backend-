from flask import Blueprint, request, jsonify, session
from db_models import User, Profile
from extensions import db

profile_bp = Blueprint('profile', __name__)


def get_or_create_profile(user_id):
    """获取用户资料，不存在则创建默认记录"""
    p = Profile.query.filter_by(user_id=user_id).first()
    if not p:
        p = Profile(user_id=user_id)
        db.session.add(p)
        db.session.commit()
    return p


# ════════════════════════════════════════════
#  获取当前用户资料
# ════════════════════════════════════════════

@profile_bp.route('/profile')
def get_profile():
    if not session.get('logged_in'):
        return jsonify({'msg': '未登录'}), 403

    username = session.get('username')
    user = User.query.filter_by(username=username).first()
    if not user:
        return jsonify({'msg': '用户不存在'}), 404

    p = get_or_create_profile(user.id)

    return jsonify({
        'username': user.username,
        'email':    user.email or '',
        'age':      p.age,
        'gender':   p.gender,
        'tags':     p.tags
    })


# ════════════════════════════════════════════
#  更新当前用户资料
# ════════════════════════════════════════════

@profile_bp.route('/profile', methods=['PUT'])
def update_profile():
    if not session.get('logged_in'):
        return jsonify({'msg': '未登录'}), 403

    username = session.get('username')
    user = User.query.filter_by(username=username).first()
    if not user:
        return jsonify({'msg': '用户不存在'}), 404

    data = request.json or {}
    new_username = (data.get('username') or '').strip()

    # 检查用户名是否变更且唯一
    if new_username and new_username != user.username:
        exist = User.query.filter_by(username=new_username).first()
        if exist:
            return jsonify({'success': False, 'msg': '用户名已存在'})

        user.username = new_username
        session['username'] = new_username

    # 更新 Profile 字段
    p = get_or_create_profile(user.id)

    if 'age' in data:
        try:
            p.age = int(data['age']) if data['age'] not in (None, '', 'null') else None
        except (ValueError, TypeError):
            p.age = None

    if 'gender' in data:
        gender = data['gender']
        if gender in ('男', '女', '保密'):
            p.gender = gender

    if 'tags' in data:
        p.tags = (data['tags'] or '').strip()

    db.session.commit()

    return jsonify({
        'success':  True,
        'username': user.username
    })


# ════════════════════════════════════════════
#  检查用户名是否可用
# ════════════════════════════════════════════

@profile_bp.route('/check-username')
def check_username():
    q = request.args.get('username', '').strip()
    if not q:
        return jsonify({'available': False})

    # 编辑时排除当前用户名
    exclude = request.args.get('exclude', '').strip()

    user = User.query.filter_by(username=q).first()

    if not user:
        return jsonify({'available': True})

    if exclude and user.username == exclude:
        return jsonify({'available': True})

    return jsonify({'available': False})
