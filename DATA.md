# Data

Fetched 2026-12-25. `training/build_pool.py` clones the sources into `data/raw/` (not committed, not in the zip), labels, scrubs, de-duplicates and groups them.

## Message sources
| Source key | From (GitHub) | Licence stated | Language | Use |
|---|---|---|---|---|
| india | junioralive/india-spam-sms-classification, AradhayVij/ScamShield | MIT | mainly English | train, test |
| uci | UCI SMS Spam Collection, copy in raghavjangid72309-svg/scamshield-ai | CC BY 4.0 (UCI) | English | train, test |
| ridham_synth | Ridham115 synthetic Indian scam SMS, copy in the same repo | CC BY 4.0 | mixed, **synthetic** | train only, held-out rows reported apart |
| super_sms | smspamresearch/spstudy | **none** | multilingual | train, test |
| vinit | vinit9638/SMS-scam-detection-dataset | **none** | multilingual | train, test |
| iiitd_2011 | princebari/-SMS-Spam-Classification-on-Indian-Dataset-... | **none** | English, Hindi | train, test |
| kodigant_hand | kodigantnikhil702-cmd/scamshield-india- | MIT | mixed | outside test only |
| kavach_hand, raghav_hand, khushii_hand | 45luckyy/kavach, raghavjangid72309-svg/scamshield-ai, khushiipatidar/scam-message-detector | **none** | mixed | outside test only |
| own_synth | `data/synthetic/synthetic_train.csv`, written by an AI assistant | MIT (project) | English, Hinglish, Hindi | train only |
| own_hand | `data/synthetic/synthetic_challenge.csv`, same | MIT (project) | mixed | outside test only |

**Licences:** sources marked "none" give no permission to reuse. They are used here for study only and their text is not redistributed, but `models/model.json` was trained on them. Get permission or retrain without them before any commercial use. UCI and Ridham115 came from third-party copies, not the original hosts.

## Counts
| Source | Loaded | Kept after de-duplication | Scams |
|---|---|---|---|
| india | 4251 | 2062 | 152 |
| uci | 4738 | 4735 | 238 |
| ridham_synth | 1580 | 1580 | 797 |
| own_synth | 123 | 123 | 90 |
| super_sms | 43370 | 39351 | 2572 |
| vinit | 68918 | 62523 | 1266 |
| iiitd_2011 | 1031 | 357 | 14 |
| kavach_hand | 150 | 147 | 79 |
| raghav_hand | 60 | 57 | 28 |
| own_hand | 28 | 28 | 15 |
| khushii_hand | 56 | 54 | 28 |
| kodigant_hand | 81 | 80 | 40 |

Real Hinglish is very scarce; the main test set has none.

## Shipped with the app
- `data/kb/examples.json`: scrubbed scam examples from india (MIT), ridham_synth (CC BY 4.0) and own_synth.
- `data/kb/passages.json`: 22 summaries written for this project (English, Hindi), each linking to its page. Reuse terms of the source pages were not checked.
- `data/kb/questions.json`: retrieval test questions.

## Advisory pages
- [CERT-In: cyber security best practices booklet (2025)](https://www.csk.gov.in/documents/CERT-In-NCSAM-Book_2025-10-01.pdf)
- [PIB (Government of India): parcel and 'digital arrest' scams](https://pib.gov.in/PressReleasePage.aspx?PRID=2020570)
- [Sanchar Saathi (DoT): Chakshu reporting](https://sancharsaathi.gov.in/sfc/)
- [Sanchar Saathi (DoT): fake job calls](https://sancharsaathi.gov.in/SancharSaathiDocuments/KeepYourselfAwareDocuments/FakeJobCalls.pdf)
- [Sanchar Saathi (DoT): loan scams](https://www.sancharsaathi.gov.in/SancharSaathiDocuments/KeepYourselfAwareDocuments/LoanScam.pdf)
- [Sanchar Saathi (DoT): investment scams](https://sancharsaathi.gov.in/SancharSaathiDocuments/KeepYourselfAwareDocuments/InvestmentScam.pdf)
- [RBI circular, 6 July 2017: limiting customer liability](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11040)
- [RBI amendment directions, 2026 (commercial banks), for transactions from 1 January 2027](https://rbi.org.in/Scripts/NotificationUser.aspx?Id=13543&Mode=0)

Not used: the RBI BE(A)WARE booklet (behind a CAPTCHA) and NPCI's UPI safety page (refuses automated access). Download them yourself if you want them added.

## Third-party code
Tesseract.js 5.1.1 and its English and Hindi data in `public/vendor/` (Apache-2.0).

## Your own real messages
Add rows to `data/my_messages_template.csv`, with names and numbers removed. Training does not read it yet. These would make the best test set.
