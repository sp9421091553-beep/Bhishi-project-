from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import date, timedelta
app = Flask(__name__)
START_DATE = date(2026, 8, 27)
INTEREST_RATE = 2.0
def get_db():
    conn = sqlite3.connect('bhishi.db')
    conn.row_factory = sqlite3.Row
    return conn
def init_db():
    db = get_db()
    db.execute("CREATE TABLE IF NOT EXISTS members (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, mobile TEXT UNIQUE, bhishi_amount INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS collection (id INTEGER PRIMARY KEY AUTOINCREMENT, member_id INTEGER, week_no INTEGER, status TEXT DEFAULT 'Paid', amount INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS loans (id INTEGER PRIMARY KEY AUTOINCREMENT, member_id INTEGER, loan_amount INTEGER, taken_week INTEGER, interest_paid REAL DEFAULT 0, status TEXT DEFAULT 'Active')")
    db.commit()
def get_total_weeks():
    return (date.today() - START_DATE).days // 7 + 1
def get_week_dates(w):
    s = START_DATE + timedelta(weeks=w-1)
    return s, s + timedelta(days=6)
@app.route('/')
def home():
    init_db()
    total_weeks = get_total_weeks()
    ws, we = get_week_dates(total_weeks)
    db = get_db()
    members = db.execute("SELECT * FROM members").fetchall()
    data=[]; total_collected=0; total_pending=0; total_loan=0; total_interest_pending=0; total_profit=0
    for m in members:
        paid_weeks = db.execute("SELECT COUNT(*) FROM collection WHERE member_id=? AND status='Paid'", (m['id'],)).fetchone()[0]
        pending_weeks = total_weeks - paid_weeks
        pending_bhishi = pending_weeks * m['bhishi_amount']
        paid_amt = paid_weeks * m['bhishi_amount']
        total_collected += paid_amt
        loan = db.execute("SELECT * FROM loans WHERE member_id=? AND status='Active'", (m['id'],)).fetchone()
        loan_amt = loan['loan_amount'] if loan else 0
        interest_pending=0
        if loan:
            months = (total_weeks - loan['taken_week']) / 4.33
            total_interest = loan_amt * (INTEREST_RATE/100) * months
            interest_pending = max(0, round(total_interest - loan['interest_paid']))
            total_loan += loan_amt; total_profit += loan['interest_paid']
        total_p = pending_bhishi + interest_pending
        total_pending += total_p; total_interest_pending += interest_pending
        settlement = paid_amt - loan_amt - interest_pending
        data.append({'id':m['id'],'name':m['name'],'mobile':m['mobile'],'amount':m['bhishi_amount'],'paid_weeks':paid_weeks,'pending_weeks':pending_weeks,'pending_bhishi':pending_bhishi,'loan_amt':loan_amt,'interest_pending':interest_pending,'total_pending':total_p,'settlement':settlement})
    return render_template('index.html', data=data, total_weeks=total_weeks, ws=ws, we=we, total_collected=total_collected, total_pending=total_pending, total_loan=total_loan, total_interest_pending=total_interest_pending, total_profit=round(total_profit), members_count=len(members))
@app.route('/add_member', methods=['POST'])
def add_member():
    db=get_db(); db.execute("INSERT INTO members (name, mobile, bhishi_amount) VALUES (?,?,?)",(request.form['name'],request.form['mobile'],request.form['bhishi_amount'])); db.commit(); return redirect('/')
@app.route('/pay/<int:mid>')
def pay(mid):
    total_weeks=get_total_weeks(); db=get_db(); m=db.execute("SELECT * FROM members WHERE id=?", (mid,)).fetchone()
    paid=db.execute("SELECT COUNT(*) FROM collection WHERE member_id=?", (mid,)).fetchone()[0]
    nxt=paid+1
    if nxt<=total_weeks:
        db.execute("INSERT INTO collection (member_id, week_no, amount) VALUES (?,?,?)",(mid,nxt,m['bhishi_amount'])); db.commit()
    return redirect('/')
@app.route('/add_loan', methods=['POST'])
def add_loan():
    db=get_db(); db.execute("INSERT INTO loans (member_id, loan_amount, taken_week) VALUES (?,?,?)",(request.form['member_id'],request.form['loan_amount'],get_total_weeks())); db.commit(); return redirect('/')
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
