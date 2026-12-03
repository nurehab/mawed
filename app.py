
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
import sqlite3
import os
import uuid
from datetime import datetime, date
from functools import wraps

app = Flask(__name__)
app.secret_key = 'mawed_clinic_booking_2026'

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, 'database.db')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')   # صور الدكاترة
ALLOWED_IMAGES = {'png', 'jpg', 'jpeg', 'webp'}
app.config['MAX_CONTENT_LENGTH'] = 3 * 1024 * 1024

ADMIN_EMAIL = 'admin@gmail.com'
ADMIN_PASSWORD = '123456'

# 🧪 بيانات تجريبية بتتضاف أول مرة بس. خليها False قبل الاستخدام الفعلي
SEED_DEMO_DATA = True

# ⏰ مواعيد الكشف المتاحة يوميًا
TIME_SLOTS = ['10:00', '10:30', '11:00', '11:30', '12:00', '12:30', '13:00', '13:30',
              '17:00', '17:30', '18:00', '18:30', '19:00', '19:30', '20:00', '20:30']

STATUSES = {'pending': 'قيد المراجعة', 'confirmed': 'مؤكد', 'cancelled': 'ملغي'}

ICONS = ['heart-pulse', 'lungs', 'eye', 'ear', 'capsule', 'bandaid', 'person-arms-up', 'clipboard2-pulse', 'virus', 'droplet']


# ================================ 🗄️ قاعدة البيانات ================================
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def query_db(sql, params=(), one=False):
    """تنفيذ استعلام وإرجاع النتائج"""
    conn = get_db()
    try:
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()
    return (rows[0] if rows else None) if one else rows


def execute_db(sql, params=()):
    """تنفيذ أمر (إضافة / تعديل / حذف)"""
    conn = get_db()
    try:
        conn.execute(sql, params)
        conn.commit()
    finally:
        conn.close()


def init_db():
    """إعداد قاعدة البيانات"""
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    conn = get_db()
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS specialties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            doctor TEXT NOT NULL,
            description TEXT,
            link TEXT,
            icon TEXT DEFAULT 'heart-pulse',
            image TEXT DEFAULT '',
            price INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            specialty_id INTEGER NOT NULL,
            patient_name TEXT NOT NULL,
            age INTEGER NOT NULL,
            chronic TEXT,
            day TEXT NOT NULL,
            time TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TEXT
        );
    ''')
    if SEED_DEMO_DATA and conn.execute('SELECT COUNT(*) FROM specialties').fetchone()[0] == 0:
        seed_demo(conn)
    conn.commit()
    conn.close()
    print("🗄️ قاعدة البيانات جاهزة ✅")


def seed_demo(conn):
    """بيانات تجريبية: تخصصات + مريض + حجوزات"""
    specialties = [
        ('القلب والأوعية الدموية', 'د. أحمد سامي', 'تشخيص وعلاج أمراض القلب وضغط الدم وعدم انتظام ضربات القلب.', 'heart-pulse', 400),
        ('الصدر والجهاز التنفسي', 'د. منى عادل', 'علاج الربو والحساسية الصدرية والالتهابات الرئوية المزمنة.', 'lungs', 350),
        ('العيون', 'د. كريم فؤاد', 'فحص النظر وعلاج أمراض الشبكية والمياه البيضاء والزرقاء.', 'eye', 300),
        ('الأنف والأذن والحنجرة', 'د. هالة مصطفى', 'علاج التهابات الأذن والجيوب الأنفية واللوزتين.', 'ear', 300),
        ('الباطنة العامة', 'د. محمود رشاد', 'متابعة السكر والضغط وأمراض الجهاز الهضمي والكبد.', 'clipboard2-pulse', 250),
        ('العظام', 'د. ياسر نبيل', 'آلام المفاصل والظهر وإصابات الملاعب والكسور.', 'person-arms-up', 350),
    ]
    for name, doctor, desc, icon, price in specialties:
        conn.execute('INSERT INTO specialties (name, doctor, description, link, icon, price) VALUES (?, ?, ?, ?, ?, ?)',
                     (name, doctor, desc, 'https://maps.google.com/?q=' + doctor.replace(' ', '+'), icon, price))
    conn.execute('INSERT INTO users (name, phone, email, password) VALUES (?, ?, ?, ?)',
                 ('سارة محمد', '01012345678', 'sara@mail.com', 'Sara@123'))
    today = date.today().isoformat()
    for spec, day, time, status in [(1, today, '17:30', 'confirmed'), (3, today, '11:00', 'pending'), (5, '2026-10-02', '18:00', 'confirmed')]:
        conn.execute('''INSERT INTO bookings (user_id, specialty_id, patient_name, age, chronic, day, time, status, created_at)
                        VALUES (1, ?, 'سارة محمد', 34, 'لا يوجد', ?, ?, ?, ?)''', (spec, day, time, status, now()))


def now():
    return datetime.now().strftime('%Y-%m-%d %H:%M')


def save_image(file):
    """حفظ صورة الدكتور في static/uploads وإرجاع اسمها"""
    if not file or not file.filename:
        return ''
    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
    if ext not in ALLOWED_IMAGES:
        return None
    name = uuid.uuid4().hex + '.' + ext
    file.save(os.path.join(UPLOAD_FOLDER, name))
    return name


def delete_image(name):
    path = os.path.join(UPLOAD_FOLDER, name or '')
    if name and os.path.exists(path):
        os.remove(path)


# ================================ 🔐 الصلاحيات ================================
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash('❌ سجّل الدخول أولاً للحجز!', 'error')
            return redirect(url_for('login', next=request.path))
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get('is_admin'):
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return wrapper


@app.context_processor
def inject_globals():
    return {'STATUSES': STATUSES, 'year': datetime.now().year, 'today': date.today().isoformat(),
            'DEMO': SEED_DEMO_DATA, 'ADMIN_EMAIL': ADMIN_EMAIL, 'ADMIN_PASSWORD': ADMIN_PASSWORD}


@app.template_filter('initials')
def initials(name):
    parts = name.replace('د.', '').split()
    return ''.join(p[0] for p in parts[:2]) if parts else '؟'


# ================================ 🔑 الدخول والتسجيل ================================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()

        if len(name) < 3 or len(password) < 6:
            flash('❌ الاسم 3 أحرف على الأقل وكلمة المرور 6 على الأقل!', 'error')
        elif not (phone.isdigit() and len(phone) == 11):
            flash('❌ رقم الهاتف يجب أن يكون 11 رقمًا!', 'error')
        elif '@' not in email or email == ADMIN_EMAIL:
            flash('❌ البريد الإلكتروني غير صحيح!', 'error')
        else:
            try:
                execute_db('INSERT INTO users (name, phone, email, password) VALUES (?, ?, ?, ?)',
                           (name, phone, email, password))
                flash('✅ تم التسجيل بنجاح! قم بتسجيل الدخول', 'success')
                return redirect(url_for('login'))
            except sqlite3.IntegrityError:
                flash('❌ البريد الإلكتروني مسجل مسبقاً!', 'error')
        return render_template('register.html', form=request.form)
    return render_template('register.html', form={})


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()

        # Admin Login
        if email == ADMIN_EMAIL and password == ADMIN_PASSWORD:
            session.clear()
            session['is_admin'] = True
            session['user_name'] = 'الإدارة'
            return redirect(url_for('admin_dashboard'))

        # User Login
        user = query_db('SELECT * FROM users WHERE email = ? AND password = ?', (email, password), one=True)
        if user:
            session.clear()
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            flash(f'👋 أهلاً {user["name"]}', 'success')
            next_url = request.form.get('next', '')
            return redirect(next_url if next_url.startswith('/') and not next_url.startswith('//') else url_for('index'))
        flash('❌ البريد الإلكتروني أو كلمة المرور غير صحيحة!', 'error')
    return render_template('login.html', next=request.args.get('next', ''))


@app.route('/logout')
def logout():
    session.clear()
    flash('👋 تسجيل خروج ناجح', 'info')
    return redirect(url_for('index'))


# ================================ 🏥 صفحات الموقع ================================
@app.route('/')
def index():
    specialties = query_db('SELECT * FROM specialties ORDER BY id LIMIT 6')
    stats = {
        'specialties': query_db('SELECT COUNT(*) FROM specialties', one=True)[0],
        'bookings': query_db("SELECT COUNT(*) FROM bookings WHERE status != 'cancelled'", one=True)[0],
        'patients': query_db('SELECT COUNT(*) FROM users', one=True)[0],
    }
    return render_template('index.html', specialties=specialties, stats=stats)


@app.route('/specialties')
def specialties():
    """البحث عن تخصص"""
    q = request.args.get('q', '').strip()
    rows = query_db('SELECT * FROM specialties WHERE name LIKE ? OR doctor LIKE ? ORDER BY id', (f'%{q}%', f'%{q}%'))
    return render_template('specialties.html', specialties=rows, q=q)


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/book/<int:spec_id>', methods=['GET', 'POST'])
@login_required
def book(spec_id):
    """حجز موعد في تخصص"""
    spec = query_db('SELECT * FROM specialties WHERE id = ?', (spec_id,), one=True)
    if not spec:
        abort(404)
    user = query_db('SELECT * FROM users WHERE id = ?', (session['user_id'],), one=True)
    form = {'patient_name': user['name'], 'age': '', 'chronic': '', 'day': request.args.get('day', ''), 'time': ''}

    if request.method == 'POST':
        form = {k: request.form.get(k, '').strip() for k in form}
        error = validate_booking(form, spec_id)
        if error:
            flash(error, 'error')
        else:
            execute_db('''INSERT INTO bookings (user_id, specialty_id, patient_name, age, chronic, day, time, status, created_at)
                          VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)''',
                       (session['user_id'], spec_id, form['patient_name'], int(form['age']),
                        form['chronic'] or 'لا يوجد', form['day'], form['time'], now()))
            flash(f'✅ تم إرسال طلب الحجز مع {spec["doctor"]} يوم {form["day"]} الساعة {form["time"]}', 'success')
            return redirect(url_for('my_bookings'))

    # المواعيد المحجوزة لليوم المختار (عشان تتقفل في القائمة)
    taken = []
    if form['day']:
        taken = [r['time'] for r in query_db("SELECT time FROM bookings WHERE specialty_id = ? AND day = ? AND status != 'cancelled'",
                                             (spec_id, form['day']))]
    return render_template('book.html', spec=spec, form=form, slots=TIME_SLOTS, taken=taken,
                           now_time=datetime.now().strftime('%H:%M'))


def validate_booking(form, spec_id):
    """التحقق من بيانات الحجز، وإرجاع رسالة خطأ أو None"""
    if len(form['patient_name']) < 3:
        return '❌ اكتب اسم المريض!'
    if not form['age'].isdigit() or not 0 < int(form['age']) < 120:
        return '❌ السن غير صحيح!'
    if form['day'] < date.today().isoformat():
        return '❌ اختر تاريخًا من اليوم أو بعده!'
    if form['time'] not in TIME_SLOTS:
        return '❌ اختر موعدًا من المواعيد المتاحة!'
    if form['day'] == date.today().isoformat() and form['time'] <= datetime.now().strftime('%H:%M'):
        return '❌ هذا الموعد فات، اختر موعدًا لاحقًا!'
    busy = query_db("SELECT id FROM bookings WHERE specialty_id = ? AND day = ? AND time = ? AND status != 'cancelled'",
                    (spec_id, form['day'], form['time']), one=True)
    if busy:
        return '❌ هذا الموعد محجوز بالفعل، اختر موعدًا آخر!'
    return None


@app.route('/my-bookings', methods=['GET', 'POST'])
@login_required
def my_bookings():
    if request.method == 'POST' and request.form.get('action') == 'cancel_booking':
        execute_db("UPDATE bookings SET status = 'cancelled' WHERE id = ? AND user_id = ? AND status = 'pending'",
                   (request.form.get('booking_id'), session['user_id']))
        flash('✅ تم إلغاء الحجز', 'success')
        return redirect(url_for('my_bookings'))

    rows = query_db('''SELECT b.*, s.name AS spec_name, s.doctor, s.link FROM bookings b
                       JOIN specialties s ON s.id = b.specialty_id
                       WHERE b.user_id = ? ORDER BY b.day DESC, b.time DESC''', (session['user_id'],))
    return render_template('my_bookings.html', bookings=rows)


# ================================ 👨‍💻 لوحة الأدمن ================================
@app.route('/admin', methods=['GET', 'POST'])
@admin_required
def admin_dashboard():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'update_status':
            update_status()
        elif action == 'delete_booking':
            delete_booking()
        return redirect(url_for('admin_dashboard', status=request.args.get('status', '')))

    status = request.args.get('status', '')
    sql = '''SELECT b.*, s.name AS spec_name, s.doctor, u.phone FROM bookings b
             JOIN specialties s ON s.id = b.specialty_id JOIN users u ON u.id = b.user_id'''
    params = ()
    if status in STATUSES:
        sql += ' WHERE b.status = ?'
        params = (status,)
    bookings = query_db(sql + ' ORDER BY b.day DESC, b.time DESC', params)

    counts = {s: 0 for s in STATUSES}
    for r in query_db('SELECT status, COUNT(*) AS n FROM bookings GROUP BY status'):
        counts[r['status']] = r['n']
    today_count = query_db("SELECT COUNT(*) FROM bookings WHERE day = ? AND status != 'cancelled'",
                           (date.today().isoformat(),), one=True)[0]
    return render_template('admin_dashboard.html', bookings=bookings, counts=counts, status=status, today_count=today_count)


def update_status():
    """استقبال (تأكيد) أو إلغاء حجز"""
    new_status = request.form.get('status')
    if new_status in STATUSES:
        execute_db('UPDATE bookings SET status = ? WHERE id = ?', (new_status, request.form.get('booking_id')))
        flash(f'✅ تم تغيير حالة الحجز إلى "{STATUSES[new_status]}"', 'success')


def delete_booking():
    """مسح الحجز"""
    execute_db('DELETE FROM bookings WHERE id = ?', (request.form.get('booking_id'),))
    flash('✅ تم مسح الحجز', 'success')


@app.route('/admin/specialties', methods=['GET', 'POST'])
@admin_required
def admin_specialties():
    if request.method == 'POST' and request.form.get('action') == 'delete_specialty':
        spec_id = request.form.get('spec_id')
        spec = query_db('SELECT * FROM specialties WHERE id = ?', (spec_id,), one=True)
        if spec:
            delete_image(spec['image'])
            execute_db('DELETE FROM bookings WHERE specialty_id = ?', (spec_id,))
            execute_db('DELETE FROM specialties WHERE id = ?', (spec_id,))
            flash('✅ تم حذف التخصص وحجوزاته', 'success')
        return redirect(url_for('admin_specialties'))

    rows = query_db('''SELECT s.*, COUNT(b.id) AS total FROM specialties s
                       LEFT JOIN bookings b ON b.specialty_id = s.id AND b.status != 'cancelled'
                       GROUP BY s.id ORDER BY s.id''')
    return render_template('admin_specialties.html', specialties=rows)


@app.route('/admin/specialties/new', methods=['GET', 'POST'])
@app.route('/admin/specialties/<int:spec_id>/edit', methods=['GET', 'POST'])
@admin_required
def specialty_form(spec_id=None):
    """إضافة / تعديل تخصص"""
    spec = query_db('SELECT * FROM specialties WHERE id = ?', (spec_id,), one=True) if spec_id else None
    if spec_id and not spec:
        abort(404)

    if request.method == 'POST':
        f = request.form
        name, doctor = f.get('name', '').strip(), f.get('doctor', '').strip()
        description, link = f.get('description', '').strip(), f.get('link', '').strip()
        icon = f.get('icon') if f.get('icon') in ICONS else 'heart-pulse'
        price = int(f.get('price')) if f.get('price', '').isdigit() else 0
        image = save_image(request.files.get('image'))

        if not name or not doctor:
            flash('❌ اسم التخصص واسم الدكتور مطلوبين!', 'error')
        elif link and not link.startswith(('http://', 'https://')):
            flash('❌ لينك العيادة يجب أن يبدأ بـ http:// أو https://', 'error')
        elif image is None:
            flash('❌ الصورة يجب أن تكون PNG أو JPG أو WEBP!', 'error')
        elif spec:
            if image:
                delete_image(spec['image'])
            execute_db('UPDATE specialties SET name=?, doctor=?, description=?, link=?, icon=?, price=?, image=? WHERE id=?',
                       (name, doctor, description, link, icon, price, image or spec['image'], spec_id))
            flash(f'✅ تم تعديل التخصص "{name}"', 'success')
            return redirect(url_for('admin_specialties'))
        else:
            execute_db('INSERT INTO specialties (name, doctor, description, link, icon, price, image) VALUES (?, ?, ?, ?, ?, ?, ?)',
                       (name, doctor, description, link, icon, price, image))
            flash(f'✅ تم إضافة التخصص "{name}"', 'success')
            return redirect(url_for('admin_specialties'))
        if image:
            delete_image(image)
    return render_template('specialty_form.html', spec=spec, form=request.form if request.method == 'POST' else (spec or {}), icons=ICONS)


@app.route('/admin/patients', methods=['GET', 'POST'])
@admin_required
def admin_patients():
    if request.method == 'POST' and request.form.get('action') == 'delete_user':
        user_id = request.form.get('user_id')
        execute_db('DELETE FROM bookings WHERE user_id = ?', (user_id,))
        execute_db('DELETE FROM users WHERE id = ?', (user_id,))
        flash('✅ تم حذف المريض وحجوزاته', 'success')
        return redirect(url_for('admin_patients'))

    rows = query_db('''SELECT u.*, COUNT(b.id) AS total FROM users u
                       LEFT JOIN bookings b ON b.user_id = u.id GROUP BY u.id ORDER BY u.id DESC''')
    return render_template('admin_patients.html', patients=rows)


@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404


if __name__ == '__main__':
    print("🚀 إعداد موعد - نظام حجز مواعيد العيادات!")
    init_db()

    print("\n" + "=" * 60)
    print("✅ MAWED - نظام حجز مواعيد العيادات!".center(60))
    print("=" * 60)
    print("🏠 الموقع:      http://127.0.0.1:5000/".center(60))
    print("👤 مريض تجريبي: sara@mail.com / Sara@123".center(60))
    print("👨‍💻 Admin:      http://127.0.0.1:5000/admin".center(60))
    print(f"🔑 Login:       {ADMIN_EMAIL} / {ADMIN_PASSWORD}".center(60))
    print("=" * 60)

    app.run(debug=True, host='127.0.0.1', port=5000)
