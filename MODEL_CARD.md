# Model card

Author: **Aviyansh Manchanda**

## What it is
TF-IDF (word 1-2 grams and in-word character 3-5 grams, 40000 features) with logistic regression, exported to `models/model.json` and run in plain Python. A second small model names the scam type. Rules add warning signs and link checks. Verdicts: "no warning signs found", "suspicious" (model score from 0.45), "likely scam" (from 0.7). It never says a message is safe.

**Intended use:** a second opinion for a person looking at one message. **Not for** blocking messages automatically or as proof of fraud.

"Full checker" below means any verdict other than "no warning signs found".

## Main test set (held out, no synthetic rows)
Similar messages were grouped before splitting. Mostly English. It has no real Hinglish rows. It was evaluated more than once during development, so treat it as slightly optimistic.

| Set | Messages | Scams | Precision | Recall | F1 | False alarms |
|---|---|---|---|---|---|---|
| All, model only | 7130 | 848 | 93.2% | 89.4% | 91.3% | 0.9% |
| All, full checker | 7130 | 848 | 88.7% | 95.3% | 91.9% | 1.6% |

### By source
| Set | Messages | Scams | Precision | Recall | F1 | False alarms |
|---|---|---|---|---|---|---|
| india, model only | 412 | 30 | 74.3% | 86.7% | 80.0% | 2.4% |
| india, full checker | 412 | 30 | 45.3% | 96.7% | 61.7% | 9.2% |
| uci, model only | 948 | 48 | 87.3% | 100.0% | 93.2% | 0.8% |
| uci, full checker | 948 | 48 | 76.2% | 100.0% | 86.5% | 1.7% |
| bulk, model only | 5770 | 770 | 94.6% | 88.8% | 91.6% | 0.8% |
| bulk, full checker | 5770 | 770 | 93.2% | 94.9% | 94.1% | 1.1% |

### By language
| Set | Messages | Scams | Precision | Recall | F1 | False alarms |
|---|---|---|---|---|---|---|
| en, model only | 6879 | 821 | 93.1% | 89.4% | 91.2% | 0.9% |
| en, full checker | 6879 | 821 | 88.4% | 95.1% | 91.7% | 1.7% |
| hi, model only | 251 | 27 | 96.0% | 88.9% | 92.3% | 0.4% |
| hi, full checker | 251 | 27 | 96.4% | 100.0% | 98.2% | 0.4% |

## Outside set (hand-written, never trained on)
Written by people or AI to resemble real messages. Not collected from victims.

| Set | Messages | Scams | Precision | Recall | F1 | False alarms |
|---|---|---|---|---|---|---|
| All, model only | 366 | 190 | 97.8% | 71.6% | 82.7% | 1.7% |
| All, full checker | 366 | 190 | 97.7% | 87.9% | 92.5% | 2.3% |
| en, model only | 122 | 60 | 98.0% | 81.7% | 89.1% | 1.6% |
| en, full checker | 122 | 60 | 98.3% | 95.0% | 96.6% | 1.6% |
| hi, model only | 105 | 55 | 100.0% | 50.9% | 67.5% | 0.0% |
| hi, full checker | 105 | 55 | 97.9% | 83.6% | 90.2% | 2.0% |
| hinglish, model only | 139 | 75 | 96.7% | 78.7% | 86.8% | 3.1% |
| hinglish, full checker | 139 | 75 | 97.0% | 85.3% | 90.8% | 3.1% |

## Synthetic rows held out (reported apart)
| Set | Messages | Scams | Precision | Recall | F1 | False alarms |
|---|---|---|---|---|---|---|
| Synthetic, model only | 341 | 178 | 89.1% | 91.6% | 90.3% | 12.3% |
| Synthetic, full checker | 341 | 178 | 84.1% | 97.8% | 90.4% | 20.2% |

## Weak spots
| Scam type left out of training | Messages | Recall (model only) |
|---|---|---|
| job | 13 | 15% |
| kyc | 14 | 43% |
| loan_app | 4 | 50% |
| lottery | 55 | 94% |
| otp | 8 | 0% |
| parcel_arrest | 7 | 57% |
| upi_collect | 6 | 17% |

Trained without the Indian SMS set and tested on it: recall 53%, false alarms 25%. **Expect it to do much worse on a kind of message it has not seen.**

Scam type naming: 84% right on only 37 labelled messages.

## Model comparison
[recall, false alarms, F1]. e5 is multilingual-e5-small (MIT) embeddings with logistic regression, trained on 10,000 rows only because of time limits, so the comparison is not like for like. Thresholds were chosen on development data.

| Method | CV mean F1 | Main test | Outside set | Outside Hinglish |
|---|---|---|---|---|
| tfidf | 0.951 | {'n': 7130, 'scams': 848, 'genuine': 6282, 'precision': 0.887, 'recall': 0.966, 'recall_ci95': [0.951, 0.976], 'f1': 0.925, 'false_alarm_rate': 0.017, 'false_alarm_ci95': [0.014, 0.02]} | {'n': 366, 'scams': 190, 'genuine': 176, 'precision': 0.977, 'recall': 0.889, 'recall_ci95': [0.837, 0.927], 'f1': 0.931, 'false_alarm_rate': 0.023, 'false_alarm_ci95': [0.009, 0.057]} | {'n': 139, 'scams': 75, 'genuine': 64, 'precision': 0.97, 'recall': 0.867, 'recall_ci95': [0.772, 0.926], 'f1': 0.915, 'false_alarm_rate': 0.031, 'false_alarm_ci95': [0.009, 0.107]} |
| e5 | 0.882 | {'n': 7130, 'scams': 848, 'genuine': 6282, 'precision': 0.746, 'recall': 0.864, 'recall_ci95': [0.84, 0.886], 'f1': 0.801, 'false_alarm_rate': 0.04, 'false_alarm_ci95': [0.035, 0.045]} | {'n': 366, 'scams': 190, 'genuine': 176, 'precision': 0.868, 'recall': 0.863, 'recall_ci95': [0.807, 0.905], 'f1': 0.865, 'false_alarm_rate': 0.142, 'false_alarm_ci95': [0.098, 0.201]} | {'n': 139, 'scams': 75, 'genuine': 64, 'precision': 0.914, 'recall': 0.853, 'recall_ci95': [0.756, 0.916], 'f1': 0.883, 'false_alarm_rate': 0.094, 'false_alarm_ci95': [0.044, 0.19]} |
| average of both | 0.948 | {'n': 7130, 'scams': 848, 'genuine': 6282, 'precision': 0.89, 'recall': 0.927, 'recall_ci95': [0.907, 0.943], 'f1': 0.908, 'false_alarm_rate': 0.015, 'false_alarm_ci95': [0.013, 0.019]} | {'n': 366, 'scams': 190, 'genuine': 176, 'precision': 0.924, 'recall': 0.895, 'recall_ci95': [0.843, 0.931], 'f1': 0.909, 'false_alarm_rate': 0.08, 'false_alarm_ci95': [0.048, 0.129]} | {'n': 139, 'scams': 75, 'genuine': 64, 'precision': 0.958, 'recall': 0.907, 'recall_ci95': [0.82, 0.954], 'f1': 0.932, 'false_alarm_rate': 0.047, 'false_alarm_ci95': [0.016, 0.129]} |

TF-IDF ships: it is far smaller and scored as well or better.

## Advisory search and explanations
53 questions with known passages and 16 off-topic ones, split in half. The same author wrote the questions and the passage summaries, so these are optimistic.

| Method (test half) | recall@1 | recall@3 | recall@5 |
|---|---|---|---|
| keyword | 0.846 | 0.962 | 0.962 |
| embedding | 0.923 | 0.962 | 1.0 |
| hybrid | 0.923 | 1.0 | 1.0 |

The site ships keyword search (the embedding model is too big to deploy). Off-topic refused: 8/8. Real questions wrongly refused: 1/26.

**Answer support:** the default mode quotes the passages, so each claim is its own source. The passages are summaries written for this project and have not been checked by a second person. AI answers pass a word-overlap filter, which can be fooled (for example by a missing "not"). Their accuracy has **not** been measured; run `training/eval_answers.py` and review the sheet by hand.

## Other limits
- Labels for the Indian SMS set come from a third party's hand labels, patterns and AI review. The bulk collections mix adverts with fraud, and only pattern-matched fraud counts as a scam.
- Screenshot reading has one automated test on a clean generated image. It is not measured on real screenshots.
- Scrubbing of names and numbers is rule based and can miss things.
