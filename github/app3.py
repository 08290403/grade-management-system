# app.py
import os
import datetime
from flask import Flask, request, jsonify, g
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
from functools import wraps

# ---------------------- 初始化配置 ----------------------
app = Flask(__name__)

# 配置数据库（SQLite，可替换为MySQL等）
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///huili_talent.db'  # 数据库文件路径
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False  # 关闭修改跟踪，提升性能
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev_secret_key')  # 密钥（生产环境需替换）
app.config['JWT_EXPIRATION_DELTA'] = 7  # JWT令牌有效期（天）

# 初始化数据库
db = SQLAlchemy(app)
migrate = Migrate(app, db)  # 数据库迁移工具（方便表结构更新）


# ---------------------- 数据模型 ----------------------
class User(db.Model):
    """用户表（如人才、管理员）"""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)  # 用户名（唯一）
    password_hash = db.Column(db.String(128), nullable=False)  # 密码哈希
    role = db.Column(db.String(20), nullable=False)  # 角色：admin（管理员）/ talent（人才）
    create_time = db.Column(db.DateTime, default=datetime.datetime.now)  # 创建时间

    def set_password(self, password):
        """加密存储密码"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password_hash, password)


class Talent(db.Model):
    """人才信息表（“名会理”板块数据）"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)  # 姓名
    industry = db.Column(db.String(50))  # 所属行业
    title = db.Column(db.String(100))  # 职称/头衔
    intro = db.Column(db.Text)  # 简介
    avatar = db.Column(db.String(200))  # 头像URL
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # 关联用户表
    update_time = db.Column(db.DateTime, default=datetime.datetime.now, onupdate=datetime.datetime.now)  # 更新时间


class Policy(db.Model):
    """政策信息表（“家会理”板块数据）"""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)  # 政策标题
    category = db.Column(db.String(50))  # 分类（如创业扶持、住房保障）
    content = db.Column(db.Text)  # 政策内容
    publish_time = db.Column(db.DateTime, default=datetime.datetime.now)  # 发布时间
    is_active = db.Column(db.Boolean, default=True)  # 是否有效


class Activity(db.Model):
    """活动信息表（“乐会理”板块数据）"""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)  # 活动标题
    theme = db.Column(db.String(100))  # 主题
    time = db.Column(db.DateTime)  # 活动时间
    location = db.Column(db.String(200))  # 地点
    signup_deadline = db.Column(db.DateTime)  # 报名截止时间
    description = db.Column(db.Text)  # 活动描述


# ---------------------- 工具函数（认证相关） ----------------------
def generate_token(user_id):
    """生成JWT令牌"""
    expiration = datetime.datetime.utcnow() + datetime.timedelta(days=app.config['JWT_EXPIRATION_DELTA'])
    payload = {
        'exp': expiration,
        'iat': datetime.datetime.utcnow(),
        'sub': user_id
    }
    return jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')


def token_required(f):
    """装饰器：验证JWT令牌，保护需要登录的接口"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        # 从请求头获取令牌（格式：Authorization: Bearer <token>）
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
        
        if not token:
            return jsonify({'message': '令牌缺失！'}), 401
        
        try:
            # 解码令牌
            payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            current_user_id = payload['sub']
            current_user = User.query.filter_by(id=current_user_id).first()
            if not current_user:
                return jsonify({'message': '用户不存在！'}), 401
            # 将当前用户存入g对象（供视图函数使用）
            g.current_user = current_user
        except jwt.ExpiredSignatureError:
            return jsonify({'message': '令牌已过期！'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'message': '令牌无效！'}), 401
        
        return f(*args, **kwargs)
    return decorated


# ---------------------- API接口 ----------------------
@app.route('/api/auth/register', methods=['POST'])
def register():
    """用户注册（如人才账号注册）"""
    data = request.get_json()
    # 验证必填字段
    if not all(k in data for k in ['username', 'password', 'role']):
        return jsonify({'message': '缺少必要参数！'}), 400
    
    # 检查用户名是否已存在
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'message': '用户名已被注册！'}), 400
    
    # 创建新用户
    new_user = User(
        username=data['username'],
        role=data['role']  # 需前端指定角色（如'talent'）
    )
    new_user.set_password(data['password'])
    db.session.add(new_user)
    db.session.commit()
    
    return jsonify({'message': '注册成功！', 'user_id': new_user.id}), 201


@app.route('/api/auth/login', methods=['POST'])
def login():
    """用户登录（返回JWT令牌）"""
    data = request.get_json()
    if not all(k in data for k in ['username', 'password']):
        return jsonify({'message': '缺少用户名或密码！'}), 400
    
    user = User.query.filter_by(username=data['username']).first()
    if not user or not user.check_password(data['password']):
        return jsonify({'message': '用户名或密码错误！'}), 401
    
    # 生成令牌
    token = generate_token(user.id)
    return jsonify({
        'message': '登录成功！',
        'token': token,
        'user': {
            'id': user.id,
            'username': user.username,
            'role': user.role
        }
    }), 200


@app.route('/api/talents', methods=['GET'])
def get_talents():
    """获取人才列表（“名会理”板块）"""
    # 支持分页和筛选（如按行业筛选）
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    industry = request.args.get('industry')
    
    query = Talent.query
    if industry:
        query = query.filter_by(industry=industry)
    
    pagination = query.paginate(page=page, per_page=per_page)
    talents = pagination.items
    
    return jsonify({
        'talents': [
            {
                'id': t.id,
                'name': t.name,
                'industry': t.industry,
                'title': t.title,
                'intro': t.intro,
                'avatar': t.avatar
            } for t in talents
        ],
        'total': pagination.total,
        'page': page,
        'pages': pagination.pages
    }), 200


@app.route('/api/talents', methods=['POST'])
@token_required
def add_talent():
    """添加人才信息（需管理员权限）"""
    # 验证当前用户是否为管理员
    if g.current_user.role != 'admin':
        return jsonify({'message': '无权限操作！'}), 403
    
    data = request.get_json()
    if not all(k in data for k in ['name', 'industry']):
        return jsonify({'message': '缺少人才姓名或行业信息！'}), 400
    
    new_talent = Talent(
        name=data['name'],
        industry=data['industry'],
        title=data.get('title', ''),
        intro=data.get('intro', ''),
        avatar=data.get('avatar', ''),
        user_id=g.current_user.id  # 关联操作人
    )
    db.session.add(new_talent)
    db.session.commit()
    
    return jsonify({'message': '人才信息添加成功！', 'talent_id': new_talent.id}), 201


@app.route('/api/policies', methods=['GET'])
def get_policies():
    """获取政策列表（“家会理”板块）"""
    category = request.args.get('category')
    query = Policy.query.filter_by(is_active=True)
    if category:
        query = query.filter_by(category=category)
    
    policies = query.all()
    return jsonify({
        'policies': [
            {
                'id': p.id,
                'title': p.title,
                'category': p.category,
                'content': p.content,
                'publish_time': p.publish_time.strftime('%Y-%m-%d %H:%M')
            } for p in policies
        ]
    }), 200


@app.route('/api/activities', methods=['GET'])
def get_activities():
    """获取活动列表（“乐会理”板块）"""
    theme = request.args.get('theme')
    query = Activity.query
    if theme:
        query = query.filter_by(theme=theme)
    
    activities = query.all()
    return jsonify({
        'activities': [
            {
                'id': a.id,
                'title': a.title,
                'theme': a.theme,
                'time': a.time.strftime('%Y-%m-%d %H:%M') if a.time else None,
                'location': a.location,
                'signup_deadline': a.signup_deadline.strftime('%Y-%m-%d %H:%M') if a.signup_deadline else None,
                'description': a.description
            } for a in activities
        ]
    }), 200


# ---------------------- 错误处理 ----------------------
@app.errorhandler(404)
def not_found(error):
    return jsonify({'message': '接口不存在！'}), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({'message': '服务器内部错误！'}), 500


# ---------------------- 启动入口 ----------------------
if __name__ == '__main__':
    # 创建数据库表（首次运行时）
    with app.app_context():
        db.create_all()
    # 启动服务（debug模式仅用于开发，生产环境需关闭）
    app.run(debug=True, host='0.0.0.0', port=5000)