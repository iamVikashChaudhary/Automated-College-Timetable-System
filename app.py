from flask import Flask, render_template, request, jsonify, Response
import sqlite3, os, csv, io
from scheduler import generate_schedule

ROOT=os.path.dirname(os.path.abspath(__file__))
DB=os.path.join(ROOT,"data","campusflow.db")
app=Flask(__name__)

def conn():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS faculty(id INTEGER PRIMARY KEY, name TEXT, department TEXT, email TEXT, unavailable TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS batches(id INTEGER PRIMARY KEY, name TEXT, course TEXT, semester TEXT, strength INTEGER);
        CREATE TABLE IF NOT EXISTS rooms(id INTEGER PRIMARY KEY, name TEXT, room_type TEXT, capacity INTEGER, resources TEXT);
        CREATE TABLE IF NOT EXISTS subjects(id INTEGER PRIMARY KEY, name TEXT, code TEXT, faculty_id INTEGER, batch_id INTEGER, sessions INTEGER, room_type TEXT);
        CREATE TABLE IF NOT EXISTS slots(id INTEGER PRIMARY KEY, day TEXT, start TEXT, end TEXT);
        CREATE TABLE IF NOT EXISTS schedule(id INTEGER PRIMARY KEY, subject_id INTEGER, batch_id INTEGER, faculty_id INTEGER, room_id INTEGER, slot_id INTEGER);
        """)
        if c.execute("SELECT COUNT(*) FROM faculty").fetchone()[0]==0:
            c.executemany("INSERT INTO faculty(name,department,email,unavailable) VALUES(?,?,?,?)",[
                ("Aarav Sharma","CSE","aarav@college.edu",""),("Meera Joshi","CSE","meera@college.edu",""),
                ("Kabir Singh","Mathematics","kabir@college.edu",""),("Isha Verma","CSE","isha@college.edu","")])
            c.executemany("INSERT INTO batches(name,course,semester,strength) VALUES(?,?,?,?)",[
                ("CSE-3A","B.Tech CSE","3",42),("CSE-3B","B.Tech CSE","3",38)])
            c.executemany("INSERT INTO rooms(name,room_type,capacity,resources) VALUES(?,?,?,?)",[
                ("A-201","Classroom",60,"Projector, Whiteboard"),("A-202","Classroom",45,"Projector"),
                ("LAB-1","Computer Lab",45,"Computers, Projector"),("LAB-2","Computer Lab",55,"Computers")])
            c.executemany("INSERT INTO slots(day,start,end) VALUES(?,?,?)",[
                (d,s,e) for d in ["Monday","Tuesday","Wednesday","Thursday","Friday"]
                for s,e in [("09:00","10:00"),("10:00","11:00"),("11:15","12:15"),("12:15","13:15"),("14:00","15:00"),("15:00","16:00")]])
            f=[r[0] for r in c.execute("SELECT id FROM faculty ORDER BY id")]
            b=[r[0] for r in c.execute("SELECT id FROM batches ORDER BY id")]
            c.executemany("INSERT INTO subjects(name,code,faculty_id,batch_id,sessions,room_type) VALUES(?,?,?,?,?,?)",[
                ("Data Structures","CS301",f[0],b[0],3,"Classroom"),("Database Systems","CS302",f[1],b[0],3,"Classroom"),
                ("Discrete Mathematics","MA301",f[2],b[0],3,"Classroom"),("Python Lab","CS303L",f[3],b[0],2,"Computer Lab"),
                ("Data Structures","CS301",f[0],b[1],3,"Classroom"),("Database Systems","CS302",f[1],b[1],3,"Classroom"),
                ("Discrete Mathematics","MA301",f[2],b[1],3,"Classroom")])

def allrows(q,args=()):
    with conn() as c: return [dict(x) for x in c.execute(q,args).fetchall()]

@app.get("/")
def home(): return render_template("index.html")

@app.get("/api/data")
def data():
    d={}
    for t in ["faculty","batches","rooms","subjects","slots"]: d[t]=allrows(f"SELECT * FROM {t} ORDER BY id")
    d["subjects"]=allrows("""SELECT s.*,f.name faculty_name,b.name batch_name FROM subjects s
        LEFT JOIN faculty f ON f.id=s.faculty_id LEFT JOIN batches b ON b.id=s.batch_id ORDER BY s.id""")
    d["schedule"]=allrows("""SELECT x.id,x.subject_id,x.batch_id,x.faculty_id,x.room_id,x.slot_id,
        s.name subject,s.code,b.name batch,f.name faculty,r.name room,t.day,t.start,t.end
        FROM schedule x JOIN subjects s ON s.id=x.subject_id JOIN batches b ON b.id=x.batch_id
        JOIN faculty f ON f.id=x.faculty_id JOIN rooms r ON r.id=x.room_id JOIN slots t ON t.id=x.slot_id
        ORDER BY t.day,t.start""")
    d["stats"]={k:len(d[k]) for k in ["faculty","batches","rooms","subjects","schedule"]}
    return jsonify(d)

FIELDS={
 "faculty":["name","department","email","unavailable"],
 "batches":["name","course","semester","strength"],
 "rooms":["name","room_type","capacity","resources"],
 "subjects":["name","code","faculty_id","batch_id","sessions","room_type"],
 "slots":["day","start","end"]
}
@app.post("/api/<kind>")
def add(kind):
    if kind not in FIELDS: return jsonify(error="Unknown section"),400
    p=request.get_json(force=True); keys=FIELDS[kind]
    vals=[p.get(k,"") for k in keys]
    if not vals[0]: return jsonify(error="Please enter the required name/day."),400
    with conn() as c:
        c.execute(f"INSERT INTO {kind}({','.join(keys)}) VALUES({','.join('?' for _ in keys)})",vals)
    return jsonify(message="Record added successfully.")

@app.delete("/api/<kind>/<int:rid>")
def delete(kind,rid):
    if kind not in FIELDS: return jsonify(error="Unknown section"),400
    with conn() as c:
        try: c.execute(f"DELETE FROM {kind} WHERE id=?",(rid,))
        except sqlite3.IntegrityError: return jsonify(error="Record is linked to another item; remove linked records first."),409
    return jsonify(message="Deleted.")

@app.post("/api/generate")
def generate():
    with conn() as c:
        data={t:[dict(r) for r in c.execute(f"SELECT * FROM {t}").fetchall()] for t in ["faculty","batches","rooms","subjects","slots"]}
        result=generate_schedule(**data)
        if not result["success"]: return jsonify(error=result["error"]),422
        c.execute("DELETE FROM schedule")
        c.executemany("INSERT INTO schedule(subject_id,batch_id,faculty_id,room_id,slot_id) VALUES(?,?,?,?,?)",result["assignments"])
    return jsonify(message=f"Generated {len(result['assignments'])} class sessions with no overlapping faculty, batch or room.")

@app.post("/api/edit")
def edit():
    p=request.get_json(force=True)
    with conn() as c:
        old=c.execute("SELECT * FROM schedule WHERE id=?",(p["id"],)).fetchone()
        if not old: return jsonify(error="Schedule entry not found."),404
        c.execute("UPDATE schedule SET slot_id=?,room_id=? WHERE id=?",(p["slot_id"],p["room_id"],p["id"]))
        items=[dict(r) for r in c.execute("""SELECT x.*,t.day,t.start FROM schedule x JOIN slots t ON t.id=x.slot_id""")]
        for i,a in enumerate(items):
            for b in items[i+1:]:
                if (a["day"],a["start"])==(b["day"],b["start"]) and (
                    a["faculty_id"]==b["faculty_id"] or a["batch_id"]==b["batch_id"] or a["room_id"]==b["room_id"]):
                    c.execute("UPDATE schedule SET slot_id=?,room_id=? WHERE id=?",(old["slot_id"],old["room_id"],p["id"]))
                    return jsonify(error="Conflict detected. The change was reverted."),409
    return jsonify(message="Timetable updated.")

@app.get("/api/export.csv")
def export():
    data=allrows("""SELECT t.day,t.start,t.end,b.name batch,s.code,s.name subject,f.name faculty,r.name room
    FROM schedule x JOIN slots t ON t.id=x.slot_id JOIN batches b ON b.id=x.batch_id
    JOIN subjects s ON s.id=x.subject_id JOIN faculty f ON f.id=x.faculty_id JOIN rooms r ON r.id=x.room_id
    ORDER BY t.day,t.start""")
    out=io.StringIO()
    if data:
        w=csv.DictWriter(out,fieldnames=data[0].keys()); w.writeheader(); w.writerows(data)
    return Response(out.getvalue(),mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=college_timetable.csv"})

if __name__=="__main__":
    init(); app.run(debug=True,host="127.0.0.1",port=5000)
