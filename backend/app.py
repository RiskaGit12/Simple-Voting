from flask import Flask, jsonify, request
from flask_cors import CORS
from pymongo import MongoClient
from datetime import datetime
import os

app = Flask(__name__)
CORS(app)

# MongoDB connection
MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongodb:27017/votingdb")
client = MongoClient(MONGO_URI)
db = client.votingdb

@app.route('/')
def index():
    return jsonify({
        "message": "Sistem Voting API", 
        "status": "berjalan",
        "versi": "1.0.0"
    })

@app.route('/health')
def health():
    return jsonify({
        "status": "sehat",
        "waktu": datetime.now().isoformat(),
        "database": "terhubung" if client.admin.command('ping') else "terputus"
    })

@app.route('/polls', methods=['GET'])
def get_polls():
    try:
        polls = list(db.polls.find({}, {'_id': 1, 'title': 1, 'description': 1, 'options': 1, 'createdAt': 1}))
        for poll in polls:
            poll['_id'] = str(poll['_id'])
        return jsonify(polls)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/polls/<poll_id>', methods=['GET'])
def get_poll(poll_id):
    try:
        poll = db.polls.find_one({"_id": poll_id})
        if poll:
            poll['_id'] = str(poll['_id'])
            return jsonify(poll)
        return jsonify({"error": "Polling tidak ditemukan"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/polls', methods=['POST'])
def create_poll():
    try:
        data = request.json
        
        # Validasi
        if not data.get('title'):
            return jsonify({"error": "Judul polling diperlukan"}), 400
        
        if not data.get('options') or len(data.get('options', [])) < 2:
            return jsonify({"error": "Minimal 2 pilihan diperlukan"}), 400
        
        poll = {
            "_id": data.get("id", f"poll_{datetime.now().timestamp()}"),
            "title": data.get("title"),
            "description": data.get("description", ""),
            "options": [{"id": i+1, "name": opt, "votes": 0} for i, opt in enumerate(data.get("options", []))],
            "createdAt": datetime.now().isoformat(),
            "totalVotes": 0
        }
        
        # Cek jika ID sudah ada
        if db.polls.find_one({"_id": poll["_id"]}):
            return jsonify({"error": "ID polling sudah ada"}), 400
        
        result = db.polls.insert_one(poll)
        return jsonify({"message": "Polling berhasil dibuat", "id": poll["_id"]}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/polls/<poll_id>/vote', methods=['POST'])
def vote(poll_id):
    try:
        data = request.json
        option_id = data.get('option_id')
        
        if not option_id:
            return jsonify({"error": "ID pilihan diperlukan"}), 400
        
        # Cek jika poll ada
        poll = db.polls.find_one({"_id": poll_id})
        if not poll:
            return jsonify({"error": "Polling tidak ditemukan"}), 404
        
        # Cek jika option valid
        valid_options = [str(opt['id']) for opt in poll['options']]
        if str(option_id) not in valid_options:
            return jsonify({"error": "Pilihan tidak valid"}), 400
        
        # Update vote count
        db.polls.update_one(
            {"_id": poll_id, "options.id": int(option_id)},
            {"$inc": {"options.$.votes": 1, "totalVotes": 1}}
        )
        
        # Record vote
        db.votes.insert_one({
            "poll_id": poll_id,
            "option_id": int(option_id),
            "voted_at": datetime.now().isoformat(),
            "user_ip": request.remote_addr
        })
        
        return jsonify({"message": "Suara berhasil direkam"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/polls/<poll_id>/results', methods=['GET'])
def get_results(poll_id):
    try:
        poll = db.polls.find_one({"_id": poll_id})
        if not poll:
            return jsonify({"error": "Polling tidak ditemukan"}), 404
        
        total_votes = poll.get('totalVotes', sum(opt['votes'] for opt in poll['options']))
        
        results = {
            "poll_id": poll_id,
            "title": poll['title'],
            "description": poll.get('description', ''),
            "total_votes": total_votes,
            "options": []
        }
        
        for option in poll['options']:
            percentage = (option['votes'] / total_votes * 100) if total_votes > 0 else 0
            results['options'].append({
                "id": option['id'],
                "name": option['name'],
                "votes": option['votes'],
                "percentage": round(percentage, 1)
            })
        
        return jsonify(results)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/polls/<poll_id>', methods=['DELETE'])
def delete_poll(poll_id):
    try:
        # Cek jika poll ada
        poll = db.polls.find_one({"_id": poll_id})
        if not poll:
            return jsonify({"error": "Polling tidak ditemukan"}), 404
        
        # Hapus polling dan semua votenya
        result = db.polls.delete_one({"_id": poll_id})
        db.votes.delete_many({"poll_id": poll_id})
        
        if result.deleted_count == 1:
            return jsonify({
                "message": f"Polling '{poll['title']}' berhasil dihapus",
                "deleted_poll": poll['title'],
                "deleted_votes": db.votes.count_documents({"poll_id": poll_id})
            })
        else:
            return jsonify({"error": "Gagal menghapus polling"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/stats', methods=['GET'])
def get_stats():
    try:
        total_polls = db.polls.count_documents({})
        total_votes = db.votes.count_documents({})
        
        # Polling terpopuler
        polls = list(db.polls.find())
        most_voted = None
        max_votes = 0
        
        for poll in polls:
            poll_votes = poll.get('totalVotes', sum(opt['votes'] for opt in poll['options']))
            if poll_votes > max_votes:
                max_votes = poll_votes
                most_voted = poll['title']
        
        # Suara hari ini
        today = datetime.now().date()
        votes_today = db.votes.count_documents({
            "voted_at": {"$gte": today.isoformat() + "T00:00:00"}
        })
        
        return jsonify({
            "total_polls": total_polls,
            "total_votes": total_votes,
            "votes_today": votes_today,
            "most_voted_poll": most_voted,
            "most_votes_count": max_votes
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)