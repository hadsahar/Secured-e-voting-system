# ![logo](images/logo.png) Secure e-Voting System

Prototype online voting system built around three security goals: **authentication**, **integrity** and **confidentiality**.

B.Sc. Software Engineering final project (Afeka College of Engineering, Cyber and Data Security track).
**First place in a national software competition.** Academic proof of concept, not for production use.

**My contribution (Sahar Hezkia):** together with Guy Rinsky, designed the voting protocol and the voter-verification codes and wrote the cryptography, including an RSA implementation from scratch.

---

## The problem

Payments, banking and other sensitive processes moved online years ago. Voting didn't, mainly because three questions never got a good answer:

| Threat | Question | How this project answers it |
|---|---|---|
| Impersonation | How do you know the voter is who they claim to be? | Three independent checks: unique code, ID document verification, live face recognition |
| Vote tampering | How can a voter know their vote wasn't changed? | Per-voter party codes that only the voter can verify |
| Loss of ballot secrecy | How do you count votes without anyone seeing an individual vote? | Secure Multi-Party Computation (SMPC) across two servers, plus a webcam check that only one person is in frame |

## How it works

![architecture](images/system_architecture.png)

**1. Authentication (three layers)**
- Each voter receives a voting note with a unique sign-in code.
- The voter uploads an Israeli ID, driving license or passport. A Siamese Neural Network (EfficientNet-B3 backbone) matches the document against an embedding stored in the database. The original scan is never stored.
- OCR (Tesseract) extracts the document fields, and Levenshtein distance compares them with the voter record.
- VGG-Face compares the voter's webcam image with the face extracted from the document.

**2. Integrity**
Party codes are derived from the voter's data and unique code, so each voter gets a different set. A voter can check that the recorded vote matches their code, and the codes mean nothing to anyone else.

**3. Confidentiality**
After a vote is cast, it is split into random shares between two servers. Each server updates its own counting table with oblivious data, so neither server alone can learn a single vote or the running count. The real result only appears when both tables are combined. See [`SMPC/`](SMPC) for the protocol.

## Results

| Component | Result |
|---|---|
| Document recognition (SNN) | 98% ID · 97.7% driving license · 98.1% passport |
| Field verification (OCR + Levenshtein) | 91% ID · 91% driving license · 71% passport |
| Face recognition | 70% VGG-Face (chosen for browser compatibility) · 81% FaceNet512 |

Face recognition was tested on a custom dataset of over a million images, grouped by look-alike identities to stress the hard cases.

## Tech stack

- **Web app:** Django (Python), JavaScript, TensorFlow.js, face-api.js
- **ML:** PyTorch, TensorFlow/Keras, EfficientNet, DeepFace (VGG-Face), YOLOFace, Tesseract OCR
- **Crypto / SMPC:** C++ (RSA, oblivious two-server counting)
- **Data:** MySQL on AWS RDS (SQLite for local development)

## Repository structure

```
DjangoWebApp/   Web application, ML models and threshold analysis notebooks
SMPC/           C++ proof of concept for two-server oblivious vote counting
images/         Diagrams
```

Detailed design notes: [`DjangoWebApp/README.md`](DjangoWebApp/README.md) · [`SMPC/README.md`](SMPC/README.md) · [Project book (PDF)](https://drive.google.com/file/d/1oNDx6N-JfiyGVEdFe_bm9phu35-I6psx/view?usp=sharing)

## Running locally

Requires **Python 3.10** (Django 5.2 needs 3.10 or later, and the pinned TensorFlow 2.9 and PyTorch 1.11 stop at 3.10).
Configuration comes from environment variables. No secrets are kept in the code.

```bash
cd DjangoWebApp
pip install -r requirements.txt
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"
export DJANGO_DEBUG=True
cd src
python manage.py makemigrations candidate document election vote voter
python manage.py migrate
python manage.py runserver
```

To use MySQL instead of SQLite, set `DB_HOST`, `DB_USER`, `DB_PASSWORD` (and optionally `DB_NAME`, `DB_PORT`).

The admin uploads the voters list as a JSON file; see [`voter/voters_file.py`](DjangoWebApp/src/voter/voters_file.py) for the format.

Voter card records (each voter's personal code and list codes) are written to `src/private/voter_cards/voter_cards.jsonl`, readable by the server's user only. Set `VOTER_CARDS_DIR` to keep them elsewhere; the app refuses any location under a directory the web server serves.

Vote counting calls a prebuilt Windows binary of the SMPC code (`DjangoWebApp/src/ApplyVote.exe`), so that step runs on Windows only for now.

## Security checks

Every push and pull request runs [`.github/workflows/security.yml`](.github/workflows/security.yml):

| Check | Tool | Blocks the build |
|---|---|---|
| Secrets in the code and its full history | Gitleaks | Yes |
| Unsafe Python patterns, medium severity and up | Bandit | Yes |
| Known vulnerabilities in pinned dependencies | pip-audit | Not yet: report in the run summary |
| Voters file parser and voter card storage tests | unittest | Yes |

The dependency audit reports rather than blocks because the 2022 ML stack (TensorFlow, PyTorch, OpenCV) carries many published vulnerabilities, and upgrading it is its own piece of work. Dependabot opens weekly update pull requests for the Python packages and the workflow's actions, which are pinned to commit SHAs.

## Team

Sahar Hezkia, Guy Rinsky and Miriam Asraf.

Sahar and Guy owned the security design: the voting protocol, the per-voter verification codes and the cryptography. That includes an RSA implementation written from scratch, so the project would not depend on code we didn't write. It is a proof of concept with toy key sizes, not meant for production.

Miriam owned the web application and the AI components: document recognition, OCR verification and face recognition.
