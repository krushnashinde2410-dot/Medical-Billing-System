# -*- coding: utf-8 -*-
"""
Aarogyam Medical Billing ERP - Doctor Validation & Data Sanitization Module
Provides comprehensive field-level validation, formula injection protection,
and constraint checking for doctor records.
"""

import re
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

INDIAN_MOBILE_REGEX = re.compile(r'^[6-9]\d{9}$')
EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$')
TIME_REGEX = re.compile(r'^([01]\d|2[0-3]):([0-5]\d)$')
DATE_REGEX = re.compile(r'^\d{4}-\d{2}-\d{2}$')

REQUIRED_FIELDS = [
    'first_name',
    'last_name',
    'registration_number',
    'specialization',
    'department'
]

def clean_mobile_number(val: Any) -> str:
    """Removes country codes, spaces, dashes, and returns standard 10-digit number if valid."""
    if not val:
        return ""
    cleaned = re.sub(r'[\s\-\+\(\)]', '', str(val).strip())
    if cleaned.startswith('91') and len(cleaned) == 12:
        cleaned = cleaned[2:]
    return cleaned

def validate_mobile(mobile: str) -> Tuple[bool, str]:
    if not mobile:
        return True, ""
    cleaned = clean_mobile_number(mobile)
    if not INDIAN_MOBILE_REGEX.match(cleaned):
        return False, f"Invalid Indian mobile number '{mobile}'. Must be a 10-digit number starting with 6, 7, 8, or 9."
    return True, ""

def validate_email(email: str) -> Tuple[bool, str]:
    if not email:
        return True, ""
    e = str(email).strip()
    if not EMAIL_REGEX.match(e):
        return False, f"Invalid email format '{email}'."
    return True, ""

def validate_date(date_str: str, field_name: str = "Date") -> Tuple[bool, str]:
    if not date_str:
        return True, ""
    d = str(date_str).strip()
    if not DATE_REGEX.match(d):
        return False, f"Invalid {field_name} format '{date_str}'. Expected YYYY-MM-DD."
    try:
        datetime.strptime(d, "%Y-%m-%d")
        return True, ""
    except ValueError:
        return False, f"Invalid calendar date '{date_str}' for {field_name}."

def validate_fee(fee_val: Any, field_name: str = "Consultation Fee") -> Tuple[bool, float, str]:
    if fee_val is None or str(fee_val).strip() == "":
        return True, 0.0, ""
    try:
        val = float(fee_val)
        if val < 0:
            return False, 0.0, f"{field_name} cannot be negative ({val})."
        if val > 1000000:
            return False, 0.0, f"{field_name} exceeds maximum allowed value ({val})."
        return True, round(val, 2), ""
    except (ValueError, TypeError):
        return False, 0.0, f"Invalid numeric value for {field_name}: '{fee_val}'."

def validate_experience(exp_val: Any) -> Tuple[bool, int, str]:
    if exp_val is None or str(exp_val).strip() == "":
        return True, 0, ""
    try:
        val = int(float(exp_val))
        if val < 0 or val > 75:
            return False, 0, f"Experience years must be between 0 and 75, got {val}."
        return True, val, ""
    except (ValueError, TypeError):
        return False, 0, f"Invalid integer value for experience_years: '{exp_val}'."

def validate_time(time_str: str, field_name: str = "Time") -> Tuple[bool, str]:
    if not time_str:
        return True, ""
    t = str(time_str).strip()
    if not TIME_REGEX.match(t):
        return False, f"Invalid time format '{time_str}' for {field_name}. Expected HH:MM (24-hour)."
    return True, ""

def sanitize_for_csv(val: Any) -> str:
    """
    Sanitizes string values to prevent CSV formula injection (DDE attacks in Excel/Calc).
    Prepends a single quote if the string begins with =, +, -, @, tab, or carriage return.
    """
    if val is None:
        return ""
    text = str(val).strip()
    if text and text[0] in ('=', '+', '-', '@', '\t', '\r'):
        return f"'{text}"
    return text

def validate_doctor_record(
    record: Dict[str, Any],
    row_num: int = 1
) -> Tuple[bool, List[str], Dict[str, Any]]:
    """
    Performs complete field validation on a normalized doctor dictionary.
    Returns: (is_valid, list_of_error_messages, sanitized_data_dict)
    """
    errors: List[str] = []
    sanitized: Dict[str, Any] = {}

    # 1. Names
    f_name = str(record.get('first_name') or '').strip()
    m_name = str(record.get('middle_name') or '').strip()
    l_name = str(record.get('last_name') or '').strip()

    if not f_name:
        errors.append("First Name is required.")
    if not l_name:
        errors.append("Last Name is required.")

    full_name = f"{f_name} {m_name} {l_name}".strip().replace("  ", " ")
    sanitized['first_name'] = f_name
    sanitized['middle_name'] = m_name
    sanitized['last_name'] = l_name
    sanitized['name'] = f"Dr. {full_name}" if not full_name.startswith("Dr.") else full_name

    # 2. Doctor ID & Registration Number
    doc_id = str(record.get('doctor_id') or record.get('doctorId') or '').strip().upper()
    sanitized['doctor_id'] = doc_id
    sanitized['doctorId'] = doc_id

    reg_no = str(record.get('registration_number') or record.get('registrationNumber') or '').strip().upper()
    if not reg_no:
        errors.append("Medical Council Registration Number is required.")
    sanitized['registration_number'] = reg_no
    sanitized['registrationNumber'] = reg_no

    # 3. Specialization & Department
    spec = str(record.get('specialization') or '').strip()
    if not spec:
        errors.append("Specialization is required.")
    sanitized['specialization'] = spec

    dept = str(record.get('department') or '').strip()
    if not dept:
        errors.append("Clinical Department is required.")
    sanitized['department'] = dept

    # 4. Mobile & Email
    mob = clean_mobile_number(record.get('mobile_number') or record.get('mobile') or record.get('phone') or '')
    if mob:
        ok, err = validate_mobile(mob)
        if not ok: errors.append(err)
    sanitized['mobile_number'] = mob
    sanitized['mobile'] = mob
    sanitized['phone'] = mob

    alt_mob = clean_mobile_number(record.get('alternate_mobile') or record.get('alternateMobile') or '')
    if alt_mob:
        ok, err = validate_mobile(alt_mob)
        if not ok: errors.append(f"Alternate mobile: {err}")
    sanitized['alternate_mobile'] = alt_mob
    sanitized['alternateMobile'] = alt_mob

    em = str(record.get('email') or '').strip().lower()
    if em:
        ok, err = validate_email(em)
        if not ok: errors.append(err)
    sanitized['email'] = em

    # 5. Dates
    dob = str(record.get('date_of_birth') or record.get('dob') or '').strip()
    if dob:
        ok, err = validate_date(dob, "Date of Birth")
        if not ok: errors.append(err)
    sanitized['date_of_birth'] = dob
    sanitized['dob'] = dob

    joining = str(record.get('joining_date') or record.get('joiningDate') or '').strip()
    if joining:
        ok, err = validate_date(joining, "Joining Date")
        if not ok: errors.append(err)
    sanitized['joining_date'] = joining
    sanitized['joiningDate'] = joining

    # 6. Experience & Fees
    ok, exp, err = validate_experience(record.get('experience_years') or record.get('experienceYears') or 0)
    if not ok: errors.append(err)
    sanitized['experience_years'] = exp
    sanitized['experienceYears'] = exp

    ok, c_fee, err = validate_fee(record.get('consultation_fee') or record.get('consultationFee') or 500, "Consultation Fee")
    if not ok: errors.append(err)
    sanitized['consultation_fee'] = c_fee
    sanitized['generalFee'] = c_fee

    ok, f_fee, err = validate_fee(record.get('follow_up_fee') or record.get('followUpFee') or 300, "Follow-up Fee")
    if not ok: errors.append(err)
    sanitized['follow_up_fee'] = f_fee
    sanitized['followUpFee'] = f_fee

    ok, e_fee, err = validate_fee(record.get('emergency_fee') or record.get('emergencyFee') or 1000, "Emergency Fee")
    if not ok: errors.append(err)
    sanitized['emergency_fee'] = e_fee
    sanitized['emergencyFee'] = e_fee

    ok, v_fee, err = validate_fee(record.get('video_consultation_fee') or record.get('videoFee') or 400, "Video Fee")
    if not ok: errors.append(err)
    sanitized['video_consultation_fee'] = v_fee
    sanitized['videoFee'] = v_fee

    try:
        duration = int(record.get('consultation_duration') or record.get('durationMinutes') or 15)
        sanitized['consultation_duration'] = max(5, min(120, duration))
        sanitized['durationMinutes'] = sanitized['consultation_duration']
    except (ValueError, TypeError):
        sanitized['consultation_duration'] = 15
        sanitized['durationMinutes'] = 15

    try:
        val_days = int(record.get('follow_up_validity_days') or record.get('followUpValidityDays') or 7)
        sanitized['follow_up_validity_days'] = max(0, min(90, val_days))
        sanitized['followUpValidityDays'] = sanitized['follow_up_validity_days']
    except (ValueError, TypeError):
        sanitized['follow_up_validity_days'] = 7
        sanitized['followUpValidityDays'] = 7

    # 7. Schedules & Timings
    m_start = str(record.get('morning_start') or record.get('morningStart') or '09:00').strip()
    m_end = str(record.get('morning_end') or record.get('morningEnd') or '13:00').strip()
    e_start = str(record.get('evening_start') or record.get('eveningStart') or '17:00').strip()
    e_end = str(record.get('evening_end') or record.get('eveningEnd') or '20:30').strip()

    for t_val, t_name in [(m_start, "Morning Start"), (m_end, "Morning End"), (e_start, "Evening Start"), (e_end, "Evening End")]:
        if t_val:
            ok, err = validate_time(t_val, t_name)
            if not ok: errors.append(err)

    if m_start and m_end and m_start >= m_end:
        errors.append(f"Morning Start ({m_start}) must be before Morning End ({m_end}).")
    if e_start and e_end and e_start >= e_end:
        errors.append(f"Evening Start ({e_start}) must be before Evening End ({e_end}).")

    sanitized['morning_start'] = m_start
    sanitized['morning_end'] = m_end
    sanitized['evening_start'] = e_start
    sanitized['evening_end'] = e_end

    # 8. Qualifications (list or semicolon-delimited string)
    raw_quals = record.get('qualifications') or record.get('qualification') or ['MBBS']
    if isinstance(raw_quals, str):
        quals_list = [q.strip() for q in re.split(r'[;,]', raw_quals) if q.strip()]
    elif isinstance(raw_quals, list):
        quals_list = [str(q).strip() for q in raw_quals if str(q).strip()]
    else:
        quals_list = ['MBBS']
    sanitized['qualifications'] = quals_list or ['MBBS']
    sanitized['qualification'] = ", ".join(sanitized['qualifications'])

    # 9. Working Days (list or semicolon-delimited string)
    raw_days = record.get('working_days') or record.get('workingDays') or ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    if isinstance(raw_days, str):
        days_list = [d.strip() for d in re.split(r'[;,]', raw_days) if d.strip()]
    elif isinstance(raw_days, list):
        days_list = [str(d).strip() for d in raw_days if str(d).strip()]
    else:
        days_list = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    sanitized['working_days'] = days_list
    sanitized['workingDays'] = days_list

    # 10. Pass-through remaining metadata
    sanitized['gender'] = record.get('gender') or 'Male'
    sanitized['blood_group'] = record.get('blood_group') or record.get('bloodGroup') or ''
    sanitized['bloodGroup'] = sanitized['blood_group']
    sanitized['medical_council'] = record.get('medical_council') or record.get('medicalCouncil') or 'Maharashtra Medical Council'
    sanitized['medicalCouncil'] = sanitized['medical_council']
    sanitized['registration_state'] = record.get('registration_state') or record.get('registrationState') or 'Maharashtra'
    sanitized['registrationState'] = sanitized['registration_state']
    sanitized['sub_specialization'] = record.get('sub_specialization') or record.get('subSpecialization') or ''
    sanitized['subSpecialization'] = sanitized['sub_specialization']
    sanitized['designation'] = record.get('designation') or 'Consultant Physician'
    sanitized['hospital_name'] = record.get('hospital_name') or record.get('clinicHospitalName') or record.get('clinicName') or 'Aarogyam Hospital'
    sanitized['clinicHospitalName'] = sanitized['hospital_name']
    sanitized['clinicName'] = sanitized['hospital_name']
    sanitized['branch'] = record.get('branch') or 'Main Branch'
    sanitized['room_number'] = record.get('room_number') or record.get('roomNumber') or 'OPD-1'
    sanitized['roomNumber'] = sanitized['room_number']
    sanitized['employment_type'] = record.get('employment_type') or record.get('employmentType') or 'Full-time'
    sanitized['employmentType'] = sanitized['employment_type']
    sanitized['address'] = record.get('address') or record.get('addressLine1') or ''
    sanitized['addressLine1'] = sanitized['address']
    sanitized['city'] = record.get('city') or 'Pune'
    sanitized['district'] = record.get('district') or 'Pune'
    sanitized['state'] = record.get('state') or 'Maharashtra'
    sanitized['pincode'] = str(record.get('pincode') or '')
    sanitized['country'] = record.get('country') or 'India'
    sanitized['availability_status'] = record.get('availability_status') or record.get('availabilityStatus') or 'Available'
    sanitized['availabilityStatus'] = sanitized['availability_status']
    sanitized['account_status'] = record.get('account_status') or record.get('accountStatus') or record.get('status') or 'Active'
    sanitized['status'] = sanitized['account_status'].upper()

    return len(errors) == 0, errors, sanitized
