
import csv
import os

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import chatbot_engine as engine

os.makedirs('results', exist_ok=True)

# ------------------------------------------------------------ data
category_of = {}
for faq_id, category in engine.conn.execute('SELECT faq_id, category FROM faqs'):
    category_of[str(faq_id)] = category


def question_type(expected):
    if expected == 'fallback':
        return 'outside scope'
    if expected == 'clarify':
        return 'ambiguous'
    return category_of.get(expected, 'unknown')


rows = []
with open('test_questions.csv', encoding='utf-8') as f:
    for r in csv.DictReader(f):
        question = r['question']
        expected = r['expected'].strip()
        result, message, score = engine.find_faq(question)
        got = str(result)
        rows.append({
            'question': question,
            'expected': expected,
            'got': got,
            'correct': got == expected,
            'score': round(float(score), 3),
            'type': question_type(expected),
        })

# ---------------------------------------------------------- the 3 numbers
total = len(rows)
correct = sum(1 for r in rows if r['correct'])
answered = [r for r in rows if r['got'].isdigit()]
right_answers = [r for r in answered if r['correct']]
wrong_answers = [r for r in answered if not r['correct']]

accuracy = correct / total * 100
precision = len(right_answers) / len(answered) * 100 if answered else 0.0

print(f'Accuracy          : {correct} / {total} = {accuracy:.0f}%')
print(f'Answer precision  : {len(right_answers)} / {len(answered)} = {precision:.0f}%   (right FAQ / answers it gave)')
print(f'Wrong answers     : {len(wrong_answers)}   (it gave WRONG information)')
print()
for r in rows:
    if not r['correct']:
        print('FAIL |', r['question'], '| expected:', r['expected'], '| got:', r['got'], '| score:', r['score'])

# ---------------------------------------------------- results CSV (write a reason for every failure)
with open('results/chatbot_test_results.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['question', 'expected', 'got', 'correct', 'best_score', 'type', 'reason_if_failed'])
    for r in rows:
        writer.writerow([r['question'], r['expected'], r['got'], r['correct'], r['score'], r['type'], ''])
print('\nSaved results/chatbot_test_results.csv  (fill the last column for every failure)')

types = ['courses', 'locations', 'contacts', 'procedures', 'outside scope', 'ambiguous']

# ------------------------------------------------ chart 1: FAQs per category
categories = ['courses', 'locations', 'contacts', 'procedures']
counts = [sum(1 for c in category_of.values() if c == cat) for cat in categories]
plt.figure(figsize=(7, 4.5))
bars = plt.bar(categories, counts)
plt.bar_label(bars)
plt.ylabel('Number of FAQs')
plt.title('Is the database balanced? (aim for about 25% each)')
plt.savefig('results/chatbot_faq_categories.png', dpi=150, bbox_inches='tight')
plt.close()

# ------------------------------------------------ chart 2: accuracy per question type
shown_types, accs = [], []
for t in types:
    group = [r for r in rows if r['type'] == t]
    if group:
        shown_types.append(t)
        accs.append(sum(1 for r in group if r['correct']) / len(group) * 100)
plt.figure(figsize=(8, 4.5))
bars = plt.bar(shown_types, accs)
plt.bar_label(bars, fmt='%.0f%%')
plt.ylim(0, 110)
plt.ylabel('Correct (%)')
plt.title('Which type of question is weak? (shortest bar)')
plt.xticks(rotation=20)
plt.savefig('results/chatbot_accuracy_per_type.png', dpi=150, bbox_inches='tight')
plt.close()

# ------------------------------------------------ chart 3: best score of every test question
plt.figure(figsize=(10, 4.5))
colors = ['tab:green' if r['correct'] else 'tab:red' for r in rows]
plt.bar(range(1, total + 1), [r['score'] for r in rows], color=colors)
plt.axhline(engine.THRESHOLD, linestyle='--', color='black', label=f'THRESHOLD = {engine.THRESHOLD}')
plt.xlabel('Test question number')
plt.ylabel('Best similarity score')
plt.title('Do the scores separate the questions? (green = correct, red = wrong)')
plt.xticks(range(1, total + 1))
plt.legend()
plt.savefig('results/chatbot_scores.png', dpi=150, bbox_inches='tight')
plt.close()

# ------------------------------------------------ chart 4: outcomes heatmap (1 = answer, 2 = clarify, 0 = fallback)
code_of = {'fallback': 0, 'clarify': 2}
shown = [t for t in types if any(r['type'] == t for r in rows)]
width = max(sum(1 for r in rows if r['type'] == t) for t in shown)
grid = np.full((len(shown), width), np.nan)
for i, t in enumerate(shown):
    group = [r for r in rows if r['type'] == t]
    for j, r in enumerate(group):
        grid[i, j] = code_of.get(r['got'], 1)
plt.figure(figsize=(8, 4.5))
plt.imshow(grid, cmap='Blues', vmin=0, vmax=2, aspect='auto')
for i in range(grid.shape[0]):
    for j in range(grid.shape[1]):
        if not np.isnan(grid[i, j]):
            plt.text(j, i, int(grid[i, j]), ha='center', va='center')
plt.yticks(range(len(shown)), shown)
plt.xticks(range(width), [str(k + 1) for k in range(width)])
plt.xlabel('Question number inside its type')
plt.title('What the bot did: 1 = answer, 2 = clarify (tie), 0 = fallback')
plt.savefig('results/chatbot_outcomes_heatmap.png', dpi=150, bbox_inches='tight')
plt.close()

# ------------------------------------------------ chart 5: similarity heatmap (test question x FAQ)
faq_numbers = sorted(int(k) for k in category_of)
matrix = np.zeros((total, len(faq_numbers)))
for i, r in enumerate(rows):
    best = engine.score_faqs(r['question'])
    for j, n in enumerate(faq_numbers):
        matrix[i, j] = best.get(n, 0.0)
plt.figure(figsize=(14, 8))
plt.imshow(matrix, cmap='viridis', aspect='auto')
plt.colorbar(label='similarity')
plt.yticks(range(total), [r['question'][:45] for r in rows], fontsize=7)
plt.xticks(range(len(faq_numbers)), faq_numbers, fontsize=7)
plt.xlabel('FAQ number')
plt.title('Similarity between each test question and each FAQ (course-code filter not applied)')
plt.savefig('results/chatbot_similarity_heatmap.png', dpi=150, bbox_inches='tight')
plt.close()

print('Saved 5 charts in results/')