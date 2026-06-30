from flask import Blueprint, request, jsonify, session
from db_models import Drafts, Articles, User, beijing_now
from extensions import db
from datetime import datetime

draft_bp = Blueprint('draft', __name__)


def get_current_user():
    """获取当前登录的 User 对象"""
    username = session.get('username')
    if not username:
        return None
    return User.query.filter_by(username=username).first()


# ════════════════════════════════════════════
#  草稿列表
# ════════════════════════════════════════════

@draft_bp.route('/drafts')
def list_drafts():
    if not session.get('logged_in'):
        return jsonify({'msg': '未登录'}), 403

    user = get_current_user()

    if session.get('role') == 'root':
        drafts = Drafts.query.order_by(Drafts.updated_at.desc()).all()
    else:
        drafts = Drafts.query \
            .filter_by(author_id=user.id) \
            .order_by(Drafts.updated_at.desc()).all()

    return jsonify([{
        'id':         d.id,
        'title':      d.title,
        'content':    d.content,
        'author':     d.author.username if d.author else '',
        'created_at': d.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        'updated_at': d.updated_at.strftime('%Y-%m-%d %H:%M:%S')
    } for d in drafts])


# ════════════════════════════════════════════
#  查看单个草稿
# ════════════════════════════════════════════

@draft_bp.route('/draft/<int:id>')
def get_draft(id):
    if not session.get('logged_in'):
        return jsonify({'msg': '未登录'}), 403

    user = get_current_user()
    draft = Drafts.query.get(id)
    if not draft:
        return jsonify({'msg': '草稿不存在'}), 404

    if session.get('role') != 'root' and draft.author_id != user.id:
        return jsonify({'msg': '只能查看自己的草稿'}), 403

    return jsonify({
        'id':         draft.id,
        'title':      draft.title,
        'content':    draft.content,
        'author':     draft.author.username if draft.author else '',
        'created_at': draft.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        'updated_at': draft.updated_at.strftime('%Y-%m-%d %H:%M:%S')
    })


# ════════════════════════════════════════════
#  新建草稿
# ════════════════════════════════════════════

@draft_bp.route('/draft', methods=['POST'])
def save_draft():
    if not session.get('logged_in'):
        return jsonify({'msg': '未登录'}), 403

    user = get_current_user()
    data = request.json or {}
    draft = Drafts(
        title   = data.get('title', ''),
        content = data.get('content', ''),
        author_id = user.id
    )
    db.session.add(draft)
    db.session.commit()

    return jsonify({
        'success': True,
        'id':      draft.id
    })


# ════════════════════════════════════════════
#  更新草稿
# ════════════════════════════════════════════

@draft_bp.route('/draft/<int:id>', methods=['PUT'])
def update_draft(id):
    if not session.get('logged_in'):
        return jsonify({'msg': '未登录'}), 403

    user = get_current_user()
    draft = Drafts.query.get(id)
    if not draft:
        return jsonify({'msg': '草稿不存在'}), 404

    if session.get('role') != 'root' and draft.author_id != user.id:
        return jsonify({'msg': '只能编辑自己的草稿'}), 403

    data = request.json or {}
    draft.title      = data.get('title', draft.title)
    draft.content    = data.get('content', draft.content)
    draft.updated_at = beijing_now()
    db.session.commit()

    return jsonify({'success': True})


# ════════════════════════════════════════════
#  删除草稿
# ════════════════════════════════════════════

@draft_bp.route('/draft/<int:id>', methods=['DELETE'])
def delete_draft(id):
    if not session.get('logged_in'):
        return jsonify({'msg': '未登录'}), 403

    user = get_current_user()
    draft = Drafts.query.get(id)
    if not draft:
        return jsonify({'msg': '草稿不存在'}), 404

    if session.get('role') != 'root' and draft.author_id != user.id:
        return jsonify({'msg': '只能删除自己的草稿'}), 403

    db.session.delete(draft)
    db.session.commit()
    return jsonify({'success': True})


# ════════════════════════════════════════════
#  发布草稿（创建文章 + 删除草稿）
# ════════════════════════════════════════════

@draft_bp.route('/draft/<int:id>/publish', methods=['POST'])
def publish_draft(id):
    if not session.get('logged_in'):
        return jsonify({'msg': '未登录'}), 403

    user = get_current_user()
    draft = Drafts.query.get(id)
    if not draft:
        return jsonify({'msg': '草稿不存在'}), 404

    if session.get('role') != 'root' and draft.author_id != user.id:
        return jsonify({'msg': '只能发布自己的草稿'}), 403

    # 创建正式文章（复用草稿的 author_id）
    article = Articles(
        title   = draft.title or '未命名文章',
        content = draft.content,
        author_id = draft.author_id
    )
    db.session.add(article)
    db.session.delete(draft)
    db.session.commit()

    return jsonify({
        'success':    True,
        'article_id': article.id
    })
