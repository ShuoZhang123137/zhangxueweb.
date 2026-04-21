from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy

# 初始化网站
app = Flask(__name__)
# 必须设置密钥，用于登录状态保存
app.secret_key = 'campus_food_123456'

# 数据库配置
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///school_food.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)


# ====================== 数据库表 ======================

# 用户表（学生/骑手）
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    password = db.Column(db.String(20), nullable=False)
    role = db.Column(db.String(10), default='student')  # student 或 rider


# 菜品表
class Food(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    price = db.Column(db.Float, nullable=False)
    canteen = db.Column(db.String(20), default='一食堂')


# 购物车表
class Cart(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False)
    food_id = db.Column(db.Integer, nullable=False)
    food_name = db.Column(db.String(50), nullable=False)
    price = db.Column(db.Float, nullable=False)


# 订单表
class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    status = db.Column(db.String(20), default='待接单')
    user_id = db.Column(db.Integer, nullable=False)
    rider_id = db.Column(db.Integer, default=0)
    total_price = db.Column(db.Float, default=0)


# ====================== 路由：页面 ======================

# 1. 登录页
@app.route('/')
def login():
    return render_template('login.html')


# 登录验证接口
@app.route('/dologin', methods=['POST'])
def dologin():
    username = request.form.get('username')
    password = request.form.get('password')

    user = User.query.filter_by(username=username, password=password).first()
    if not user:
        return "登录失败，账号或密码错误"

    # 登录成功，保存到会话
    session['user_id'] = user.id
    session['username'] = user.username
    session['role'] = user.role

    return redirect(url_for('index'))


# 2. 菜品列表页（首页）
@app.route('/index')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    foods = Food.query.all()
    return render_template('index.html', foods=foods)


# 3. 加入购物车
@app.route('/addcart/<int:food_id>')
def addcart(food_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    food = Food.query.get(food_id)
    user_id = session['user_id']

    cart = Cart(
        user_id=user_id,
        food_id=food.id,
        food_name=food.name,
        price=food.price
    )
    db.session.add(cart)
    db.session.commit()

    return redirect(url_for('cart'))


# 4. 购物车页面
@app.route('/cart')
def cart():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    cart_list = Cart.query.filter_by(user_id=user_id).all()

    total = 0
    for item in cart_list:
        total += item.price

    return render_template('cart.html', cart=cart_list, total=total)


# 5. 提交订单（购物车 → 订单）
@app.route('/createorder')
def createorder():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    cart_list = Cart.query.filter_by(user_id=user_id).all()

    total = 0
    for item in cart_list:
        total += item.price

    # 创建订单
    order = Order(
        user_id=user_id,
        total_price=total
    )
    db.session.add(order)

    # 清空购物车
    for item in cart_list:
        db.session.delete(item)

    db.session.commit()
    return redirect(url_for('order'))


# 6. 我的订单页
@app.route('/order')
def order():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    orders = Order.query.filter_by(user_id=user_id).all()
    return render_template('order.html', orders=orders)


# 7. 骑手中心
@app.route('/rider')
def rider():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # 只看待接单
    orders = Order.query.filter_by(status='待接单').all()
    return render_template('rider.html', orders=orders)


# 骑手接单
@app.route('/takeorder/<int:order_id>')
def takeorder(order_id):
    order = Order.query.get(order_id)
    order.status = '配送中'
    order.rider_id = session['user_id']
    db.session.commit()
    return redirect(url_for('rider'))


# 8. 个人中心
@app.route('/user')
def user():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    return render_template('user.html')


# 退出登录
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ====================== 启动项目 ======================
if __name__ == '__main__':
    with app.app_context():
        db.create_all()

        # 初始化测试账号
        if not User.query.filter_by(username='student').first():
            u1 = User(username='student', password='123', role='student')
            u2 = User(username='rider', password='123', role='rider')
            db.session.add(u1)
            db.session.add(u2)

        # 初始化菜品
        if not Food.query.first():
            foods = [
                Food(name='宫保鸡丁', price=12, canteen='一食堂'),
                Food(name='番茄炒蛋', price=8, canteen='一食堂'),
                Food(name='黄焖鸡米饭', price=15, canteen='二食堂'),
                Food(name='兰州拉面', price=10, canteen='二食堂'),
                Food(name='麻辣香锅', price=18, canteen='二食堂')
            ]
            db.session.add_all(foods)
        db.session.commit()

    app.run(debug=True)