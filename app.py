import os
import re
import secrets
import uuid
from datetime import date
from functools import wraps
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from database import get_db_connection, initialize_database
from models import Item
from linked_list import LinkedList
from stack import Stack
from queue import Queue
from bst import BST
from campus_graph import build_campus_graph
from matcher import calculate_match, material_groups
from greedy_match import greedy_select_matches
from search_sort import binary_search, insertion_sort, linear_search, merge_sort

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get('BACK2YOU_SECRET_KEY') or secrets.token_hex(32),
    MAX_CONTENT_LENGTH=5 * 1024 * 1024 + 128 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=os.environ.get('BACK2YOU_HTTPS', '').lower() == 'true',
)
UPLOAD_DIR = Path(app.root_path) / 'static' / 'uploads'
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp'}
initialize_database()

# Keep the course data structures connected to real, public report records.
items = LinkedList()
action_stack = Stack()
report_queue = Queue()
date_tree = BST()
location_graph = build_campus_graph()


def csrf_token():
    token = session.get('_csrf_token')
    if token is None:
        token = uuid.uuid4().hex
        session['_csrf_token'] = token
    return token


@app.context_processor
def inject_template_helpers():
    unread = 0
    if session.get('user_id') and 'db' in g:
        unread = g.db.execute('SELECT count(*) FROM notifications WHERE user_id=? AND is_read=0', (session['user_id'],)).fetchone()[0]
    return {'csrf_token': csrf_token, 'unread_notifications': unread}


@app.before_request
def protect_post_requests():
    if request.method == 'POST':
        sent = request.form.get('_csrf_token', '')
        expected = session.get('_csrf_token', '')
        if not sent or not expected or not __import__('hmac').compare_digest(sent, expected):
            abort(400, description='Form security token expired. Please reload and try again.')


def db():
    if 'db' not in g:
        g.db = get_db_connection()
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    connection = g.pop('db', None)
    if connection is not None:
        connection.close()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get('user_id'):
            return redirect(url_for('login', next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if session.get('role') != 'admin':
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def safe_next(target):
    if not target:
        return None
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc or not target.startswith('/') or target.startswith('//') or '\\' in target:
        return None
    return target


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def save_image():
    uploaded = request.files.get('item_image')
    if not uploaded or not uploaded.filename:
        return None
    if not allowed_file(uploaded.filename):
        raise ValueError('Please upload a JPG, JPEG, PNG, or WebP image.')
    suffix = uploaded.filename.rsplit('.', 1)[1].lower()
    uploaded.stream.seek(0, os.SEEK_END)
    file_size = uploaded.stream.tell()
    uploaded.stream.seek(0)
    if file_size > 5 * 1024 * 1024:
        raise ValueError('Please choose an image smaller than 5 MB.')
    filename = secure_filename(f'{uuid.uuid4().hex}.{suffix}')
    # Check file signatures so a renamed executable is not accepted as an image.
    uploaded.stream.seek(0)
    header = uploaded.stream.read(12)
    uploaded.stream.seek(0)
    valid = (
        (suffix in {'jpg','jpeg'} and header.startswith(b'\xff\xd8\xff')) or
        (suffix == 'png' and header.startswith(b'\x89PNG\r\n\x1a\n')) or
        (suffix == 'webp' and header.startswith(b'RIFF') and header[8:12] == b'WEBP')
    )
    if not valid:
        raise ValueError('The selected file does not match its image type.')
    uploaded.save(UPLOAD_DIR / filename)
    return f'uploads/{filename}'


def item_from_row(row):
    item = Item(row['report_id'], row['item_name'], row['category'], row['status'], row['location'], row['report_date'], row['description'], row['image_path'])
    item.user_id = row['user_id']
    item.report_status = row['report_status']
    return item


def rebuild_structures():
    global items, action_stack, report_queue, date_tree
    items, action_stack, report_queue, date_tree = LinkedList(), Stack(), Queue(), BST()
    rows = db().execute("SELECT * FROM reports WHERE report_status='approved' ORDER BY report_id").fetchall()
    for row in rows:
        item = item_from_row(row)
        items.insert(item)
        date_tree.insert(item.date, item)
        action_stack.push(item)
    pending = db().execute("SELECT * FROM reports WHERE report_status='pending' ORDER BY created_at, report_id").fetchall()
    for row in pending:
        report_queue.enqueue(item_from_row(row))


with app.app_context():
    rebuild_structures()


def get_report(report_id, public_only=False):
    query = 'SELECT * FROM reports WHERE report_id=?'
    if public_only:
        query += " AND report_status='approved'"
    return db().execute(query, (report_id,)).fetchone()


def validate_report_form():
    values = {key: request.form.get(key, '').strip() for key in ('item_name','category','location','date','description')}
    lengths = {'item_name':100,'category':50,'location':120,'description':2000}
    if not all(values.values()):
        raise ValueError('Please complete all required fields.')
    if any(len(values[k]) > limit for k, limit in lengths.items()):
        raise ValueError('One or more fields exceed the allowed length.')
    try:
        parsed = date.fromisoformat(values['date'])
        if parsed > date.today():
            raise ValueError('The item date cannot be in the future.')
    except ValueError as exc:
        if str(exc) == 'The item date cannot be in the future.':
            raise
        raise ValueError('Please enter a valid item date.') from exc
    return values


@app.route('/')
def home():
    filters = {key: request.args.get(key, '').strip() for key in ('q','category','location','from_date','to_date')}
    kind = request.args.get('type', '').upper()
    sort_by = request.args.get('sort_by', 'date')
    method = request.args.get('method', 'linear')
    query = "SELECT * FROM reports WHERE report_status='approved' AND report_status!='resolved'"
    params = []
    if kind in ('LOST','FOUND'):
        query += ' AND status=?'; params.append(kind)
    if filters['category']:
        query += ' AND category=? COLLATE NOCASE'; params.append(filters['category'])
    if filters['location']:
        query += ' AND location LIKE ? COLLATE NOCASE'; params.append('%'+filters['location']+'%')
    if filters['from_date']:
        query += ' AND report_date>=?'; params.append(filters['from_date'])
    if filters['to_date']:
        query += ' AND report_date<=?'; params.append(filters['to_date'])
    rows = db().execute(query + ' ORDER BY report_date DESC, report_id DESC', params).fetchall()
    public_items = [item_from_row(r) for r in rows]
    if filters['q']:
        if method == 'binary':
            exact = binary_search(public_items, filters['q'])
            # Binary search is exact by design; retain substring search as fallback.
            displayed = exact or linear_search(public_items, filters['q'])
        else:
            method = 'linear'; displayed = linear_search(public_items, filters['q'])
    else:
        displayed = public_items
    if sort_by == 'name':
        displayed = merge_sort(displayed)
    else:
        sort_by = 'date'; displayed = insertion_sort(displayed)
    categories = [r[0] for r in db().execute("SELECT DISTINCT category FROM reports WHERE report_status='approved' ORDER BY category COLLATE NOCASE")]
    locations = [r[0] for r in db().execute("SELECT DISTINCT location FROM reports WHERE report_status='approved' ORDER BY location COLLATE NOCASE")]
    return render_template('index.html', items=displayed, filters=filters, kind=kind, method=method, sort_by=sort_by, categories=categories, locations=locations)


@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method == 'GET':
        return render_template('signup.html', error=None)
    name = request.form.get('name','').strip()
    email = request.form.get('email','').strip().lower()
    password = request.form.get('password','')
    if not name or len(name) > 100 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email) or len(email)>254:
        return render_template('signup.html', error='Enter your name and a valid email address.'), 400
    if len(password)<10 or len(password)>128:
        return render_template('signup.html', error='Use a password between 10 and 128 characters.'), 400
    try:
        db().execute('INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)',(name,email,generate_password_hash(password), 'user'))
        db().commit()
    except sqlite3.IntegrityError:
        db().rollback()
        return render_template('signup.html', error='An account with this email already exists.'), 409
    flash('Account created. Please log in.')
    return redirect(url_for('login'))


@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html', error=None, registered=request.args.get('registered') == '1')
    email = request.form.get('email','').strip().lower()
    password = request.form.get('password','')
    user = db().execute('SELECT * FROM users WHERE email=? COLLATE NOCASE',(email,)).fetchone()
    if not user or not check_password_hash(user['password_hash'], password):
        return render_template('login.html', error='Incorrect email or password.', registered=False), 401
    session.clear()
    session['user_id'] = user['user_id']; session['user_name'] = user['name']; session['user_email'] = user['email']; session['role'] = user['role']
    destination = safe_next(request.args.get('next'))
    return redirect(destination or (url_for('admin_dashboard') if user['role']=='admin' else url_for('dashboard')))


@app.post('/logout')
@login_required
def logout():
    session.clear()
    return redirect(url_for('home'))


@app.get('/notifications/count')
@login_required
def notification_count():
    count=db().execute('SELECT count(*) FROM notifications WHERE user_id=? AND is_read=0',(session['user_id'],)).fetchone()[0]
    return jsonify(unread=count)


def create_report(status):
    if request.method == 'GET':
        return render_template('report.html', status=status.lower(), success=False, error=None, today=date.today().isoformat())
    image_path = None
    try:
        data = validate_report_form()
        image_path = save_image()
        cursor = db().execute('''INSERT INTO reports(user_id,item_name,category,status,location,report_date,description,image_path)
        VALUES(?,?,?,?,?,?,?,?)''',(session['user_id'],data['item_name'],data['category'],status,data['location'],data['date'],data['description'],image_path))
        report_id = cursor.lastrowid
        if image_path:
            db().execute('INSERT INTO report_images(report_id,image_path) VALUES(?,?)',(report_id,image_path))
        db().execute("INSERT INTO report_status_history(report_id,changed_by,new_status,note) VALUES(?,?,'pending','Submitted for admin review')",(report_id,session['user_id']))
        db().commit(); rebuild_structures()
        return render_template('report.html', status=status.lower(), success=True, error=None, today=date.today().isoformat())
    except (ValueError, sqlite3.Error) as exc:
        db().rollback()
        if image_path:
            (UPLOAD_DIR / Path(image_path).name).unlink(missing_ok=True)
        app.logger.exception('Report submission failed') if isinstance(exc, sqlite3.Error) else None
        return render_template('report.html', status=status.lower(), success=False, error=str(exc) if isinstance(exc, ValueError) else 'Your report could not be saved.', today=date.today().isoformat()), 400


@app.route('/report/lost', methods=['GET','POST'])
@login_required
def report_lost(): return create_report('LOST')

@app.route('/report/found', methods=['GET','POST'])
@login_required
def report_found(): return create_report('FOUND')


@app.get('/item/<int:item_id>')
def item_details(item_id):
    row = get_report(item_id, public_only=True)
    if not row: abort(404)
    claim_exists = bool(session.get('user_id') and db().execute("SELECT 1 FROM claims WHERE report_id=? AND user_id=? AND status!='withdrawn'",(item_id,session['user_id'])).fetchone())
    return render_template('item_details.html', item=item_from_row(row), claim_exists=claim_exists)


@app.route('/matches/<int:item_id>')
def find_matches(item_id):
    row = get_report(item_id, public_only=True)
    if not row: abort(404)
    selected = item_from_row(row)
    if selected.status != 'LOST': abort(404)
    matches=[]
    for candidate_row in db().execute("SELECT * FROM reports WHERE status='FOUND' AND report_status='approved' AND resolved_at IS NULL AND report_id!=? ORDER BY report_id",(item_id,)):
        candidate=item_from_row(candidate_row)
        score=calculate_match(selected,candidate,location_graph)
        explanation=[]
        if selected.item_name.casefold()==candidate.item_name.casefold(): explanation.append('same item name (+35)')
        if selected.category.casefold()==candidate.category.casefold(): explanation.append('same category (+15)')
        if selected.location.casefold()==candidate.location.casefold(): explanation.append('same location (+20)')
        elif candidate.location.casefold() in [x.casefold() for x in location_graph.nearby(selected.location,2)]: explanation.append('nearby campus location (+10)')
        if selected.date==candidate.date: explanation.append('same reported date (+20)')
        shared = {w.strip('.,!?;:').lower() for w in selected.description.split() if len(w.strip('.,!?;:')) > 3} & {w.strip('.,!?;:').lower() for w in candidate.description.split() if len(w.strip('.,!?;:')) > 3}
        if shared:
            explanation.append(f"shared description terms: {', '.join(sorted(shared))} (up to +10)")
        lost_materials = material_groups(selected.description)
        found_materials = material_groups(candidate.description)
        if lost_materials & found_materials:
            explanation.append(f"matching material: {', '.join(sorted(lost_materials & found_materials))} (+15)")
        elif lost_materials and found_materials:
            explanation.append(f"material conflict: {', '.join(sorted(lost_materials))} vs {', '.join(sorted(found_materials))} (-30)")
        claim_exists = bool(session.get('user_id') and db().execute("SELECT 1 FROM claims WHERE report_id=? AND user_id=? AND status!='withdrawn'",(candidate.item_id,session['user_id'])).fetchone())
        matches.append({'item':candidate,'score':score,'explanation':explanation,'claim_exists':claim_exists,'is_owner':candidate.user_id==session.get('user_id')})
    matches=greedy_select_matches(matches,minimum_score=1,limit=5)
    return render_template('matches.html',lost_item=selected,matches=matches)


@app.get('/browse')
def browse_by_date():
    rebuild_structures()
    start=request.args.get('from_date',''); end=request.args.get('to_date',''); order=request.args.get('order','inorder')
    ordered=date_tree.range_query(start,end) if start and end else (date_tree.preorder() if order=='preorder' else date_tree.postorder() if order=='postorder' else date_tree.inorder())
    return render_template('browse.html',items=ordered,order='range' if start and end else order,from_date=start,to_date=end)


@app.get('/dashboard')
@login_required
def dashboard():
    reports=db().execute('SELECT * FROM reports WHERE user_id=? ORDER BY created_at DESC',(session['user_id'],)).fetchall()
    claims=db().execute('''SELECT c.*,r.item_name,r.status AS item_type,r.report_status FROM claims c JOIN reports r ON r.report_id=c.report_id WHERE c.user_id=? ORDER BY c.created_at DESC''',(session['user_id'],)).fetchall()
    claim_threads={c['claim_id']:db().execute('SELECT m.*,u.name AS sender,u.role FROM claim_messages m JOIN users u ON u.user_id=m.sender_id WHERE m.claim_id=? ORDER BY m.created_at,m.message_id',(c['claim_id'],)).fetchall() for c in claims}
    notifications=db().execute('SELECT * FROM notifications WHERE user_id=? AND is_read=0 ORDER BY created_at DESC LIMIT 20',(session['user_id'],)).fetchall()
    db().execute('UPDATE notifications SET is_read=1 WHERE user_id=?',(session['user_id'],)); db().commit()
    return render_template('dashboard.html',reports=reports,claims=claims,claim_threads=claim_threads,notifications=notifications)


@app.post('/reports/<int:item_id>/withdraw')
@login_required
def withdraw_report(item_id):
    row=db().execute('SELECT * FROM reports WHERE report_id=? AND user_id=?',(item_id,session['user_id'])).fetchone()
    if not row or row['status']!='LOST' or row['report_status'] not in ('pending','approved'):
        abort(404)
    db().execute("UPDATE reports SET report_status='resolved',resolved_at=CURRENT_TIMESTAMP,review_note='Withdrawn by the reporter' WHERE report_id=?",(item_id,))
    db().execute("INSERT INTO report_status_history(report_id,changed_by,old_status,new_status,note) VALUES(?,?,?,'resolved','Reporter took back this lost report')",(item_id,session['user_id'],row['report_status']))
    db().commit(); rebuild_structures()
    flash('Your lost report was taken back and removed from public browsing and matching.')
    return redirect(url_for('dashboard'))


@app.post('/item/<int:item_id>/claim')
@login_required
def submit_claim(item_id):
    row=get_report(item_id,public_only=True)
    if not row or row['status']!='FOUND' or row['user_id']==session['user_id']: abort(404)
    message=request.form.get('message','').strip()
    if len(message)<10 or len(message)>1000:
        flash('Add a short description that helps verify ownership (10–1000 characters).','error')
        return redirect(url_for('item_details',item_id=item_id))
    try:
        cursor = db().execute('INSERT INTO claims(report_id,user_id,message) VALUES(?,?,?)',(item_id,session['user_id'],message))
        claim_id = cursor.lastrowid
        db().execute('INSERT INTO claim_messages(claim_id,sender_id,body) VALUES(?,?,?)',(claim_id,session['user_id'],message))
        admins = db().execute("SELECT user_id FROM users WHERE role='admin'").fetchall()
        for admin in admins:
            db().execute('INSERT INTO notifications(user_id,title,message,link) VALUES(?,?,?,?)',(admin['user_id'],'New ownership claim',f"{session.get('user_name','A student')} submitted a claim for {row['item_name']}.",url_for('admin_dashboard')+'#claims'))
        db().commit(); flash('Your claim was sent to the campus admin for verification. You can follow up in your dashboard.')
    except sqlite3.IntegrityError:
        db().rollback(); flash('You already submitted a claim for this item.','error')
    return redirect(url_for('dashboard'))


@app.post('/claims/<int:claim_id>/withdraw')
@login_required
def withdraw_claim(claim_id):
    db().execute("UPDATE claims SET status='withdrawn',updated_at=CURRENT_TIMESTAMP WHERE claim_id=? AND user_id=? AND status='pending'",(claim_id,session['user_id']))
    db().commit(); return redirect(url_for('dashboard'))


@app.post('/claims/<int:claim_id>/message')
@login_required
def send_claim_message(claim_id):
    claim = db().execute('SELECT * FROM claims WHERE claim_id=?',(claim_id,)).fetchone()
    if not claim or (claim['user_id'] != session['user_id'] and session.get('role') != 'admin'):
        abort(404)
    if claim['status'] not in ('pending','approved'):
        flash('This claim conversation is closed.','error')
        return redirect(url_for('admin_dashboard')+'#claims' if session.get('role')=='admin' else url_for('dashboard'))
    body = request.form.get('message','').strip()
    if len(body) < 2 or len(body) > 1000:
        flash('Messages must be between 2 and 1000 characters.','error')
        return redirect(url_for('admin_dashboard')+'#claims' if session.get('role')=='admin' else url_for('dashboard'))
    db().execute('INSERT INTO claim_messages(claim_id,sender_id,body) VALUES(?,?,?)',(claim_id,session['user_id'],body))
    report = get_report(claim['report_id'])
    if session.get('role') == 'admin':
        recipient_ids = [claim['user_id']]
        title = 'Admin replied to your claim'
    else:
        recipient_ids = [r['user_id'] for r in db().execute("SELECT user_id FROM users WHERE role='admin'").fetchall()]
        title = 'Student replied to an ownership claim'
    for recipient_id in recipient_ids:
        db().execute('INSERT INTO notifications(user_id,title,message,link) VALUES(?,?,?,?)',(recipient_id,title,f"New message about {report['item_name']}.",url_for('admin_dashboard')+'#claims' if session.get('role')!='admin' else url_for('dashboard')))
    db().commit()
    flash('Message sent.')
    return redirect(url_for('admin_dashboard')+'#claims' if session.get('role')=='admin' else url_for('dashboard'))


@app.get('/admin')
@admin_required
def admin_dashboard():
    stats={key:db().execute(sql).fetchone()[0] for key,sql in {'pending_reports':"SELECT count(*) FROM reports WHERE report_status='pending'",'approved_reports':"SELECT count(*) FROM reports WHERE report_status='approved'",'pending_claims':"SELECT count(*) FROM claims WHERE status='pending'",'resolved':"SELECT count(*) FROM reports WHERE report_status='resolved'",'users':'SELECT count(*) FROM users'}.items()}
    users=db().execute('''SELECT u.user_id,u.name,u.email,u.role,u.created_at, COUNT(DISTINCT r.report_id) AS report_count, COUNT(DISTINCT c.claim_id) AS claim_count FROM users u LEFT JOIN reports r ON r.user_id=u.user_id LEFT JOIN claims c ON c.user_id=u.user_id GROUP BY u.user_id ORDER BY u.created_at DESC,u.user_id DESC''').fetchall()
    reports=db().execute('SELECT r.*,u.name AS reporter FROM reports r JOIN users u USING(user_id) ORDER BY CASE report_status WHEN \'pending\' THEN 0 ELSE 1 END,created_at DESC').fetchall()
    claims=db().execute('''SELECT c.*,r.item_name,r.status AS item_type,u.name AS claimant,u.email AS claimant_email,o.name AS reporter,o.email AS reporter_email FROM claims c JOIN reports r USING(report_id) JOIN users u ON u.user_id=c.user_id JOIN users o ON o.user_id=r.user_id ORDER BY CASE c.status WHEN 'pending' THEN 0 ELSE 1 END,c.created_at DESC''').fetchall()
    claim_threads={c['claim_id']:db().execute('SELECT m.*,u.name AS sender,u.role FROM claim_messages m JOIN users u ON u.user_id=m.sender_id WHERE m.claim_id=? ORDER BY m.created_at,m.message_id',(c['claim_id'],)).fetchall() for c in claims}
    notifications=db().execute('SELECT * FROM notifications WHERE user_id=? AND is_read=0 ORDER BY created_at DESC LIMIT 20',(session['user_id'],)).fetchall()
    db().execute('UPDATE notifications SET is_read=1 WHERE user_id=?',(session['user_id'],)); db().commit()
    return render_template('admin.html',stats=stats,reports=reports,claims=claims,users=users,claim_threads=claim_threads,notifications=notifications)


@app.post('/admin/reports/<int:item_id>/review')
@admin_required
def review_report(item_id):
    action=request.form.get('action'); note=request.form.get('note','').strip()[:500]
    if action not in ('approved','rejected'): abort(400)
    row=get_report(item_id)
    if not row or row['report_status']!='pending': abort(409)
    db().execute('UPDATE reports SET report_status=?,reviewed_by=?,review_note=? WHERE report_id=?',(action,session['user_id'],note,item_id))
    db().execute('INSERT INTO report_status_history(report_id,changed_by,old_status,new_status,note) VALUES(?,?,?,?,?)',(item_id,session['user_id'],'pending',action,note))
    db().commit(); rebuild_structures(); flash(f'Report {action}.')
    return redirect(url_for('admin_dashboard'))


@app.post('/admin/claims/<int:claim_id>/review')
@admin_required
def review_claim(claim_id):
    action=request.form.get('action')
    if action not in ('approved','rejected'): abort(400)
    claim=db().execute('SELECT * FROM claims WHERE claim_id=?',(claim_id,)).fetchone()
    if not claim or claim['status']!='pending': abort(409)
    report=get_report(claim['report_id'])
    if action=='approved' and (not report or report['report_status']!='approved'):
        flash('This report is no longer available for ownership claims.','error')
        return redirect(url_for('admin_dashboard'))
    verification=request.form.get('verification','').strip()
    if action=='approved' and len(verification)<15:
        flash('Before approval, record how campus staff verified the claimant and arranged the handover (at least 15 characters).','error')
        return redirect(url_for('admin_dashboard')+'#claims')
    db().execute('UPDATE claims SET status=?,updated_at=CURRENT_TIMESTAMP WHERE claim_id=?',(action,claim_id))
    if action=='approved':
        db().execute("UPDATE claims SET status='rejected',updated_at=CURRENT_TIMESTAMP WHERE report_id=? AND claim_id!=? AND status='pending'",(claim['report_id'],claim_id))
        db().execute("UPDATE reports SET report_status='resolved',resolved_at=CURRENT_TIMESTAMP WHERE report_id=?",(claim['report_id'],))
        db().execute("INSERT INTO report_status_history(report_id,changed_by,old_status,new_status,note) VALUES(?,?,'approved','resolved',?)",(claim['report_id'],session['user_id'],'Ownership verified and handover recorded: '+verification[:500]))
    report_name=report['item_name'] if report else 'your item'
    outcome='approved and the item was marked returned' if action=='approved' else 'rejected'
    db().execute('INSERT INTO notifications(user_id,title,message,link) VALUES(?,?,?,?)',(claim['user_id'],'Claim reviewed',f'Your claim for {report_name} was {outcome}.',url_for('dashboard')))
    db().commit(); rebuild_structures(); flash(f'Claim {action}.' + (' Item marked as returned.' if action=='approved' else ''))
    return redirect(url_for('admin_dashboard'))


@app.post('/admin/reports/<int:item_id>/resolve')
@admin_required
def resolve_report(item_id):
    row=get_report(item_id)
    if not row or row['report_status'] not in ('approved','pending'): abort(404)
    db().execute("UPDATE reports SET report_status='resolved',resolved_at=CURRENT_TIMESTAMP,reviewed_by=? WHERE report_id=?",(session['user_id'],item_id))
    db().execute('INSERT INTO report_status_history(report_id,changed_by,old_status,new_status,note) VALUES(?,?,?,?,?)',(item_id,session['user_id'],row['report_status'],'resolved','Marked resolved by administrator'))
    db().execute("UPDATE claims SET status='rejected',updated_at=CURRENT_TIMESTAMP WHERE report_id=? AND status='pending'",(item_id,))
    db().commit(); rebuild_structures(); return redirect(url_for('admin_dashboard'))


@app.post('/undo')
@login_required
def undo_report():
    row=db().execute("SELECT * FROM reports WHERE user_id=? AND report_status='pending' ORDER BY report_id DESC LIMIT 1",(session['user_id'],)).fetchone()
    if row:
        db().execute('DELETE FROM reports WHERE report_id=?',(row['report_id'],)); db().commit()
        if row['image_path']: (UPLOAD_DIR/Path(row['image_path']).name).unlink(missing_ok=True)
        rebuild_structures()
    return redirect(url_for('dashboard'))


@app.errorhandler(400)
def bad_request(error): return render_template('error.html',code=400,message=getattr(error,'description','Invalid request.')),400
@app.errorhandler(403)
def forbidden(error): return render_template('error.html',code=403,message='You do not have permission to view this page.'),403
@app.errorhandler(404)
def not_found(error): return render_template('error.html',code=404,message='That page or report could not be found.'),404
@app.errorhandler(413)
def too_large(error): return render_template('error.html',code=413,message='The image must be smaller than 5 MB.'),413

if __name__ == '__main__':
    app.run(debug=os.environ.get('FLASK_DEBUG')=='1')
