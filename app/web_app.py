from flask import Flask, render_template, request, redirect, url_for, flash, send_file, jsonify
import sqlite3, os, csv, io
from datetime import datetime
from openpyxl import load_workbook, Workbook
from werkzeug.utils import secure_filename
import cv2, numpy as np

app = Flask(__name__)
app.secret_key = 'smart-attendance-ai-local'
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR,'database','attendance.db')
UPLOAD_FOLDER = os.path.join(BASE_DIR,'uploads')
FACES_FOLDER = os.path.join(BASE_DIR,'students','faces')
MODEL_FOLDER = os.path.join(BASE_DIR,'ai','models')
MODEL_PATH = os.path.join(MODEL_FOLDER,'face_model.yml')
os.makedirs(UPLOAD_FOLDER,exist_ok=True); os.makedirs(FACES_FOLDER,exist_ok=True); os.makedirs(MODEL_FOLDER,exist_ok=True)

def db():
    c=sqlite3.connect(DB_PATH); c.row_factory=sqlite3.Row; return c

def normalize_id(v):
    if v is None:return ''
    s=str(v).strip()
    if s.endswith('.0'):
        try:return str(int(float(s)))
        except:pass
    return s

def init_db():
    c=db()
    c.execute('''CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY AUTOINCREMENT,student_id TEXT UNIQUE NOT NULL,full_name TEXT NOT NULL,department TEXT,specialization TEXT,stage TEXT,classroom TEXT,image_path TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS attendance(id INTEGER PRIMARY KEY AUTOINCREMENT,student_id TEXT NOT NULL,lecture_name TEXT,classroom TEXT,date TEXT,first_seen TEXT,last_seen TEXT,status TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS classrooms(id INTEGER PRIMARY KEY AUTOINCREMENT,classroom_name TEXT UNIQUE NOT NULL,camera_ip TEXT,camera_url TEXT,active INTEGER DEFAULT 1)''')
    cols={r[1] for r in c.execute('PRAGMA table_info(classrooms)')}
    if 'camera_url' not in cols:c.execute('ALTER TABLE classrooms ADD COLUMN camera_url TEXT')
    if 'active' not in cols:c.execute('ALTER TABLE classrooms ADD COLUMN active INTEGER DEFAULT 1')
    c.execute('''CREATE TABLE IF NOT EXISTS lectures(id INTEGER PRIMARY KEY AUTOINCREMENT,lecture_name TEXT NOT NULL,classroom TEXT NOT NULL,department TEXT,specialization TEXT,stage TEXT,start_time TEXT,end_time TEXT,active INTEGER DEFAULT 1)''')
    for i in range(1,6): c.execute('INSERT OR IGNORE INTO classrooms(classroom_name) VALUES(?)',(f'Classroom {i}',))
    c.commit(); c.close()
init_db()

CASCADE_PATH=os.path.join(cv2.data.haarcascades,'haarcascade_frontalface_default.xml')
if not os.path.exists(CASCADE_PATH):
    CASCADE_PATH=os.path.join(MODEL_FOLDER,'haarcascade_frontalface_default.xml')
face_cascade=cv2.CascadeClassifier(CASCADE_PATH)

def train_model():
    if not hasattr(cv2,'face'): return False,0,0
    faces=[]; labels=[]
    for sid in os.listdir(FACES_FOLDER):
        folder=os.path.join(FACES_FOLDER,sid)
        if not os.path.isdir(folder):continue
        try: label=int(normalize_id(sid))
        except: continue
        for fn in os.listdir(folder):
            if not fn.lower().endswith(('.jpg','.jpeg','.png')):continue
            im=cv2.imread(os.path.join(folder,fn),cv2.IMREAD_GRAYSCALE)
            if im is not None: faces.append(cv2.resize(im,(200,200))); labels.append(label)
    if not faces:return False,0,0
    r=cv2.face.LBPHFaceRecognizer_create(); r.train(faces,np.array(labels,dtype=np.int32)); r.write(MODEL_PATH)
    return True,len(set(labels)),len(faces)

def nav_students(c): return c.execute('SELECT * FROM students ORDER BY student_id').fetchall()

@app.route('/')
def dashboard():
    c=db(); today=datetime.now().strftime('%Y-%m-%d')
    total=c.execute('SELECT COUNT(*) n FROM students').fetchone()['n']
    present=c.execute('SELECT COUNT(DISTINCT student_id) n FROM attendance WHERE date=?',(today,)).fetchone()['n']
    rooms=c.execute('SELECT COUNT(*) n FROM classrooms WHERE active=1').fetchone()['n']
    rows=c.execute('''SELECT a.*,s.full_name FROM attendance a LEFT JOIN students s ON a.student_id=s.student_id WHERE a.date=? ORDER BY a.first_seen DESC''',(today,)).fetchall()
    c.close(); return render_template('dashboard.html',total_students=total,present_today=present,absent_today=max(total-present,0),total_classrooms=rooms,attendance=rows,today=today)

@app.route('/students')
def students():
    c=db(); rows=nav_students(c); c.close(); return render_template('students.html',students=rows)

@app.post('/students/add')
def add_student():
    vals=[normalize_id(request.form.get('student_id')),request.form.get('full_name','').strip(),request.form.get('department','').strip(),request.form.get('specialization','').strip(),request.form.get('stage','').strip(),request.form.get('classroom','').strip()]
    if not vals[0] or not vals[1]: flash('Student ID and Full Name are required.','error'); return redirect(url_for('students'))
    c=db()
    try:c.execute('INSERT INTO students(student_id,full_name,department,specialization,stage,classroom) VALUES(?,?,?,?,?,?)',vals);c.commit();flash('Student added successfully.','success')
    except sqlite3.IntegrityError:flash('Student ID already exists.','error')
    c.close();return redirect(url_for('students'))

@app.post('/students/import')
def import_students():
    f=request.files.get('excel_file')
    if not f or not f.filename.lower().endswith('.xlsx'):flash('Select a valid .xlsx file.','error');return redirect(url_for('students'))
    p=os.path.join(UPLOAD_FOLDER,'students_import.xlsx');f.save(p); sh=load_workbook(p,data_only=True).active
    headers=[str(x.value or '').strip().lower() for x in sh[1]]; req=['student id','full name','department','specialization','stage','classroom']
    if any(x not in headers for x in req):flash('Excel columns must be: '+', '.join(req),'error');return redirect(url_for('students'))
    idx={x:headers.index(x) for x in req}; c=db(); added=dup=skip=0
    for row in sh.iter_rows(min_row=2,values_only=True):
        sid=normalize_id(row[idx['student id']]); name=str(row[idx['full name']] or '').strip()
        if not sid and not name:continue
        if not sid or not name:skip+=1;continue
        vals=[sid,name]+[str(row[idx[x]] or '').strip() for x in req[2:]]
        try:c.execute('INSERT INTO students(student_id,full_name,department,specialization,stage,classroom) VALUES(?,?,?,?,?,?)',vals);added+=1
        except sqlite3.IntegrityError:dup+=1
    c.commit();c.close();flash(f'Import complete — Added: {added}, Duplicates: {dup}, Skipped: {skip}.','success');return redirect(url_for('students'))

@app.post('/students/upload-faces')
def upload_faces():
    files=request.files.getlist('face_photos'); c=db(); ok=unknown=noface=multi=invalid=0
    ids={normalize_id(r['student_id']):r for r in c.execute('SELECT student_id,full_name FROM students')}
    for f in files:
        if not f.filename:continue
        fn=secure_filename(f.filename); ext=os.path.splitext(fn)[1].lower(); sid=normalize_id(os.path.splitext(fn)[0])
        if ext not in ('.jpg','.jpeg','.png'):invalid+=1;continue
        if sid not in ids:unknown+=1;continue
        p=os.path.join(UPLOAD_FOLDER,'temp_'+sid+ext);f.save(p); im=cv2.imread(p)
        if im is None:invalid+=1;continue
        gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY); faces=face_cascade.detectMultiScale(gray,1.1,5,minSize=(60,60))
        if len(faces)==0:noface+=1;continue
        if len(faces)>1:multi+=1;continue
        x,y,w,h=faces[0]; face=cv2.resize(gray[y:y+h,x:x+w],(200,200)); folder=os.path.join(FACES_FOLDER,sid);os.makedirs(folder,exist_ok=True)
        n=len([x for x in os.listdir(folder) if x.lower().endswith(('.jpg','.jpeg','.png'))])+1; fp=os.path.join(folder,f'{n}.jpg');cv2.imwrite(fp,face)
        c.execute('UPDATE students SET image_path=? WHERE student_id=?',(fp,ids[sid]['student_id']));ok+=1
    c.commit();c.close(); trained,sc,ic=train_model();flash(f'Faces — Success: {ok}, Unknown IDs: {unknown}, No face: {noface}, Multiple: {multi}, Invalid: {invalid}. Model: {sc} students / {ic} images.','success');return redirect(url_for('students'))

@app.post('/students/delete/<student_id>')
def delete_student(student_id):
    c=db();c.execute('DELETE FROM students WHERE student_id=?',(student_id,));c.commit();c.close();flash('Student deleted from database. Face images were kept for safety.','success');return redirect(url_for('students'))

@app.route('/classrooms')
def classrooms():
    c=db();rows=c.execute('SELECT * FROM classrooms ORDER BY id').fetchall();c.close();return render_template('classrooms.html',classrooms=rows)
@app.post('/classrooms/save')
def save_classroom():
    c=db(); cid=request.form.get('id'); name=request.form.get('classroom_name','').strip(); ip=request.form.get('camera_ip','').strip(); url=request.form.get('camera_url','').strip()
    if cid:c.execute('UPDATE classrooms SET classroom_name=?,camera_ip=?,camera_url=? WHERE id=?',(name,ip,url,cid))
    else:c.execute('INSERT INTO classrooms(classroom_name,camera_ip,camera_url) VALUES(?,?,?)',(name,ip,url))
    c.commit();c.close();flash('Classroom saved.','success');return redirect(url_for('classrooms'))

@app.route('/lectures')
def lectures():
    c=db();rows=c.execute('SELECT * FROM lectures ORDER BY id DESC').fetchall();rooms=c.execute('SELECT classroom_name FROM classrooms ORDER BY id').fetchall();c.close();return render_template('lectures.html',lectures=rows,classrooms=rooms)
@app.post('/lectures/add')
def add_lecture():
    fields=['lecture_name','classroom','department','specialization','stage','start_time','end_time']; vals=[request.form.get(x,'').strip() for x in fields]
    c=db();c.execute('INSERT INTO lectures(lecture_name,classroom,department,specialization,stage,start_time,end_time) VALUES(?,?,?,?,?,?,?)',vals);c.commit();c.close();flash('Lecture added.','success');return redirect(url_for('lectures'))
@app.post('/lectures/delete/<int:lecture_id>')
def delete_lecture(lecture_id):
    c=db();c.execute('DELETE FROM lectures WHERE id=?',(lecture_id,));c.commit();c.close();return redirect(url_for('lectures'))

@app.route('/live')
def live():
    c=db(); lectures=c.execute('SELECT * FROM lectures WHERE active=1 ORDER BY id DESC').fetchall(); recent=c.execute('''SELECT a.*,s.full_name FROM attendance a LEFT JOIN students s ON a.student_id=s.student_id ORDER BY a.id DESC LIMIT 30''').fetchall();c.close();return render_template('live.html',lectures=lectures,recent=recent)
@app.route('/api/live')
def api_live():
    c=db(); rows=c.execute('''SELECT a.*,s.full_name FROM attendance a LEFT JOIN students s ON a.student_id=s.student_id ORDER BY a.id DESC LIMIT 30''').fetchall();c.close();return jsonify([dict(r) for r in rows])

@app.route('/reports')
def reports():
    date=request.args.get('date',datetime.now().strftime('%Y-%m-%d')); lecture=request.args.get('lecture','')
    c=db(); sql='''SELECT a.*,s.full_name,s.department,s.specialization FROM attendance a LEFT JOIN students s ON a.student_id=s.student_id WHERE a.date=?'''; params=[date]
    if lecture:sql+=' AND a.lecture_name=?';params.append(lecture)
    sql+=' ORDER BY a.first_seen';rows=c.execute(sql,params).fetchall();lectures=c.execute('SELECT DISTINCT lecture_name FROM attendance WHERE lecture_name IS NOT NULL ORDER BY lecture_name').fetchall();c.close();return render_template('reports.html',rows=rows,date=date,lecture=lecture,lectures=lectures)
@app.route('/reports/export')
def export_report():
    date=request.args.get('date',datetime.now().strftime('%Y-%m-%d')); lecture=request.args.get('lecture',''); c=db(); sql='''SELECT a.student_id,s.full_name,s.department,s.specialization,a.lecture_name,a.classroom,a.date,a.first_seen,a.last_seen,a.status FROM attendance a LEFT JOIN students s ON a.student_id=s.student_id WHERE a.date=?''';params=[date]
    if lecture:sql+=' AND a.lecture_name=?';params.append(lecture)
    rows=c.execute(sql,params).fetchall();c.close(); wb=Workbook();ws=wb.active;ws.title='Attendance';ws.append(['Student ID','Full Name','Department','Specialization','Lecture','Classroom','Date','First Seen','Last Seen','Status'])
    for r in rows:ws.append(list(r)); bio=io.BytesIO();wb.save(bio);bio.seek(0);return send_file(bio,as_attachment=True,download_name=f'attendance_{date}.xlsx',mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

if __name__=='__main__':
    print('Smart Attendance AI: http://127.0.0.1:5000')
    app.run(host='127.0.0.1',port=5000,debug=True)
