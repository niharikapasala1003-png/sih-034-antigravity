# SIH 26034 Database Schema

## Overview
This database layer persists all packaged commodity verification audits, extracted declaration fields, OCR metrics, and detected Legal Metrology violations.

## Technology
- **ORM**: SQLAlchemy 2.0+
- **Production Database**: PostgreSQL 15+
- **Local / Test Database**: SQLite 3

## Entity-Relationship Schema

```
┌───────────────────────────────────────────────────────────┐
│                    verifications                          │
├───────────────────────────────────────────────────────────┤
│ id (PK, UUID)              : VARCHAR(36)                  │
│ created_at                 : TIMESTAMP WITH TIME ZONE     │
│ filename                   : VARCHAR(255)                 │
│ image_path                 : VARCHAR(500)                 │
│ status                     : VARCHAR(50)                  │
│ score                      : INTEGER                      │
│ passed_rules_json          : TEXT                         │
│ unreadable_fields_json     : TEXT                         │
│ raw_ocr_json               : TEXT                         │
│ summary                    : TEXT                         │
└─────────────────────────────┬─────────────────────────────┘
                              │
              ┌───────────────┴───────────────┐
              │ 1:N                           │ 1:N
              ▼                               ▼
┌───────────────────────────┐   ┌───────────────────────────┐
│    verification_fields    │   │        violations         │
├───────────────────────────┤   ├───────────────────────────┤
│ id (PK, Auto)  : INTEGER  │   │ id (PK, Auto)  : INTEGER  │
│ verification_id: FK       │   │ verification_id: FK       │
│ field_name     : VARCHAR  │   │ rule_id        : VARCHAR  │
│ detected_value : VARCHAR  │   │ field_name     : VARCHAR  │
│ confidence     : FLOAT    │   │ detected_value : VARCHAR  │
└───────────────────────────┘   │ severity       : VARCHAR  │
                                │ reason         : TEXT     │
                                └───────────────────────────┘
```
