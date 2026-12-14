# -*- coding: utf-8 -*-
"""
Aarogyam Medical Billing ERP - Doctor JSON Handler
Provides preview parsing, validation, duplicate checking, and structured export for JSON files.
"""

import json
from typing import Dict, Any, List, Optional, Union

from .database import JSONDatabase, get_iso_now
from .doctor_validation import (
    validate_doctor_record,
    clean_mobile_number
)

def parse_and_validate_doctor_json(
    raw_data: Union[str, bytes, dict, list],
    db: Optional[JSONDatabase] = None
) -> Dict[str, Any]:
    """
    Parses JSON data, validates each record, checks intra-file and DB duplicates,
    and returns an interactive Preview payload.
    """
    if db is None:
        db = JSONDatabase()

    # 1. Parse JSON if string or bytes
    parsed = None
    if isinstance(raw_data, (dict, list)):
        parsed = raw_data
    elif isinstance(raw_data, (bytes, bytearray)):
        try:
            parsed = json.loads(raw_data.decode('utf-8'))
        except Exception as e:
            return {
                'success': False,
                'message': f"Invalid JSON format: {str(e)}",
                'total_rows': 0,
                'valid_count': 0,
                'duplicate_count': 0,
                'invalid_count': 0,
                'rows': []
            }
    elif isinstance(raw_data, str):
        try:
            parsed = json.loads(raw_data)
        except Exception as e:
            return {
                'success': False,
                'message': f"Invalid JSON syntax: {str(e)}",
                'total_rows': 0,
                'valid_count': 0,
                'duplicate_count': 0,
                'invalid_count': 0,
                'rows': []
            }
    else:
        return {
            'success': False,
            'message': "Unsupported JSON source input.",
            'total_rows': 0,
            'valid_count': 0,
            'duplicate_count': 0,
            'invalid_count': 0,
            'rows': []
        }

    # Extract doctors list
    doctor_records: List[Dict[str, Any]] = []
    if isinstance(parsed, dict):
        if 'doctors' in parsed and isinstance(parsed['doctors'], list):
            doctor_records = parsed['doctors']
        else:
            return {
                'success': False,
                'message': "JSON must contain a top-level 'doctors' array.",
                'total_rows': 0,
                'valid_count': 0,
                'duplicate_count': 0,
                'invalid_count': 0,
                'rows': []
            }
    elif isinstance(parsed, list):
        doctor_records = parsed
    else:
        return {
            'success': False,
            'message': "Invalid JSON structure. Expected array or object with 'doctors' array.",
            'total_rows': 0,
            'valid_count': 0,
            'duplicate_count': 0,
            'invalid_count': 0,
            'rows': []
        }

    if not doctor_records:
        return {
            'success': False,
            'message': "No doctor records found in JSON source.",
            'total_rows': 0,
            'valid_count': 0,
            'duplicate_count': 0,
            'invalid_count': 0,
            'rows': []
        }

    # Load database state
    db.load()
    existing_doctors = db._data.get('tables', {}).get('doctors', [])
    db_ids: Dict[str, str] = {}
    db_regs: Dict[str, str] = {}
    db_mobiles: Dict[str, str] = {}
    db_emails: Dict[str, str] = {}

    for d in existing_doctors:
        d_id = str(d.get('doctorId') or d.get('_id') or d.get('id') or '').strip().upper()
        d_name = d.get('name') or f"Dr. {d.get('firstName', '')} {d.get('lastName', '')}".strip()
        if d_id: db_ids[d_id] = d_name
        r_num = str(d.get('registrationNumber') or '').strip().upper()
        if r_num: db_regs[r_num] = d_name
        m = clean_mobile_number(d.get('mobile') or d.get('phone') or '')
        if m: db_mobiles[m] = d_name
        em = str(d.get('email') or '').strip().lower()
        if em: db_emails[em] = d_name

    seen_file_ids: Dict[str, int] = {}
    seen_file_regs: Dict[str, int] = {}
    seen_file_mobiles: Dict[str, int] = {}
    seen_file_emails: Dict[str, int] = {}

    preview_rows: List[Dict[str, Any]] = []
    valid_count = 0
    duplicate_count = 0
    invalid_count = 0

    for idx, item in enumerate(doctor_records, start=1):
        if not isinstance(item, dict):
            invalid_count += 1
            preview_rows.append({
                'row_number': idx,
                'doctor_id': f"DOC-{idx:04d}",
                'doctor_name': 'Invalid Record',
                'specialization': '',
                'department': '',
                'mobile_number': '',
                'email': '',
                'consultation_fee': 0,
                'status': 'INVALID',
                'errors': ['Record must be a JSON object'],
                'error_message': 'Record must be a JSON object',
                'duplicate_reasons': [],
                'duplicate_reason': '',
                'data': {},
                'selected': False
            })
            continue

        is_valid, errors, sanitized = validate_doctor_record(item, row_num=idx)

        doc_id = sanitized.get('doctor_id', '').upper()
        reg_no = sanitized.get('registration_number', '').upper()
        mob = sanitized.get('mobile_number', '')
        em = sanitized.get('email', '').lower()

        duplicate_reasons = []

        # 1. Intra-file duplicates
        if doc_id:
            if doc_id in seen_file_ids:
                duplicate_reasons.append(f"Doctor ID '{doc_id}' appears multiple times in JSON (First at Row {seen_file_ids[doc_id]}).")
            else:
                seen_file_ids[doc_id] = idx

        if reg_no:
            if reg_no in seen_file_regs:
                duplicate_reasons.append(f"Reg No '{reg_no}' appears multiple times in JSON (First at Row {seen_file_regs[reg_no]}).")
            else:
                seen_file_regs[reg_no] = idx

        if mob:
            if mob in seen_file_mobiles:
                duplicate_reasons.append(f"Mobile '{mob}' appears multiple times in JSON (First at Row {seen_file_mobiles[mob]}).")
            else:
                seen_file_mobiles[mob] = idx

        if em:
            if em in seen_file_emails:
                duplicate_reasons.append(f"Email '{em}' appears multiple times in JSON (First at Row {seen_file_emails[em]}).")
            else:
                seen_file_emails[em] = idx

        # 2. Database duplicates
        if doc_id and doc_id in db_ids:
            duplicate_reasons.append(f"Doctor ID '{doc_id}' already registered with '{db_ids[doc_id]}'.")
        if reg_no and reg_no in db_regs:
            duplicate_reasons.append(f"Registration No '{reg_no}' already belongs to '{db_regs[reg_no]}'.")
        if mob and mob in db_mobiles:
            duplicate_reasons.append(f"Mobile '{mob}' is already registered to '{db_mobiles[mob]}'.")
        if em and em in db_emails:
            duplicate_reasons.append(f"Email '{em}' is already in use by '{db_emails[em]}'.")

        if duplicate_reasons:
            status = 'DUPLICATE'
            duplicate_count += 1
        elif not is_valid:
            status = 'INVALID'
            invalid_count += 1
        else:
            status = 'VALID'
            valid_count += 1

        all_error_msg = "; ".join(errors) if errors else ""
        dup_reason_msg = "; ".join(duplicate_reasons) if duplicate_reasons else ""

        preview_rows.append({
            'row_number': idx,
            'doctor_id': doc_id or f"DOC-ROW{idx:04d}",
            'doctor_name': sanitized.get('name') or f"Dr. {sanitized.get('first_name', '')} {sanitized.get('last_name', '')}".strip(),
            'specialization': sanitized.get('specialization', ''),
            'department': sanitized.get('department', ''),
            'mobile_number': mob,
            'email': em,
            'consultation_fee': sanitized.get('consultation_fee', 500),
            'status': status,
            'errors': errors,
            'error_message': all_error_msg,
            'duplicate_reasons': duplicate_reasons,
            'duplicate_reason': dup_reason_msg,
            'data': sanitized,
            'selected': status == 'VALID'
        })

    return {
        'success': True,
        'message': f"Parsed {len(preview_rows)} doctors: {valid_count} Valid, {duplicate_count} Duplicate, {invalid_count} Invalid.",
        'total_rows': len(preview_rows),
        'valid_count': valid_count,
        'duplicate_count': duplicate_count,
        'invalid_count': invalid_count,
        'rows': preview_rows
    }

def export_doctors_to_json_data(doctors: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Generates the export JSON payload for a list of doctor dictionaries."""
    exported = []
    for d in doctors:
        quals = d.get('qualifications') or []
        if isinstance(quals, str):
            quals = [q.strip() for q in quals.split(',') if q.strip()]

        working_days = d.get('working_days') or d.get('workingDays') or ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

        item = {
            "doctor_id": d.get('doctorId') or d.get('doctor_id') or '',
            "first_name": d.get('firstName') or d.get('first_name') or '',
            "middle_name": d.get('middleName') or d.get('middle_name') or '',
            "last_name": d.get('lastName') or d.get('last_name') or '',
            "gender": d.get('gender', 'Male'),
            "date_of_birth": d.get('dob') or d.get('date_of_birth') or '',
            "mobile_number": d.get('mobile') or d.get('mobile_number') or d.get('phone') or '',
            "alternate_mobile": d.get('alternateMobile') or d.get('alternate_mobile') or '',
            "email": d.get('email', ''),
            "blood_group": d.get('bloodGroup') or d.get('blood_group') or '',
            "registration_number": d.get('registrationNumber') or d.get('registration_number') or '',
            "medical_council": d.get('medicalCouncil') or d.get('medical_council') or 'Maharashtra Medical Council',
            "registration_state": d.get('registrationState') or d.get('registration_state') or 'Maharashtra',
            "qualifications": quals or ['MBBS'],
            "specialization": d.get('specialization', ''),
            "sub_specialization": d.get('subSpecialization') or d.get('sub_specialization') or '',
            "experience_years": d.get('experienceYears') or d.get('experience_years') or 0,
            "designation": d.get('designation', ''),
            "department": d.get('department', ''),
            "hospital_name": d.get('clinicHospitalName') or d.get('hospital_name') or d.get('clinicName') or 'Aarogyam Hospital',
            "branch": d.get('branch', 'Main Branch'),
            "room_number": d.get('roomNumber') or d.get('room_number') or '',
            "employment_type": d.get('employmentType') or d.get('employment_type') or 'Full-time',
            "joining_date": d.get('joiningDate') or d.get('joining_date') or '',
            "consultation_fee": d.get('generalFee') or d.get('consultation_fee') or 500,
            "follow_up_fee": d.get('followUpFee') or d.get('follow_up_fee') or 300,
            "emergency_fee": d.get('emergencyFee') or d.get('emergency_fee') or 1000,
            "video_consultation_fee": d.get('videoFee') or d.get('video_consultation_fee') or 400,
            "consultation_duration": d.get('durationMinutes') or d.get('consultation_duration') or 15,
            "follow_up_validity_days": d.get('followUpValidityDays') or d.get('follow_up_validity_days') or 7,
            "working_days": working_days,
            "morning_start": d.get('morningStart') or d.get('morning_start') or '09:00',
            "morning_end": d.get('morningEnd') or d.get('morning_end') or '13:00',
            "evening_start": d.get('eveningStart') or d.get('evening_start') or '17:00',
            "evening_end": d.get('eveningEnd') or d.get('evening_end') or '20:30',
            "address": d.get('addressLine1') or d.get('address') or '',
            "city": d.get('city') or 'Pune',
            "district": d.get('district') or 'Pune',
            "state": d.get('state') or 'Maharashtra',
            "pincode": d.get('pincode') or '',
            "country": d.get('country') or 'India',
            "availability_status": d.get('availabilityStatus') or d.get('availability_status') or 'Available',
            "account_status": d.get('status') or d.get('account_status') or 'Active',
            "data_type": "EXPORTED"
        }
        exported.append(item)

    return {
        "version": "2.0",
        "exported_at": get_iso_now(),
        "count": len(exported),
        "doctors": exported
    }
