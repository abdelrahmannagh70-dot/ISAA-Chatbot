"""
tune_threshold.py
Chooses the THRESHOLD with the DEVELOPMENT questions (dev_questions.csv). Never use the test questions here.

Run:   python tune_threshold.py
Makes: results/chatbot_threshold_dev.png
Then write the chosen value in chatbot_engine.py (THRESHOLD = ...).
"""
import csv
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import chatbot_engine

os.makedirs('results', exist_ok=True)

dev = []
with open('dev_questions.csv', encoding='utf-8') as f:
    for row in csv.DictReader(f):
        dev.append((row['question'], row['expected'].strip()))

thresholds = [round(0.05 * i, 2) for i in range(1, 13)]      # 0.05 ... 0.60
accuracies = []
for t in thresholds:
    correct = 0
    for question, expected in dev:
        result, message, score = chatbot_engine.find_faq(question, threshold=t)
        if str(result) == expected:
            correct += 1
    accuracy = correct / len(dev) * 100
    accuracies.append(accuracy)
    print(f'threshold {t:.2f}   correct {correct:2d} / {len(dev)}   accuracy {accuracy:5.1f}%')

best = max(accuracies)
runs = []
start = None
for i in range(len(thresholds)):
    if accuracies[i] >= best - 1e-9:
        if start is None:
            start = i
    else:
        if start is not None:
            runs.append((start, i - 1))
            start = None
if start is not None:
    runs.append((start, len(thresholds) - 1))
longest = max(runs, key=lambda r: r[1] - r[0])
suggested = thresholds[(longest[0] + longest[1]) // 2]
print()
print(f'Best accuracy {best:.1f}% from {thresholds[longest[0]]:.2f} to {thresholds[longest[1]]:.2f}')
print(f'Pick a value inside this range, for example THRESHOLD = {suggested}')

plt.figure(figsize=(8, 4.5))
plt.plot(thresholds, accuracies, marker='o')
plt.axvspan(thresholds[longest[0]], thresholds[longest[1]], alpha=0.15, label='flat, high part')
plt.xlabel('THRESHOLD')
plt.ylabel('Accuracy on development questions (%)')
plt.title('Choosing the threshold with development questions')
plt.ylim(0, 105)
plt.legend()
plt.savefig('results/chatbot_threshold_dev.png', dpi=150, bbox_inches='tight')
plt.close()
print('Saved results/chatbot_threshold_dev.png')