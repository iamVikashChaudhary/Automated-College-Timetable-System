from collections import defaultdict
DAY={"Monday":0,"Tuesday":1,"Wednesday":2,"Thursday":3,"Friday":4,"Saturday":5}

def generate_schedule(faculty,batches,rooms,subjects,slots):
    if not all([faculty,batches,rooms,subjects,slots]):
        return {"success":False,"error":"Add faculty, batches, rooms, subjects and time slots first."}
    F={x["id"]:x for x in faculty}; B={x["id"]:x for x in batches}; T={x["id"]:x for x in slots}
    units=[]
    for s in subjects:
        if s["faculty_id"] not in F or s["batch_id"] not in B:
            return {"success":False,"error":f"Invalid faculty/batch assigned to {s['name']}."}
        units += [s for _ in range(max(1,int(s.get("sessions",1))))]
    candidates={}
    for i,s in enumerate(units):
        opts=[]; batch=B[s["batch_id"]]; fac=F[s["faculty_id"]]
        unavailable={x.strip() for x in (fac.get("unavailable") or "").split(",") if x.strip()}
        for sl in slots:
            if sl["day"] in unavailable or f'{sl["day"]} {sl["start"]}' in unavailable: continue
            for room in rooms:
                if int(room["capacity"]) < int(batch["strength"]): continue
                if s["room_type"] not in ("Any","") and room["room_type"]!=s["room_type"]: continue
                opts.append((sl["id"],room["id"]))
        if not opts: return {"success":False,"error":f"No valid room/time option for {s['name']} / {batch['name']}. Check room type, capacity and availability."}
        candidates[i]=opts
    order=sorted(range(len(units)),key=lambda i:(len(candidates[i]),-int(units[i].get("sessions",1))))
    fac_used=defaultdict(set); batch_used=defaultdict(set); room_used=defaultdict(set); assigned={}
    def backtrack(pos):
        if pos==len(order): return True
        i=order[pos]; s=units[i]
        opts=sorted(candidates[i],key=lambda x:(DAY.get(T[x[0]]["day"],9),T[x[0]]["start"]))
        for sid,rid in opts:
            sl=T[sid]; key=(sl["day"],sl["start"])
            if key in fac_used[s["faculty_id"]] or key in batch_used[s["batch_id"]] or key in room_used[rid]: continue
            assigned[i]=(s["id"],s["batch_id"],s["faculty_id"],rid,sid)
            fac_used[s["faculty_id"]].add(key); batch_used[s["batch_id"]].add(key); room_used[rid].add(key)
            if backtrack(pos+1): return True
            del assigned[i]; fac_used[s["faculty_id"]].remove(key); batch_used[s["batch_id"]].remove(key); room_used[rid].remove(key)
        return False
    if not backtrack(0):
        return {"success":False,"error":"No conflict-free timetable found. Add time slots/rooms or reduce weekly sessions."}
    return {"success":True,"assignments":[assigned[i] for i in range(len(units))]}
