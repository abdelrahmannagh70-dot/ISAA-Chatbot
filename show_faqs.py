import sqlite3

conn = sqlite3.connect('isaa.db')
for faq_id, category, question in conn.execute('SELECT faq_id, category, canonical_question FROM faqs ORDER BY faq_id'):
    print(faq_id, '|', category, '|', question)