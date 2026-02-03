db = db.getSiblingDB('votingdb');

db.createCollection('polls');
db.createCollection('votes');

// Insert sample polls
db.polls.insertMany([
  {
    _id: "president2024",
    title: "Pemilihan Presiden 2024",
    description: "Pilih calon presiden favorit Anda",
    options: [
      { id: 1, name: "Kandidat A", votes: 45 },
      { id: 2, name: "Kandidat B", votes: 35 },
      { id: 3, name: "Kandidat C", votes: 20 }
    ],
    createdAt: new Date()
  },
  {
    _id: "best_programming",
    title: "Bahasa Pemrograman Terbaik 2024",
    description: "Vote untuk bahasa pemrograman favorit Anda",
    options: [
      { id: 1, name: "Python", votes: 60 },
      { id: 2, name: "JavaScript", votes: 50 },
      { id: 3, name: "Java", votes: 30 },
      { id: 4, name: "Go", votes: 25 }
    ],
    createdAt: new Date()
  }
]);

print("✅ Database votingdb initialized with sample data!");