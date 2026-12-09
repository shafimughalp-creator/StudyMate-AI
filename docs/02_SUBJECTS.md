# 02 — Subjects

**Status:** Phase 0 baseline  
**Last updated:** 2026-12-07  
**Source of truth:** `config/subjects.json`

StudyMate AI supports **exactly six** subjects. This list is locked. Any change
requires explicit written approval from the project owner and an update to the
config, tests, and this document in the same change.

## 1. The Six Subjects

### 1.1 Programming for AI (`programming_for_ai`)

Python programming foundations and the coding skills used to build AI systems.

Representative topics:

- Python fundamentals
- Data structures in Python
- Functions and modules
- NumPy and pandas basics
- Introduction to machine learning workflows

### 1.2 Software Engineering (`software_engineering`)

The lifecycle, design, and quality practices for building software systems.

Representative topics:

- Software development life cycle
- Requirements engineering
- Design principles and patterns
- Testing and quality assurance
- Version control and collaboration

### 1.3 Computer Assembly (`computer_assembly`)

Hardware components, assembly, troubleshooting, and safe handling.

Representative topics:

- Core hardware components
- Motherboard and CPU installation
- Memory and storage
- Power and cooling
- Troubleshooting and safety

### 1.4 Professional Practices (`professional_practices`)

Professional ethics, communication, teamwork, and workplace conduct.

Representative topics:

- Professional ethics
- Communication skills
- Teamwork and collaboration
- Workplace conduct
- Legal and social responsibilities

### 1.5 Civics and Economy (`civics_and_economy`)

Citizenship, governance, and economic principles relevant to society and
technology.

Representative topics:

- Citizenship and rights
- Government and governance
- Basic economic principles
- Markets and development
- Technology and society

### 1.6 Data Structures (`data_structures`)

Fundamental data structures, algorithms, complexity, and implementation.

Representative topics:

- Arrays and linked lists
- Stacks and queues
- Trees and graphs
- Hashing
- Sorting, searching, and complexity

## 2. Configuration Schema

Each subject in `config/subjects.json` has:

| Field | Type | Purpose |
| ----- | ---- | ------- |
| `id` | string | Stable machine key (snake_case). |
| `name` | string | Display name. Must match the approved list exactly. |
| `short_name` | string | Compact label for UI chips. |
| `order` | integer | Canonical display order (1–6). |
| `description` | string | One-sentence scope statement. |
| `default_topics` | array | Seed topics for study material. |

## 3. Scope Rules

- Out-of-scope request → polite refusal + redirect to the six subjects.
- No cross-subject content is generated for unapproved subjects.
- Topic lists may grow within a subject, but subjects themselves are fixed.
- Prompts and system messages must reference only these six.

## 4. Validation

The Phase 0 test suite asserts:

- The config parses as valid JSON.
- Exactly six subjects exist.
- The set of `name` values equals the approved set exactly.
- Each subject has all required fields.
- `order` values are unique and cover 1–6.
- `APPROVED_SUBJECTS` in `src/studymate/__init__.py` matches the config.
