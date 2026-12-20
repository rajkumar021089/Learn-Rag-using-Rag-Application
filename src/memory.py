"""Local SQLite learner history; never used as factual answer evidence."""

from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3
import uuid


class Memory:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY, learner_id TEXT NOT NULL, question TEXT NOT NULL,
                    answer_json TEXT NOT NULL, status TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
                CREATE TABLE IF NOT EXISTS traces (
                    id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations(id),
                    trace_json TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
                CREATE TABLE IF NOT EXISTS weak_topics (
                    learner_id TEXT NOT NULL, topic TEXT NOT NULL, weakness INTEGER NOT NULL DEFAULT 1,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (learner_id, topic));
                CREATE TABLE IF NOT EXISTS quiz_results (
                    id TEXT PRIMARY KEY, learner_id TEXT NOT NULL, topic TEXT NOT NULL,
                    question TEXT NOT NULL, response TEXT NOT NULL, correct INTEGER NOT NULL CHECK(correct IN (0,1)),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            ''')

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.execute('PRAGMA foreign_keys=ON')
        try:
            with db:
                yield db
        finally:
            db.close()

    def save(self, learner_id, question, answer, trace, status):
        identifier = str(uuid.uuid4())
        with self.connection() as db:
            db.execute('INSERT INTO conversations(id,learner_id,question,answer_json,status) VALUES(?,?,?,?,?)',
                       (identifier, learner_id, question, json.dumps(answer), status))
            db.execute('INSERT INTO traces(id,conversation_id,trace_json) VALUES(?,?,?)',
                       (trace['trace_id'], identifier, json.dumps(trace)))
        return identifier

    def weak_topics(self, learner_id, limit=5):
        with self.connection() as db:
            return [{'topic': topic, 'weakness': weakness} for topic, weakness in db.execute(
                'SELECT topic,weakness FROM weak_topics WHERE learner_id=? AND weakness>0 ORDER BY weakness DESC,topic LIMIT ?',
                (learner_id, limit))]

    def mark_weak(self, learner_id, topic):
        with self.connection() as db:
            self._adjust(db, learner_id, topic, 1)

    @staticmethod
    def _adjust(db, learner_id, topic, change):
        db.execute('''INSERT INTO weak_topics(learner_id,topic,weakness) VALUES(?,?,?)
                   ON CONFLICT(learner_id,topic) DO UPDATE SET weakness=MAX(0,weakness+?),updated_at=CURRENT_TIMESTAMP''',
                   (learner_id, topic, max(0, change), change))

    def record_quiz(self, learner_id, topic, question, response, correct):
        if type(correct) is not bool:
            raise ValueError('Quiz correctness must be an explicitly assessed boolean')
        with self.connection() as db:
            db.execute('INSERT INTO quiz_results(id,learner_id,topic,question,response,correct) VALUES(?,?,?,?,?,?)',
                       (str(uuid.uuid4()), learner_id, topic, question, response, int(correct)))
            self._adjust(db, learner_id, topic, -1 if correct else 1)
