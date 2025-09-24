import json
import os
from datetime import datetime, timezone, timedelta
from urllib.parse import unquote
import jwt
from passlib.context import CryptContext
import uuid
from pymongo import MongoClient
import re

# Global variables
SECRET_KEY = os.environ.get("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_DAYS = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# MongoDB connection
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
client = MongoClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'absensi_karyawan')]

def cors_headers():
    return {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type, Authorization',
        'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS'
    }

def response(status_code, body):
    return {
        'statusCode': status_code,
        'headers': cors_headers(),
        'body': json.dumps(body, default=str)
    }

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user(token):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            return None
        
        user = db.users.find_one({"id": user_id})
        if user:
            if '_id' in user:
                del user['_id']
            return user
        return None
    except jwt.PyJWTError:
        return None

def prepare_for_mongo(data):
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, datetime):
                data[key] = value.isoformat()
    return data

def parse_from_mongo(item):
    if isinstance(item, dict):
        if '_id' in item:
            del item['_id']
        
        for key, value in item.items():
            if key in ['created_at', 'check_in', 'check_out', 'reset_date'] and isinstance(value, str):
                try:
                    item[key] = datetime.fromisoformat(value.replace('Z', '+00:00'))
                except:
                    pass
    return item

def handler(event, context):
    # Handle CORS preflight
    if event.get('httpMethod') == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': cors_headers(),
            'body': ''
        }
    
    try:
        path = event.get('path', '')
        method = event.get('httpMethod', 'GET')
        
        # Remove /api prefix if exists
        if path.startswith('/.netlify/functions/api'):
            path = path.replace('/.netlify/functions/api', '')
        
        body = None
        if event.get('body'):
            body = json.loads(event['body'])
        
        query_params = event.get('queryStringParameters') or {}
        headers = event.get('headers', {})
        
        # Authentication check
        user = None
        auth_header = headers.get('authorization') or headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
            user = get_current_user(token)
        
        # Routes
        if path == '/' or path == '':
            return response(200, {"message": "Hello World"})
        
        elif path == '/auth/register' and method == 'POST':
            if not body or not all(k in body for k in ['username', 'password', 'nama_lengkap']):
                return response(400, {"detail": "Missing required fields"})
            
            # Check if username exists
            existing_user = db.users.find_one({"username": body['username']})
            if existing_user:
                return response(400, {"detail": "Username sudah terdaftar"})
            
            # Create user
            user_data = {
                'id': str(uuid.uuid4()),
                'username': body['username'],
                'password_hash': get_password_hash(body['password']),
                'nama_lengkap': body['nama_lengkap'],
                'created_at': datetime.now(timezone.utc)
            }
            
            user_mongo = prepare_for_mongo(user_data.copy())
            db.users.insert_one(user_mongo)
            
            # Create token
            access_token = create_access_token(data={"sub": user_data['id']})
            user_response = {k: v for k, v in user_data.items() if k != 'password_hash'}
            
            return response(200, {
                "access_token": access_token,
                "token_type": "bearer",
                "user": user_response
            })
        
        elif path == '/auth/login' and method == 'POST':
            if not body or not all(k in body for k in ['username', 'password']):
                return response(400, {"detail": "Missing username or password"})
            
            user_doc = db.users.find_one({"username": body['username']})
            if not user_doc or not verify_password(body['password'], user_doc['password_hash']):
                return response(401, {"detail": "Username atau password salah"})
            
            user_doc = parse_from_mongo(user_doc)
            access_token = create_access_token(data={"sub": user_doc["id"]})
            user_response = {k: v for k, v in user_doc.items() if k != 'password_hash'}
            
            return response(200, {
                "access_token": access_token,
                "token_type": "bearer", 
                "user": user_response
            })
        
        elif path == '/auth/me' and method == 'GET':
            if not user:
                return response(401, {"detail": "Not authenticated"})
            
            user_response = {k: v for k, v in user.items() if k != 'password_hash'}
            return response(200, user_response)
        
        elif path == '/attendance/check-in' and method == 'POST':
            if not user:
                return response(401, {"detail": "Not authenticated"})
            
            today = datetime.now(timezone.utc).date().isoformat()
            
            # Find existing sessions
            existing_sessions = list(db.attendance.find({
                "user_id": user['id'],
                "date": today
            }))
            
            # Check active session
            active_session = None
            for session in existing_sessions:
                session = parse_from_mongo(session)
                if session.get("check_in") and not session.get("check_out"):
                    active_session = session
                    break
            
            if active_session:
                return response(400, {"detail": "Anda sudah melakukan check-in. Silakan check-out terlebih dahulu."})
            
            # Create new session
            session_number = len(existing_sessions) + 1
            if session_number > 3:
                return response(400, {"detail": "Maksimal 3 sesi absensi per hari"})
            
            attendance = {
                'id': str(uuid.uuid4()),
                'user_id': user['id'],
                'username': user['username'],
                'check_in': datetime.now(timezone.utc),
                'check_out': None,
                'date': today,
                'session_number': session_number,
                'total_minutes': 0,
                'created_at': datetime.now(timezone.utc)
            }
            
            attendance_mongo = prepare_for_mongo(attendance)
            db.attendance.insert_one(attendance_mongo)
            
            return response(200, {
                "message": f"Check-in berhasil untuk sesi {session_number}",
                "session_number": session_number
            })
        
        elif path == '/attendance/check-out' and method == 'POST':
            if not user:
                return response(401, {"detail": "Not authenticated"})
            
            today = datetime.now(timezone.utc).date().isoformat()
            
            # Find active session
            active_session = db.attendance.find_one({
                "user_id": user['id'],
                "date": today,
                "check_in": {"$exists": True, "$ne": None},
                "check_out": None
            })
            
            if not active_session:
                return response(400, {"detail": "Tidak ada sesi check-in aktif"})
            
            # Update with check-out time
            check_out_time = datetime.now(timezone.utc)
            active_session = parse_from_mongo(active_session)
            check_in_time = active_session["check_in"]
            
            if isinstance(check_in_time, str):
                check_in_time = datetime.fromisoformat(check_in_time.replace('Z', '+00:00'))
            
            total_minutes = int((check_out_time - check_in_time).total_seconds() / 60)
            
            update_data = prepare_for_mongo({
                "check_out": check_out_time,
                "total_minutes": total_minutes
            })
            
            db.attendance.update_one(
                {"id": active_session["id"]},
                {"$set": update_data}
            )
            
            return response(200, {
                "message": f"Check-out berhasil untuk sesi {active_session['session_number']}",
                "total_minutes": total_minutes,
                "session_number": active_session["session_number"]
            })
        
        elif path == '/attendance/today' and method == 'GET':
            if not user:
                return response(401, {"detail": "Not authenticated"})
            
            today = datetime.now(timezone.utc).date().isoformat()
            
            sessions = list(db.attendance.find({
                "user_id": user['id'],
                "date": today
            }).sort("session_number", 1))
            
            sessions = [parse_from_mongo(session) for session in sessions]
            
            # Calculate total minutes
            total_minutes_today = sum(session.get("total_minutes", 0) for session in sessions if session.get("total_minutes"))
            
            # Check active session
            active_session = None
            for session in sessions:
                if session.get("check_in") and not session.get("check_out"):
                    active_session = session
                    break
            
            return response(200, {
                "date": today,
                "sessions": sessions,
                "total_minutes_today": total_minutes_today,
                "active_session": active_session,
                "can_check_in": not active_session and len(sessions) < 3
            })
        
        elif path == '/attendance/recap' and method == 'GET':
            if not user:
                return response(401, {"detail": "Not authenticated"})
            
            start_date = query_params.get('start_date')
            end_date = query_params.get('end_date')
            
            # Default to current month if no dates provided
            if not start_date or not end_date:
                now = datetime.now(timezone.utc)
                start_date = now.replace(day=1).date().isoformat()
                end_date = now.date().isoformat()
            
            records = list(db.attendance.find({
                "user_id": user['id'],
                "date": {"$gte": start_date, "$lte": end_date},
                "total_minutes": {"$exists": True, "$gt": 0}
            }).sort("date", 1))
            
            records = [parse_from_mongo(record) for record in records]
            
            # Group by date
            daily_totals = {}
            total_minutes = 0
            
            for record in records:
                date = record["date"]
                minutes = record.get("total_minutes", 0)
                
                if date not in daily_totals:
                    daily_totals[date] = {"sessions": [], "total_minutes": 0}
                
                daily_totals[date]["sessions"].append(record)
                daily_totals[date]["total_minutes"] += minutes
                total_minutes += minutes
            
            # Convert to hours, minutes
            total_hours = total_minutes // 60
            remaining_minutes = total_minutes % 60
            
            return response(200, {
                "start_date": start_date,
                "end_date": end_date,
                "daily_totals": daily_totals,
                "total_minutes": total_minutes,
                "total_hours": total_hours,
                "remaining_minutes": remaining_minutes,
                "formatted_total": f"{total_hours} jam {remaining_minutes} menit"
            })
        
        else:
            return response(404, {"detail": "Endpoint not found"})
    
    except Exception as e:
        print(f"Error: {str(e)}")
        return response(500, {"detail": f"Internal server error: {str(e)}"})