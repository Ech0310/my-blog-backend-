from extensions import db
from datetime import datetime, timedelta


def beijing_now():
    """返回北京时间 (UTC+8)"""
    return datetime.utcnow() + timedelta(hours=8)


class User(db.Model):
    __tablename__ = 'user'

    id        = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username  = db.Column(db.String(50),  unique=True, nullable=False)
    email     = db.Column(db.String(100), unique=True, nullable=True)
    password  = db.Column(db.String(255), nullable=False)
    role      = db.Column(db.String(20),  nullable=False, default='user')
    created_at = db.Column(db.DateTime,   nullable=False, default=beijing_now)


class Articles(db.Model):
    __tablename__ = 'articles'

    id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title      = db.Column(db.String(200), nullable=False)
    content    = db.Column(db.Text,        nullable=False)
    author_id  = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime,    nullable=False, default=beijing_now)
    updated_at = db.Column(db.DateTime,    nullable=False, default=beijing_now,
                           onupdate=beijing_now)

    author = db.relationship('User', backref='articles')


class Drafts(db.Model):
    __tablename__ = 'drafts'

    id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title      = db.Column(db.String(200), nullable=False, default='')
    content    = db.Column(db.Text,        nullable=False, default='')
    author_id  = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime,    nullable=False, default=beijing_now)
    updated_at = db.Column(db.DateTime,    nullable=False, default=beijing_now,
                           onupdate=beijing_now)

    author = db.relationship('User', backref='drafts')


class Profile(db.Model):
    __tablename__ = 'profile'

    id      = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
    age     = db.Column(db.Integer, nullable=True)
    gender  = db.Column(db.String(10), nullable=False, default='保密')
    tags    = db.Column(db.String(200), nullable=False, default='')
