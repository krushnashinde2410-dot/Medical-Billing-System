# -*- coding: utf-8 -*-
"""
Aarogyam Medical Billing ERP - Doctor CSV Handler
Handles high-fidelity CSV import parsing, preview generation, duplicate detection,
and formula-injection-safe CSV export with UTF-8-SIG (Excel compatibility).
"""

import io
import re
import csv
from typing import Dict, Any, List, Optional, Tuple, Union

from .database import JSONDatabase
from .doctor_validation import (
    validate_doctor_record,
    clean_mobile_number,
    sanitize_for_csv
)

CSV_COLUMNS_CANONICAL = [
    'doctor_id', 'first_name', 'middle_name', 'last_name', 'gender',
    'date_of_birth', 'mobile_number', 'alternate_mobile', 'email', 'blood_group',
    'registration_number', 'medical_council', 'registration_state', 'qualifications',
    'specialization', 'experience_years', 'designation', 'department', 'hospital_name',
    'branch', 'room_number', 'employment_type', 'joining_date', 'consultation_fee',
    'follow_up_fee', 'emergency_fee', 'video_consultation_fee', 'consultation_duration',
    'follow_up_validity_days', 'working_days', 'morning_start', 'morning_end',
    'evening_start', 'evening_end', 'city', 'district', 'state', 'pincode',
    'country', 'availability_status', 'account_status'
]

def decode_csv_content(raw_data: Union[str, bytes]) -> str:
    """Decodes raw CSV bytes or string, handling UTF-8, UTF-8-SIG (BOM), and Latin-1 fallbacks."""
    if isinstance(raw_data, str):
        return raw_data.lstrip('\ufeff')
    
    # Try utf-8-sig first (strips BOM automatically)
    try:
        return raw_data.decode('utf-8-sig')
    except UnicodeDecodeError:
        pass
    
    # Try standard utf-8
    try:
        return raw_data.decode('utf-8')
    except UnicodeDecodeError:
        pass
        
    # Fallback to latin-1
    return raw_data.decode('latin-1', errors='replace')

def parse_and_validate_doctor_csv(
    raw_csv: Union[str, bytes],
    db: Optional[JSONDatabase] = None
) -> Dict[str, Any]:
    """
    Parses a CSV input, validates row by row, checks intra-file duplicates and DB duplicates,
    and returns an interactive Preview payload.
    """
    if db is None:
        db = JSONDatabase()

    text_content = decode_csv_content(raw_csv).strip()
    if not text_content:
        return {
            'success': False,
            'message': 'Uploaded CSV file is completely empty.',
            'total_rows': 0,
            'valid_count': 0,
            'duplicate_count': 0,
            'invalid_count': 0,
            'rows': []
        }

    # Use csv.reader / csv.DictReader with comma delimiter
    stream = io.StringIO(text_content)
    # Detect delimiter safely, default to comma
    sample_text = text_content[:2048]
    delimiter = ','
    try:
        sniffer = csv.Sniffer()
        dialect = sniffer.sniff(sample_text, delimiters=',;\t')
        delimiter = dialect.delimiter
    except Exception:
        delimiter = ','

    stream.seek(0)
    reader = csv.reader(stream, delimiter=delimiter)
    
    try:
        header_row = next(reader)
    except StopIteration:
        return {
            'success': False,
            'message': 'No header row found in CSV file.',
            'total_rows': 0,
            'valid_count': 0,
            'duplicate_count': 0,
            'invalid_count': 0,
            'rows': []
        }

    # Normalize header names (lowercase, stripped, replace space with underscore)
    normalized_headers = [re.sub(r'[^a-z0-9_]', '', h.strip().lower().replace(' ', '_')) for h in header_row]

    # Check for minimum required columns
    required_cols = ['first_name', 'last_name', 'specialization', 'department']
    missing_required = [c for c in required_cols if c not in normalized_headers]
    if missing_required:
        return {
            'success': False,
            'message': f"CSV is missing essential column(s): {', '.join(missing_required)}. Please use the Aarogyam CSV Template.",
            'total_rows': 0,
            'valid_count': 0,
            'duplicate_count': 0,
            'invalid_count': 0,
            'rows': []
        }

    # Read database state for existing duplicate checking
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

    # Tracking intra-file appearances
    seen_file_ids: Dict[str, int] = {}
    seen_file_regs: Dict[str, int] = {}
    seen_file_mobiles: Dict[str, int] = {}
    seen_file_emails: Dict[str, int] = {}

    preview_rows: List[Dict[str, Any]] = []
    valid_count = 0
    duplicate_count = 0
    invalid_count = 0

    row_index = 1
    for raw_row in reader:
        row_index += 1
        # Skip completely empty rows
        if not raw_row or all(str(cell).strip() == '' for cell in raw_row):
            continue

        # Map to dict using normalized headers
        row_dict: Dict[str, Any] = {}
        for idx, h in enumerate(normalized_headers):
            if idx < len(raw_row):
                row_dict[h] = raw_row[idx].strip()
            else:
                row_dict[h] = ""

        # Validate fields
        is_valid, errors, sanitized = validate_doctor_record(row_dict, row_num=row_index)

        # Check duplicates
        doc_id = sanitized.get('doctor_id', '').upper()
        reg_no = sanitized.get('registration_number', '').upper()
        mob = sanitized.get('mobile_number', '')
        em = sanitized.get('email', '').lower()

        duplicate_reasons = []

        # 1. Intra-file duplicates
        if doc_id:
            if doc_id in seen_file_ids:
                duplicate_reasons.append(f"Doctor ID '{doc_id}' appears multiple times in CSV (First at Row {seen_file_ids[doc_id]}).")
            else:
                seen_file_ids[doc_id] = row_index

        if reg_no:
            if reg_no in seen_file_regs:
                duplicate_reasons.append(f"Reg No '{reg_no}' appears multiple times in CSV (First at Row {seen_file_regs[reg_no]}).")
            else:
                seen_file_regs[reg_no] = row_index

        if mob:
            if mob in seen_file_mobiles:
                duplicate_reasons.append(f"Mobile '{mob}' appears multiple times in CSV (First at Row {seen_file_mobiles[mob]}).")
            else:
                seen_file_mobiles[mob] = row_index

        if em:
            if em in seen_file_emails:
                duplicate_reasons.append(f"Email '{em}' appears multiple times in CSV (First at Row {seen_file_emails[em]}).")
            else:
                seen_file_emails[em] = row_index

        # 2. Database duplicates
        if doc_id and doc_id in db_ids:
            duplicate_reasons.append(f"Doctor ID '{doc_id}' already registered with '{db_ids[doc_id]}'.")
        if reg_no and reg_no in db_regs:
            duplicate_reasons.append(f"Registration No '{reg_no}' already belongs to '{db_regs[reg_no]}'.")
        if mob and mob in db_mobiles:
            duplicate_reasons.append(f"Mobile '{mob}' is already registered to '{db_mobiles[mob]}'.")
        if em and em in db_emails:
            duplicate_reasons.append(f"Email '{em}' is already in use by '{db_emails[em]}'.")

        # Determine status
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
            'row_number': row_index,
            'doctor_id': doc_id or f"DOC-ROW{row_index:04d}",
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
        'message': f"Parsed {len(preview_rows)} rows: {valid_count} Valid, {duplicate_count} Duplicate, {invalid_count} Invalid.",
        'total_rows': len(preview_rows),
        'valid_count': valid_count,
        'duplicate_count': duplicate_count,
        'invalid_count': invalid_count,
        'rows': preview_rows
    }

def export_doctors_to_csv(
    doctors: List[Dict[str, Any]],
    filter_label: str = "All Doctors"
) -> bytes:
    """
    Exports a list of doctor objects into CSV bytes with UTF-8-SIG encoding.
    Protects against CSV formula injection.
    """
    output = io.StringIO()
    writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)

    # 1. Header row
    headers = [
        'Doctor ID', 'Doctor Name', 'Gender', 'Date of Birth', 'Mobile Number',
        'Alternate Mobile', 'Email Address', 'Blood Group', 'Registration Number',
        'Medical Council', 'Registration State', 'Qualifications', 'Specialization',
        'Sub-specialization', 'Experience (Years)', 'Designation', 'Department',
        'Hospital Name', 'Branch', 'Room Number', 'Employment Type', 'Joining Date',
        'Consultation Fee (INR)', 'Follow-up Fee (INR)', 'Emergency Fee (INR)',
        'Video Fee (INR)', 'Duration (Mins)', 'Follow-up Validity (Days)',
        'Working Days', 'Morning Start', 'Morning End', 'Evening Start', 'Evening End',
        'Address', 'City', 'District', 'State', 'PIN Code', 'Country',
        'Availability Status', 'Account Status'
    ]
    writer.writerow(headers)

    # 2. Rows
    for d in doctors:
        quals = d.get('qualifications') or []
        if isinstance(quals, list):
            quals_str = ";".join(str(q) for q in quals)
        else:
            quals_str = str(d.get('qualification') or '')

        working_days = d.get('working_days') or []
        if isinstance(working_days, list):
            days_str = ";".join(str(w) for w in working_days)
        else:
            days_str = str(d.get('workingDays') or '')

        row = [
            sanitize_for_csv(d.get('doctorId') or d.get('doctor_id') or d.get('id') or ''),
            sanitize_for_csv(d.get('name') or f"Dr. {d.get('firstName', '')} {d.get('lastName', '')}".strip()),
            sanitize_for_csv(d.get('gender') or 'Male'),
            sanitize_for_csv(d.get('dob') or d.get('date_of_birth') or ''),
            sanitize_for_csv(d.get('mobile') or d.get('mobile_number') or d.get('phone') or ''),
            sanitize_for_csv(d.get('alternateMobile') or d.get('alternate_mobile') or ''),
            sanitize_for_csv(d.get('email') or ''),
            sanitize_for_csv(d.get('bloodGroup') or d.get('blood_group') or ''),
            sanitize_for_csv(d.get('registrationNumber') or d.get('registration_number') or ''),
            sanitize_for_csv(d.get('medicalCouncil') or d.get('medical_council') or ''),
            sanitize_for_csv(d.get('registrationState') or d.get('registration_state') or ''),
            sanitize_for_csv(quals_str),
            sanitize_for_csv(d.get('specialization') or ''),
            sanitize_for_csv(d.get('subSpecialization') or d.get('sub_specialization') or ''),
            sanitize_for_csv(d.get('experienceYears') or d.get('experience_years') or 0),
            sanitize_for_csv(d.get('designation') or ''),
            sanitize_for_csv(d.get('department') or ''),
            sanitize_for_csv(d.get('clinicHospitalName') or d.get('hospital_name') or d.get('clinicName') or ''),
            sanitize_for_csv(d.get('branch') or ''),
            sanitize_for_csv(d.get('roomNumber') or d.get('room_number') or ''),
            sanitize_for_csv(d.get('employmentType') or d.get('employment_type') or 'Full-time'),
            sanitize_for_csv(d.get('joiningDate') or d.get('joining_date') or ''),
            sanitize_for_csv(d.get('generalFee') or d.get('consultation_fee') or 500),
            sanitize_for_csv(d.get('followUpFee') or d.get('follow_up_fee') or 300),
            sanitize_for_csv(d.get('emergencyFee') or d.get('emergency_fee') or 1000),
            sanitize_for_csv(d.get('videoFee') or d.get('video_consultation_fee') or 400),
            sanitize_for_csv(d.get('durationMinutes') or d.get('consultation_duration') or 15),
            sanitize_for_csv(d.get('followUpValidityDays') or d.get('follow_up_validity_days') or 7),
            sanitize_for_csv(days_str),
            sanitize_for_csv(d.get('morningStart') or d.get('morning_start') or '09:00'),
            sanitize_for_csv(d.get('morningEnd') or d.get('morning_end') or '13:00'),
            sanitize_for_csv(d.get('eveningStart') or d.get('evening_start') or '17:00'),
            sanitize_for_csv(d.get('eveningEnd') or d.get('evening_end') or '20:30'),
            sanitize_for_csv(d.get('addressLine1') or d.get('address') or ''),
            sanitize_for_csv(d.get('city') or ''),
            sanitize_for_csv(d.get('district') or ''),
            sanitize_for_csv(d.get('state') or ''),
            sanitize_for_csv(d.get('pincode') or ''),
            sanitize_for_csv(d.get('country') or 'India'),
            sanitize_for_csv(d.get('availabilityStatus') or d.get('availability_status') or 'Available'),
            sanitize_for_csv(d.get('status') or d.get('account_status') or 'Active')
        ]
        writer.writerow(row)

    # Encode with utf-8-sig for Excel compatibility
    csv_str = output.getvalue()
    return csv_str.encode('utf-8-sig')
