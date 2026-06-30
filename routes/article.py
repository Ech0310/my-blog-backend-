from flask import Blueprint, request, jsonify, session
from db_models import Articles, User, beijing_now
from extensions import db
from datetime import datetime

article_bp = Blueprint('article', __name__)


def get_current_user():
    """获取当前登录的 User 对象"""
    username = session.get('username')
    if not username:
        return None
    return User.query.filter_by(username=username).first()


def format_article(a):
    return {
        'id':      a.id,
        'title':   a.title,
        'content': a.content,
        'author':  a.author.username if a.author else '',
        'date':    a.created_at.strftime('%Y-%m-%d %H:%M:%S') if a.created_at else ''
    }


def is_admin_or_root():
    """admin 或 root 均可"""
    role = session.get('role', '')
    return role in ('admin', 'root')


# ════════════════════════════════════════════
#  公开读取
# ════════════════════════════════════════════

@article_bp.route('/articles')
def article_list():
    q = Articles.query.order_by(Articles.created_at.desc())

    # 支持按作者筛选
    author_name = request.args.get('author', '').strip()
    if author_name:
        user = User.query.filter_by(username=author_name).first()
        if user:
            q = q.filter_by(author_id=user.id)
        else:
            return jsonify([])

    articles = q.all()
    return jsonify([format_article(a) for a in articles])


# ════════════════════════════════════════════
#  个人文章管理（登录用户管理自己的文章）
# ════════════════════════════════════════════

@article_bp.route('/my/articles')
def my_articles():
    """当前登录用户自己的文章列表"""
    if not session.get('logged_in'):
        return jsonify({'msg': '未登录'}), 403

    user = get_current_user()

    # root 可以看所有人的
    if session.get('role') == 'root':
        articles = Articles.query.order_by(Articles.created_at.desc()).all()
    else:
        articles = Articles.query \
            .filter_by(author_id=user.id) \
            .order_by(Articles.created_at.desc()).all()

    return jsonify([format_article(a) for a in articles])


@article_bp.route('/my/article/<int:id>', methods=['DELETE'])
def my_delete(id):
    """删除自己的文章，root 可以删任何人的"""
    if not session.get('logged_in'):
        return jsonify({'msg': '未登录'}), 403

    user = get_current_user()
    article = Articles.query.get(id)
    if not article:
        return jsonify({'msg': 'not found'}), 404

    # 非 root 只能删自己的
    if session.get('role') != 'root' and article.author_id != user.id:
        return jsonify({'msg': '只能删除自己的文章'}), 403

    db.session.delete(article)
    db.session.commit()
    return jsonify({'success': True})


@article_bp.route('/my/article/<int:id>', methods=['PUT'])
def my_update(id):
    """编辑自己的文章，root 可以编辑任何人的"""
    if not session.get('logged_in'):
        return jsonify({'msg': '未登录'}), 403

    user = get_current_user()
    article = Articles.query.get(id)
    if not article:
        return jsonify({'msg': 'not found'}), 404

    if session.get('role') != 'root' and article.author_id != user.id:
        return jsonify({'msg': '只能编辑自己的文章'}), 403

    data = request.json
    article.title   = data.get('title', article.title)
    article.content = data.get('content', article.content)
    article.updated_at = beijing_now()

    db.session.commit()
    return jsonify({'success': True})


# ════════════════════════════════════════════
#  文章 CRUD（通用）
# ════════════════════════════════════════════

@article_bp.route('/article', methods=['POST'])
def create_article():
    if not session.get('logged_in'):
        return jsonify({'msg': '未登录'}), 403

    user = get_current_user()
    data = request.json
    article = Articles(
        title   = data['title'],
        content = data['content'],
        author_id = user.id
    )
    db.session.add(article)
    db.session.commit()
    return jsonify({'success': True})


@article_bp.route('/article/detail/<int:id>')
def detail(id):
    article = Articles.query.get(id)
    if not article:
        return jsonify({'msg': 'not found'}), 404

    return jsonify({
        'id':      article.id,
        'title':   article.title,
        'content': article.content,
        'author':  article.author.username if article.author else '',
        'date':    article.created_at.strftime('%Y-%m-%d %H:%M:%S')
    })


@article_bp.route('/article/<int:id>')
def get_article(id):
    article = Articles.query.get(id)
    if not article:
        return jsonify({'msg': 'not found'}), 404

    return jsonify({
        'id':      article.id,
        'title':   article.title,
        'content': article.content,
        'author':  article.author.username if article.author else '',
        'date':    article.created_at.strftime('%Y-%m-%d %H:%M:%S')
    })


@article_bp.route('/article/<int:id>', methods=['PUT'])
def update_article(id):
    if not session.get('logged_in'):
        return jsonify({'msg': '未登录'}), 403

    article = Articles.query.get(id)
    if not article:
        return jsonify({'msg': 'not found'}), 404

    data = request.json
    article.title   = data.get('title', article.title)
    article.content = data.get('content', article.content)
    article.updated_at = beijing_now()
    db.session.commit()
    return jsonify({'success': True})


@article_bp.route('/article/<int:id>', methods=['DELETE'])
def delete(id):
    if not is_admin_or_root():
        return jsonify({'msg': '无权限'}), 403

    article = Articles.query.get(id)
    if not article:
        return jsonify({'msg': 'not found'}), 404

    db.session.delete(article)
    db.session.commit()
    return jsonify({'success': True})


# ════════════════════════════════════════════
#  搜索（文章 + 用户）
# ════════════════════════════════════════════

@article_bp.route('/search')
def search():
    """按关键字搜索文章标题/作者 以及 用户名"""
    q = request.args.get('q', '').strip()

    if not q:
        return jsonify({'articles': [], 'users': []})

    like_pattern = f'%{q}%'

    # 搜匹配的用户 ID（用于按作者名搜索文章）
    matched_users = User.query \
        .filter(User.username.like(like_pattern)) \
        .all()
    matched_user_ids = [u.id for u in matched_users]

    # 搜索文章：匹配标题 或 作者ID在匹配列表中
    article_filters = [Articles.title.like(like_pattern)]
    if matched_user_ids:
        article_filters.append(Articles.author_id.in_(matched_user_ids))

    articles = Articles.query \
        .filter(db.or_(*article_filters)) \
        .order_by(Articles.created_at.desc()) \
        .limit(10) \
        .all()

    # 搜索用户
    users = User.query \
        .filter(User.username.like(like_pattern)) \
        .limit(5) \
        .all()

    return jsonify({
        'articles': [
            {
                'id':     a.id,
                'title':  a.title,
                'author': a.author.username if a.author else ''
            }
            for a in articles
        ],
        'users': [
            {'username': u.username}
            for u in users
        ]
    })


# ════════════════════════════════════════════
#  后台管理（admin / root）
# ════════════════════════════════════════════

@article_bp.route('/admin/articles')
def admin_articles():
    if not is_admin_or_root():
        return jsonify({'msg': '无权限'}), 403

    articles = Articles.query.order_by(Articles.created_at.desc()).all()

    return jsonify([
        {
            'id':     a.id,
            'title':  a.title,
            'author': a.author.username if a.author else '',
            'date':   a.created_at.strftime('%Y-%m-%d %H:%M:%S') if a.created_at else ''
        }
        for a in articles
    ])


@article_bp.route('/admin/users')
def admin_users():
    """root 专用：查看所有用户及其文章数"""
    if session.get('role') != 'root':
        return jsonify({'msg': '无权限，仅 root 可查看'}), 403

    users = User.query.all()

    result = []
    for u in users:
        count = Articles.query.filter_by(author_id=u.id).count()
        result.append({
            'id':       u.id,
            'username': u.username,
            'email':    u.email,
            'role':     u.role,
            'articles': count
        })

    return jsonify(result)
