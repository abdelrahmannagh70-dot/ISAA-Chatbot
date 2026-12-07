import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'isaa.db')

CATEGORY = 'procedures'
QUESTION = 'How can I check my attendance?'
ANSWER = 'Open the SIS: Academic Affairs, then Student Course Attendance.'
VARIANTS = [
    'Where do I see how many lectures I missed?',
    'Student absence record on the SIS',
    'How do I know my absence count?',
]
SOURCE = 'LUM student app screens (Fall 2026)'
VERIFIED = '2026-12-07'

conn = sqlite3.connect(DB_PATH)
conn.execute('PRAGMA foreign_keys = ON')

faq_id = conn.execute('SELECT COALESCE(MAX(faq_id), 0) + 1 FROM faqs').fetchone()[0]
conn.execute('INSERT INTO faqs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
             (faq_id, CATEGORY, QUESTION, ANSWER, None, None, None, SOURCE, VERIFIED))
conn.executemany('INSERT INTO question_variants (faq_id, variant_text) VALUES (?, ?)',
                 [(faq_id, v) for v in VARIANTS])
conn.commit()          # without commit() the new FAQ is lost
conn.close()
print('Added FAQ number', faq_id)