# -*- coding: utf-8 -*-
"""
Aarogyam Medical Billing ERP - Doctor JSON & CSV Import/Export Hub
Coordinates validation, deduplication, CSV/JSON/PDF import/export operations,
and synchronizes normalized doctor records.
"""

import os
import re
import json
import uuid
import hashlib
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Union

from .database import JSONDatabase, get_iso_now
from .models import (
    Doctor, DoctorQualification, DoctorSpecialization,
    DoctorSchedule, DoctorFee, DoctorAccount
)
from .doctor_validation import (
    validate_doctor_record,
    clean_mobile_number,
    sanitize_for_csv
)
from .doctor_csv_handler import (
    parse_and_validate_doctor_csv,
    export_doctors_to_csv
)
from .doctor_json_handler import (
    parse_and_validate_doctor_json,
    export_doctors_to_json_data
)
from .doctor_pdf_handler import (
    generate_doctor_directory_pdf,
    generate_doctor_detailed_pdf
)
from .doctor_import_service import (
    commit_import_records,
    get_import_export_history,
    record_history_entry
)

REQUIRED_DOCTOR_FIELDS = [
    'doctor_id', 'first_name', 'last_name', 'registration_number',
    'specialization', 'department', 'consultation_fee'
]

INDIAN_MOBILE_REGEX = re.compile(r'^[6-9]\d{9}$')
EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$')

def validate_indian_mobile(mobile: str) -> bool:
    if not mobile:
        return True
    cleaned = re.sub(r'[\s\-\+\(\)]', '', str(mobile))
    if cleaned.startswith('91') and len(cleaned) == 12:
        cleaned = cleaned[2:]
    return bool(INDIAN_MOBILE_REGEX.match(cleaned))

def validate_email(email: str) -> bool:
    if not email:
        return True
    return bool(EMAIL_REGEX.match(str(email).strip()))

def import_sample_doctors(
    source: Union[str, bytes, dict, list],
    db: Optional[JSONDatabase] = None,
    enforce_exact_ten: bool = False
) -> Dict[str, Any]:
    """
    Imports doctor records from a JSON file path, string, bytes, or parsed dict/list.

    Validates:
    - JSON formatting & structure
    - Required fields
    - Intra-file duplicate IDs, registration numbers, emails, mobile numbers
    - Database duplicate detection (skips already existing doctors without crashing)
    - Valid numeric fees & experience
    - Valid mobile number and email formats

    Inserts into:
    - doctors table
    - doctor_qualifications table
    - doctor_schedules table
    - doctor_fees table
    - doctor_accounts table

    Returns an import summary dictionary.
    """
    if db is None:
        db = JSONDatabase()

    import_time = get_iso_now()
    summary: Dict[str, Any] = {
        'total_records': 0,
        'imported_count': 0,
        'skipped_count': 0,
        'failed_count': 0,
        'imported_doctors': [],
        'skipped_doctors': [],
        'errors': [],
        'import_timestamp': import_time
    }

    # 1. Parse JSON Source
    raw_data = None
    if isinstance(source, (dict, list)):
        raw_data = source
    elif isinstance(source, (bytes, bytearray)):
        try:
            raw_data = json.loads(source.decode('utf-8'))
        except Exception as e:
            summary['failed_count'] += 1
            summary['errors'].append(f"Invalid JSON file format: {str(e)}")
            return summary
    elif isinstance(source, str):
        if os.path.exists(source) and os.path.isfile(source):
            try:
                with open(source, 'r', encoding='utf-8') as f:
                    raw_data = json.load(f)
            except Exception as e:
                summary['failed_count'] += 1
                summary['errors'].append(f"Could not read JSON file '{source}': {str(e)}")
                return summary
        else:
            try:
                raw_data = json.loads(source)
            except Exception as e:
                summary['failed_count'] += 1
                summary['errors'].append(f"Invalid JSON payload: {str(e)}")
                return summary
    else:
        summary['failed_count'] += 1
        summary['errors'].append("Unsupported source input type.")
        return summary

    # Extract doctor list
    doctor_records: List[Dict[str, Any]] = []
    if isinstance(raw_data, dict):
        if 'doctors' in raw_data and isinstance(raw_data['doctors'], list):
            doctor_records = raw_data['doctors']
        else:
            # Single doctor object or unrecognized structure
            summary['failed_count'] += 1
            summary['errors'].append("JSON must contain a top-level 'doctors' array.")
            return summary
    elif isinstance(raw_data, list):
        doctor_records = raw_data
    else:
        summary['failed_count'] += 1
        summary['errors'].append("Invalid JSON root. Expected object with 'doctors' list.")
        return summary

    summary['total_records'] = len(doctor_records)

    if enforce_exact_ten and len(doctor_records) != 10:
        summary['failed_count'] = len(doctor_records)
        summary['errors'].append(f"Expected exactly 10 sample doctor records, found {len(doctor_records)}.")
        return summary

    if len(doctor_records) == 0:
        summary['errors'].append("No doctor records found in JSON source.")
        return summary

    # 2. Pre-scan for intra-file duplicates across entire input payload
    file_id_counts: Dict[str, int] = {}
    file_reg_counts: Dict[str, int] = {}
    file_mobile_counts: Dict[str, int] = {}
    file_email_counts: Dict[str, int] = {}

    for item in doctor_records:
        if isinstance(item, dict):
            d_code = str(item.get('doctor_id') or item.get('doctorId') or '').strip().upper()
            if d_code: file_id_counts[d_code] = file_id_counts.get(d_code, 0) + 1
            r_num = str(item.get('registration_number') or item.get('registrationNumber') or '').strip().upper()
            if r_num: file_reg_counts[r_num] = file_reg_counts.get(r_num, 0) + 1
            m = str(item.get('mobile_number') or item.get('mobile') or item.get('phone') or '').strip()
            c_m = re.sub(r'[\s\-\+\(\)]', '', m)
            if c_m.startswith('91') and len(c_m) == 12: c_m = c_m[2:]
            if c_m: file_mobile_counts[c_m] = file_mobile_counts.get(c_m, 0) + 1
            e = str(item.get('email') or '').strip().lower()
            if e: file_email_counts[e] = file_email_counts.get(e, 0) + 1

    intra_dup_ids = {k for k, v in file_id_counts.items() if v > 1}
    intra_dup_regs = {k for k, v in file_reg_counts.items() if v > 1}
    intra_dup_mobiles = {k for k, v in file_mobile_counts.items() if v > 1}
    intra_dup_emails = {k for k, v in file_email_counts.items() if v > 1}

    # Load existing database state once
    db.load()

    # We run inside the database lock to guarantee atomic consistency
    with db._lock:
        tables = db._data['tables']
        existing_doctors = tables.get('doctors', [])

        # Build sets of existing database identifiers for fast duplicate detection
        db_existing_ids = set()
        db_existing_regs = set()
        db_existing_mobiles = set()
        db_existing_emails = set()

        for d in existing_doctors:
            d_id = str(d.get('doctorId') or d.get('_id') or d.get('id') or '').strip().upper()
            if d_id:
                db_existing_ids.add(d_id)
            reg = str(d.get('registrationNumber') or '').strip().upper()
            if reg:
                db_existing_regs.add(reg)
            mob = re.sub(r'[\s\-\+\(\)]', '', str(d.get('mobile') or d.get('phone') or ''))
            if mob:
                if mob.startswith('91') and len(mob) == 12: mob = mob[2:]
                db_existing_mobiles.add(mob)
            em = str(d.get('email') or '').strip().lower()
            if em:
                db_existing_emails.add(em)

        # Staging lists for transaction rollback safety
        staged_doctors = []
        staged_quals = []
        staged_specs = []
        staged_schedules = []
        staged_fees = []
        staged_accounts = []

        for idx, item in enumerate(doctor_records, start=1):
            if not isinstance(item, dict):
                summary['failed_count'] += 1
                summary['errors'].append(f"Record #{idx} is not a valid JSON object.")
                continue

            doc_code = str(item.get('doctor_id') or item.get('doctorId') or '').strip().upper()
            first_name = str(item.get('first_name') or item.get('firstName') or '').strip()
            last_name = str(item.get('last_name') or item.get('lastName') or '').strip()
            middle_name = str(item.get('middle_name') or item.get('middleName') or '').strip()
            reg_num = str(item.get('registration_number') or item.get('registrationNumber') or '').strip().upper()
            specialization = str(item.get('specialization') or '').strip()
            department = str(item.get('department') or 'General Medicine').strip()

            mobile = str(item.get('mobile_number') or item.get('mobile') or item.get('phone') or '').strip()
            clean_mobile = re.sub(r'[\s\-\+\(\)]', '', mobile)
            if clean_mobile.startswith('91') and len(clean_mobile) == 12:
                clean_mobile = clean_mobile[2:]

            email = str(item.get('email') or '').strip().lower()

            display_name = f"Dr. {first_name} {middle_name} {last_name}".replace('  ', ' ').strip()
            record_tag = f"#{idx} ({doc_code or display_name})"

            # Required field check
            if not doc_code:
                summary['failed_count'] += 1
                summary['errors'].append(f"{record_tag}: Missing 'doctor_id'.")
                continue
            if not first_name or not last_name:
                summary['failed_count'] += 1
                summary['errors'].append(f"{record_tag}: First Name and Last Name are required.")
                continue
            if not reg_num:
                summary['failed_count'] += 1
                summary['errors'].append(f"{record_tag}: Registration Number is required.")
                continue
            if not specialization:
                summary['failed_count'] += 1
                summary['errors'].append(f"{record_tag}: Specialization is required.")
                continue

            # Check Intra-File Duplicates
            if doc_code in intra_dup_ids:
                summary['failed_count'] += 1
                summary['errors'].append(f"{record_tag}: Duplicate doctor_id '{doc_code}' appears multiple times in JSON file.")
                continue

            if reg_num in intra_dup_regs:
                summary['failed_count'] += 1
                summary['errors'].append(f"{record_tag}: Duplicate registration_number '{reg_num}' appears multiple times in JSON file.")
                continue

            if clean_mobile and clean_mobile in intra_dup_mobiles:
                summary['failed_count'] += 1
                summary['errors'].append(f"{record_tag}: Duplicate mobile_number '{mobile}' appears multiple times in JSON file.")
                continue

            if email and email in intra_dup_emails:
                summary['failed_count'] += 1
                summary['errors'].append(f"{record_tag}: Duplicate email '{email}' appears multiple times in JSON file.")
                continue

            # Check Database Duplicates (Skip gracefully)
            if doc_code in db_existing_ids:
                summary['skipped_count'] += 1
                summary['skipped_doctors'].append({
                    'doctor_id': doc_code,
                    'name': display_name,
                    'reason': f"Doctor ID '{doc_code}' already exists in database."
                })
                continue

            if reg_num in db_existing_regs:
                summary['skipped_count'] += 1
                summary['skipped_doctors'].append({
                    'doctor_id': doc_code,
                    'name': display_name,
                    'reason': f"Medical Registration Number '{reg_num}' is already registered in database."
                })
                continue

            if clean_mobile and clean_mobile in db_existing_mobiles:
                summary['skipped_count'] += 1
                summary['skipped_doctors'].append({
                    'doctor_id': doc_code,
                    'name': display_name,
                    'reason': f"Mobile number '{mobile}' is already registered with another doctor."
                })
                continue

            if email and email in db_existing_emails:
                summary['skipped_count'] += 1
                summary['skipped_doctors'].append({
                    'doctor_id': doc_code,
                    'name': display_name,
                    'reason': f"Email '{email}' is already registered with another doctor."
                })
                continue

            # Field format validations
            if clean_mobile and not validate_indian_mobile(clean_mobile):
                summary['failed_count'] += 1
                summary['errors'].append(f"{record_tag}: Invalid Indian mobile number '{mobile}'. Must be 10 digits starting with 6-9.")
                continue

            if email and not validate_email(email):
                summary['failed_count'] += 1
                summary['errors'].append(f"{record_tag}: Invalid email format '{email}'.")
                continue

            # Experience & Fees validation
            try:
                exp_years = int(item.get('experience_years', item.get('experienceYears', 5)))
                if exp_years < 0 or exp_years > 75:
                    raise ValueError("Experience years must be between 0 and 75")
            except Exception as e:
                summary['failed_count'] += 1
                summary['errors'].append(f"{record_tag}: Invalid experience_years ({str(e)}).")
                continue

            try:
                gen_fee = float(item.get('consultation_fee', item.get('generalFee', 500)))
                foll_fee = float(item.get('follow_up_fee', item.get('followUpFee', 300)))
                emg_fee = float(item.get('emergency_fee', item.get('emergencyFee', 1000)))
                vid_fee = float(item.get('video_consultation_fee', item.get('videoFee', 400)))
                if gen_fee < 0 or foll_fee < 0 or emg_fee < 0 or vid_fee < 0:
                    raise ValueError("Consultation fees cannot be negative.")
            except Exception as e:
                summary['failed_count'] += 1
                summary['errors'].append(f"{record_tag}: Invalid consultation fee value ({str(e)}).")
                continue

            # All validations passed! Construct normalized records
            uid = str(uuid.uuid4())

            # 1. Doctor main entity
            doc_dict = {
                '_id': uid,
                'id': uid,
                'doctorId': doc_code,
                'firstName': first_name,
                'middleName': middle_name,
                'lastName': last_name,
                'name': display_name,
                'gender': item.get('gender', 'Male'),
                'dob': str(item.get('date_of_birth') or item.get('dob') or ''),
                'bloodGroup': item.get('blood_group') or item.get('bloodGroup') or '',
                'photoUrl': item.get('photo_url') or item.get('photoUrl') or '',
                'phone': mobile,
                'mobile': mobile,
                'alternateMobile': item.get('alternate_mobile') or item.get('alternateMobile') or '',
                'email': email,
                'registrationNumber': reg_num,
                'medicalCouncil': item.get('medical_council') or item.get('medicalCouncil') or 'Maharashtra Medical Council',
                'registrationState': item.get('registration_state') or item.get('registrationState') or 'Maharashtra',
                'qualification': ', '.join(item.get('qualifications', [])) if isinstance(item.get('qualifications'), list) else str(item.get('qualifications') or 'MBBS'),
                'specialization': specialization,
                'subSpecialization': item.get('sub_specialization') or item.get('subSpecialization') or '',
                'experienceYears': exp_years,
                'previousHospital': item.get('previous_hospital') or item.get('previousHospital') or '',
                'designation': item.get('designation') or 'Consultant',
                'biography': item.get('biography') or f"Experienced {specialization} with {exp_years} years of clinical practice.",
                'clinicName': item.get('hospital_name') or item.get('clinicHospitalName') or 'Aarogyam Multi-Speciality Clinic',
                'clinicHospitalName': item.get('hospital_name') or item.get('clinicHospitalName') or 'Aarogyam Multi-Speciality Clinic',
                'department': department,
                'branch': item.get('branch') or 'Main Branch',
                'roomNumber': item.get('room_number') or item.get('roomNumber') or 'OPD-101',
                'employmentType': item.get('employment_type') or item.get('employmentType') or 'Full-time',
                'joiningDate': str(item.get('joining_date') or item.get('joiningDate') or import_time.split('T')[0]),
                'availabilityStatus': item.get('availability_status') or item.get('availabilityStatus') or 'Available',
                'clinicAddress': item.get('address') or item.get('addressLine1') or '',
                'addressLine1': item.get('address') or item.get('addressLine1') or '',
                'addressLine2': item.get('address_line_2') or item.get('addressLine2') or '',
                'city': item.get('city') or 'Pune',
                'district': item.get('district') or 'Pune',
                'state': item.get('state') or 'Maharashtra',
                'pincode': str(item.get('pincode') or '411001'),
                'country': item.get('country') or 'India',
                'generalFee': gen_fee,
                'followUpFee': foll_fee,
                'emergencyFee': emg_fee,
                'videoFee': vid_fee,
                'notes': 'Imported from sample_doctors.json (DEMO)',
                'status': 'ACTIVE',
                'createdAt': import_time,
                'updatedAt': import_time
            }
            staged_doctors.append(doc_dict)

            # 2. Doctor Qualifications
            raw_quals = item.get('qualifications', ['MBBS'])
            if isinstance(raw_quals, list):
                for q_str in raw_quals:
                    if q_str and str(q_str).strip():
                        staged_quals.append({
                            'id': str(uuid.uuid4()),
                            'doctor_id': doc_code,
                            'degree': str(q_str).strip(),
                            'institution': 'Government / Recognized Medical College',
                            'year': '',
                            'remarks': 'Sample Record'
                        })

            # 3. Doctor Specializations
            staged_specs.append({
                'id': str(uuid.uuid4()),
                'doctor_id': doc_code,
                'specialization': specialization,
                'subSpecialization': item.get('sub_specialization') or item.get('subSpecialization') or '',
                'isPrimary': True
            })

            # 4. Doctor Fees
            staged_fees.append({
                'id': str(uuid.uuid4()),
                'doctor_id': doc_code,
                'generalFee': gen_fee,
                'followUpFee': foll_fee,
                'emergencyFee': emg_fee,
                'videoFee': vid_fee,
                'durationMinutes': int(item.get('consultation_duration', 15)),
                'followUpValidityDays': int(item.get('follow_up_validity_days', 7)),
                'gstApplicable': False,
                'gstPercent': 0.0
            })

            # 5. Doctor Schedules (7 days roster)
            active_days = set(item.get('working_days', ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']))
            m_start = item.get('morning_start', '09:00')
            m_end = item.get('morning_end', '13:00')
            e_start = item.get('evening_start', '17:00')
            e_end = item.get('evening_end', '20:30')

            for day in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']:
                staged_schedules.append({
                    'id': str(uuid.uuid4()),
                    'doctor_id': doc_code,
                    'day': day,
                    'enabled': day in active_days,
                    'morningStart': m_start,
                    'morningEnd': m_end,
                    'eveningStart': e_start,
                    'eveningEnd': e_end,
                    'breakStart': m_end,
                    'breakEnd': e_start,
                    'maxCapacity': 30
                })

            # 6. Doctor Accounts (with hashed password)
            salt = os.urandom(16).hex()
            pwd_hash = hashlib.pbkdf2_hmac('sha256', b'DoctorDemo@123', salt.encode('utf-8'), 100000).hex()
            staged_accounts.append({
                'id': str(uuid.uuid4()),
                'doctor_id': doc_code,
                'username': f"dr.{first_name.lower()}.{doc_code.lower().replace('-', '')}",
                'passwordHash': pwd_hash,
                'salt': salt,
                'role': 'Doctor',
                'accountStatus': item.get('account_status', 'Active'),
                'lastLogin': ''
            })

            # Track so successive records in the same batch are not treated as unique
            db_existing_ids.add(doc_code)
            db_existing_regs.add(reg_num)
            if clean_mobile: db_existing_mobiles.add(clean_mobile)
            if email: db_existing_emails.add(email)

            summary['imported_count'] += 1
            summary['imported_doctors'].append({
                'doctor_id': doc_code,
                'name': display_name,
                'specialization': specialization,
                'fee': gen_fee
            })

        # Atomic commit to database if any staged records exist
        if staged_doctors:
            tables.setdefault('doctors', []).extend(staged_doctors)
            tables.setdefault('doctor_qualifications', []).extend(staged_quals)
            tables.setdefault('doctor_specializations', []).extend(staged_specs)
            tables.setdefault('doctor_schedules', []).extend(staged_schedules)
            tables.setdefault('doctor_fees', []).extend(staged_fees)
            tables.setdefault('doctor_accounts', []).extend(staged_accounts)

            # Audit log
            try:
                db.log_audit(
                    user_id='system',
                    username='admin',
                    action='DOCTORS_SAMPLE_IMPORTED',
                    entity='Doctor',
                    entity_id='BATCH',
                    old_value='',
                    new_value=json.dumps({
                        'imported_count': summary['imported_count'],
                        'skipped_count': summary['skipped_count']
                    })
                )
            except Exception:
                pass

            db.save()

    return summary

def export_doctors_to_json(db: Optional[JSONDatabase] = None) -> Dict[str, Any]:
    """
    Exports all current doctors and their normalized qualifications, fees,
    and schedules into an enterprise export JSON dictionary.
    """
    if db is None:
        db = JSONDatabase()

    db.load()
    with db._lock:
        tables = db._data.get('tables', {})
        doctors = tables.get('doctors', [])
        quals = tables.get('doctor_qualifications', [])
        specs = tables.get('doctor_specializations', [])
        schedules = tables.get('doctor_schedules', [])
        fees = tables.get('doctor_fees', [])
        accounts = tables.get('doctor_accounts', [])

        exported_list = []
        for d in doctors:
            p_id = d.get('doctorId') or d.get('_id') or d.get('id')
            doc_quals = [q.get('degree') for q in quals if q.get('doctor_id') in (p_id, d.get('_id'), d.get('id')) and q.get('degree')]
            if not doc_quals and d.get('qualification'):
                doc_quals = [x.strip() for x in d['qualification'].split(',') if x.strip()]

            doc_fee = next((f for f in fees if f.get('doctor_id') in (p_id, d.get('_id'), d.get('id'))), {})
            doc_sched = [s for s in schedules if s.get('doctor_id') in (p_id, d.get('_id'), d.get('id'))]
            working_days = [s.get('day') for s in doc_sched if s.get('enabled')]

            item = {
                "doctor_id": d.get('doctorId', ''),
                "first_name": d.get('firstName', ''),
                "middle_name": d.get('middleName', ''),
                "last_name": d.get('lastName', ''),
                "gender": d.get('gender', 'Male'),
                "date_of_birth": d.get('dob', ''),
                "mobile_number": d.get('mobile', d.get('phone', '')),
                "alternate_mobile": d.get('alternateMobile', ''),
                "email": d.get('email', ''),
                "blood_group": d.get('bloodGroup', ''),
                "registration_number": d.get('registrationNumber', ''),
                "medical_council": d.get('medicalCouncil', ''),
                "registration_state": d.get('registrationState', ''),
                "qualifications": doc_quals,
                "specialization": d.get('specialization', ''),
                "sub_specialization": d.get('subSpecialization', ''),
                "experience_years": d.get('experienceYears', 0),
                "designation": d.get('designation', ''),
                "department": d.get('department', ''),
                "hospital_name": d.get('clinicHospitalName', d.get('clinicName', '')),
                "branch": d.get('branch', ''),
                "room_number": d.get('roomNumber', ''),
                "employment_type": d.get('employmentType', ''),
                "joining_date": d.get('joiningDate', ''),
                "consultation_fee": doc_fee.get('generalFee', d.get('generalFee', 500)),
                "follow_up_fee": doc_fee.get('followUpFee', d.get('followUpFee', 300)),
                "emergency_fee": doc_fee.get('emergencyFee', d.get('emergencyFee', 1000)),
                "video_consultation_fee": doc_fee.get('videoFee', d.get('videoFee', 400)),
                "consultation_duration": doc_fee.get('durationMinutes', 15),
                "follow_up_validity_days": doc_fee.get('followUpValidityDays', 7),
                "working_days": working_days or ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
                "morning_start": doc_sched[0].get('morningStart', '09:00') if doc_sched else '09:00',
                "morning_end": doc_sched[0].get('morningEnd', '13:00') if doc_sched else '13:00',
                "evening_start": doc_sched[0].get('eveningStart', '17:00') if doc_sched else '17:00',
                "evening_end": doc_sched[0].get('eveningEnd', '20:30') if doc_sched else '20:30',
                "address": d.get('addressLine1', d.get('clinicAddress', '')),
                "city": d.get('city', ''),
                "district": d.get('district', ''),
                "state": d.get('state', ''),
                "pincode": d.get('pincode', ''),
                "country": d.get('country', 'India'),
                "availability_status": d.get('availabilityStatus', 'Available'),
                "account_status": d.get('status', 'Active'),
                "data_type": "EXPORTED"
            }
            exported_list.append(item)

        return {
            "version": "1.0",
            "exported_at": get_iso_now(),
            "count": len(exported_list),
            "doctors": exported_list
        }
