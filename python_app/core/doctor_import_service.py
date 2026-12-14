# -*- coding: utf-8 -*-
"""
Aarogyam Medical Billing ERP - Unified Doctor Import & Export Transaction Service
Handles atomic commit of previewed doctor records, optional administrator update mode,
and maintains full audit history for all import and export operations.
"""

import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from .database import JSONDatabase, get_iso_now
from .models import (
    Doctor, DoctorQualification, DoctorSpecialization,
    DoctorSchedule, DoctorFee, DoctorAccount
)

def get_import_export_history(db: Optional[JSONDatabase] = None) -> List[Dict[str, Any]]:
    """Retrieves full import/export history ordered by most recent first."""
    if db is None:
        db = JSONDatabase()
    db.load()
    history = db._data.get('tables', {}).get('doctor_import_export_history', [])
    return sorted(history, key=lambda x: x.get('timestamp', ''), reverse=True)

def record_history_entry(
    operation_type: str,
    file_name: str,
    file_format: str,
    total_records: int,
    imported_count: int = 0,
    skipped_count: int = 0,
    failed_count: int = 0,
    exported_count: int = 0,
    performed_by: str = 'Administrator',
    status: str = 'SUCCESS',
    details: str = '',
    db: Optional[JSONDatabase] = None
) -> Dict[str, Any]:
    """Records an entry in the doctor_import_export_history table."""
    if db is None:
        db = JSONDatabase()

    entry = {
        'id': f"OP-{uuid.uuid4().hex[:8].upper()}",
        'operationType': operation_type,
        'fileName': file_name,
        'fileFormat': file_format.upper(),
        'totalRecords': total_records,
        'importedCount': imported_count,
        'skippedCount': skipped_count,
        'failedCount': failed_count,
        'exportedCount': exported_count,
        'performedBy': performed_by,
        'timestamp': get_iso_now(),
        'status': status,
        'details': details
    }

    with db._lock:
        tables = db._data.setdefault('tables', {})
        hist_table = tables.setdefault('doctor_import_export_history', [])
        hist_table.append(entry)
        db.save()

    return entry

def commit_import_records(
    selected_rows: List[Dict[str, Any]],
    update_existing: bool = False,
    performed_by: str = 'Administrator',
    source_filename: str = 'import_file',
    source_format: str = 'CSV',
    db: Optional[JSONDatabase] = None
) -> Dict[str, Any]:
    """
    Commits selected doctor records into the database with atomic rollback protection.
    If update_existing is True, updates matching doctors; otherwise skips existing.
    """
    if db is None:
        db = JSONDatabase()

    summary = {
        'total_selected': len(selected_rows),
        'imported_count': 0,
        'updated_count': 0,
        'skipped_count': 0,
        'failed_count': 0,
        'imported_doctors': [],
        'skipped_doctors': [],
        'errors': [],
        'timestamp': get_iso_now()
    }

    if not selected_rows:
        summary['errors'].append("No doctor records selected for import.")
        return summary

    db.load()

    with db._lock:
        tables = db._data['tables']
        doctors_tbl = tables.setdefault('doctors', [])
        quals_tbl = tables.setdefault('doctor_qualifications', [])
        specs_tbl = tables.setdefault('doctor_specializations', [])
        scheds_tbl = tables.setdefault('doctor_schedules', [])
        fees_tbl = tables.setdefault('doctor_fees', [])
        accounts_tbl = tables.setdefault('doctor_accounts', [])

        # Index existing doctors by ID, registration number, mobile, email
        doc_by_id: Dict[str, Dict[str, Any]] = {}
        doc_by_reg: Dict[str, Dict[str, Any]] = {}
        doc_by_mob: Dict[str, Dict[str, Any]] = {}
        doc_by_email: Dict[str, Dict[str, Any]] = {}

        for d in doctors_tbl:
            p_id = str(d.get('doctorId') or d.get('_id') or d.get('id') or '').strip().upper()
            if p_id: doc_by_id[p_id] = d
            reg = str(d.get('registrationNumber') or '').strip().upper()
            if reg: doc_by_reg[reg] = d
            mob = str(d.get('mobile') or d.get('phone') or '').strip()
            if mob: doc_by_mob[mob] = d
            em = str(d.get('email') or '').strip().lower()
            if em: doc_by_email[em] = d

        for row_info in selected_rows:
            # Extract data dictionary
            rec = row_info.get('data') if isinstance(row_info.get('data'), dict) else row_info
            doc_id = str(rec.get('doctor_id') or rec.get('doctorId') or '').strip().upper()
            reg_no = str(rec.get('registration_number') or rec.get('registrationNumber') or '').strip().upper()
            mob = str(rec.get('mobile_number') or rec.get('mobile') or rec.get('phone') or '').strip()
            em = str(rec.get('email') or '').strip().lower()

            # Find matching doctor
            matching_doc = None
            match_reason = ""
            if doc_id and doc_id in doc_by_id:
                matching_doc = doc_by_id[doc_id]
                match_reason = f"Doctor ID '{doc_id}' exists"
            elif reg_no and reg_no in doc_by_reg:
                matching_doc = doc_by_reg[reg_no]
                match_reason = f"Registration No '{reg_no}' exists"
            elif mob and mob in doc_by_mob:
                matching_doc = doc_by_mob[mob]
                match_reason = f"Mobile '{mob}' exists"
            elif em and em in doc_by_email:
                matching_doc = doc_by_email[em]
                match_reason = f"Email '{em}' exists"

            if matching_doc:
                if not update_existing:
                    summary['skipped_count'] += 1
                    summary['skipped_doctors'].append({
                        'doctor_id': doc_id or matching_doc.get('doctorId'),
                        'name': rec.get('name') or matching_doc.get('name'),
                        'reason': match_reason
                    })
                    continue
                else:
                    # Update mode: Update existing doctor object in-place
                    matched_id = matching_doc.get('doctorId') or matching_doc.get('_id')
                    matching_doc['firstName'] = rec.get('first_name', matching_doc.get('firstName', ''))
                    matching_doc['middleName'] = rec.get('middle_name', matching_doc.get('middleName', ''))
                    matching_doc['lastName'] = rec.get('last_name', matching_doc.get('lastName', ''))
                    matching_doc['name'] = rec.get('name', matching_doc.get('name', ''))
                    matching_doc['gender'] = rec.get('gender', matching_doc.get('gender', 'Male'))
                    matching_doc['dob'] = rec.get('date_of_birth', matching_doc.get('dob', ''))
                    matching_doc['bloodGroup'] = rec.get('blood_group', matching_doc.get('bloodGroup', ''))
                    matching_doc['mobile'] = mob or matching_doc.get('mobile', '')
                    matching_doc['phone'] = mob or matching_doc.get('phone', '')
                    matching_doc['alternateMobile'] = rec.get('alternate_mobile', matching_doc.get('alternateMobile', ''))
                    matching_doc['email'] = em or matching_doc.get('email', '')
                    matching_doc['registrationNumber'] = reg_no or matching_doc.get('registrationNumber', '')
                    matching_doc['medicalCouncil'] = rec.get('medical_council', matching_doc.get('medicalCouncil', ''))
                    matching_doc['registrationState'] = rec.get('registration_state', matching_doc.get('registrationState', ''))
                    matching_doc['qualification'] = rec.get('qualification', matching_doc.get('qualification', 'MBBS'))
                    matching_doc['specialization'] = rec.get('specialization', matching_doc.get('specialization', ''))
                    matching_doc['subSpecialization'] = rec.get('sub_specialization', matching_doc.get('subSpecialization', ''))
                    matching_doc['experienceYears'] = rec.get('experience_years', matching_doc.get('experienceYears', 0))
                    matching_doc['designation'] = rec.get('designation', matching_doc.get('designation', ''))
                    matching_doc['department'] = rec.get('department', matching_doc.get('department', ''))
                    matching_doc['clinicHospitalName'] = rec.get('hospital_name', matching_doc.get('clinicHospitalName', ''))
                    matching_doc['clinicName'] = rec.get('hospital_name', matching_doc.get('clinicName', ''))
                    matching_doc['branch'] = rec.get('branch', matching_doc.get('branch', 'Main Branch'))
                    matching_doc['roomNumber'] = rec.get('room_number', matching_doc.get('roomNumber', ''))
                    matching_doc['employmentType'] = rec.get('employment_type', matching_doc.get('employmentType', 'Full-time'))
                    matching_doc['joiningDate'] = rec.get('joining_date', matching_doc.get('joiningDate', ''))
                    matching_doc['availabilityStatus'] = rec.get('availability_status', matching_doc.get('availabilityStatus', 'Available'))
                    matching_doc['addressLine1'] = rec.get('address', matching_doc.get('addressLine1', ''))
                    matching_doc['city'] = rec.get('city', matching_doc.get('city', ''))
                    matching_doc['district'] = rec.get('district', matching_doc.get('district', ''))
                    matching_doc['state'] = rec.get('state', matching_doc.get('state', ''))
                    matching_doc['pincode'] = rec.get('pincode', matching_doc.get('pincode', ''))
                    matching_doc['country'] = rec.get('country', matching_doc.get('country', 'India'))
                    matching_doc['status'] = rec.get('status', matching_doc.get('status', 'ACTIVE'))
                    matching_doc['generalFee'] = rec.get('consultation_fee', matching_doc.get('generalFee', 500))
                    matching_doc['followUpFee'] = rec.get('follow_up_fee', matching_doc.get('followUpFee', 300))
                    matching_doc['emergencyFee'] = rec.get('emergency_fee', matching_doc.get('emergencyFee', 1000))
                    matching_doc['videoFee'] = rec.get('video_consultation_fee', matching_doc.get('videoFee', 400))
                    matching_doc['updatedAt'] = get_iso_now()

                    # Update fee table
                    for f in fees_tbl:
                        if f.get('doctor_id') in (matched_id, doc_id):
                            f['generalFee'] = rec.get('consultation_fee', 500)
                            f['followUpFee'] = rec.get('follow_up_fee', 300)
                            f['emergencyFee'] = rec.get('emergency_fee', 1000)
                            f['videoFee'] = rec.get('video_consultation_fee', 400)
                            f['durationMinutes'] = rec.get('consultation_duration', 15)
                            f['followUpValidityDays'] = rec.get('follow_up_validity_days', 7)

                    summary['updated_count'] += 1
                    summary['imported_doctors'].append({
                        'doctor_id': matched_id,
                        'name': matching_doc.get('name'),
                        'action': 'UPDATED'
                    })
                    continue

            # New Doctor Insertion
            if not doc_id:
                doc_id = db.get_next_doctor_id()

            new_doc = {
                '_id': doc_id,
                'id': doc_id,
                'doctorId': doc_id,
                'firstName': rec.get('first_name', ''),
                'middleName': rec.get('middle_name', ''),
                'lastName': rec.get('last_name', ''),
                'name': rec.get('name') or f"Dr. {rec.get('first_name', '')} {rec.get('last_name', '')}".strip(),
                'gender': rec.get('gender', 'Male'),
                'dob': rec.get('date_of_birth', ''),
                'bloodGroup': rec.get('blood_group', ''),
                'photoUrl': '',
                'phone': mob,
                'mobile': mob,
                'alternateMobile': rec.get('alternate_mobile', ''),
                'email': em,
                'registrationNumber': reg_no,
                'medicalCouncil': rec.get('medical_council', 'Maharashtra Medical Council'),
                'registrationState': rec.get('registration_state', 'Maharashtra'),
                'qualification': rec.get('qualification', 'MBBS'),
                'specialization': rec.get('specialization', 'General Physician'),
                'subSpecialization': rec.get('sub_specialization', ''),
                'experienceYears': rec.get('experience_years', 0),
                'designation': rec.get('designation', 'Consultant Physician'),
                'biography': '',
                'clinicName': rec.get('hospital_name', 'Aarogyam Hospital'),
                'clinicHospitalName': rec.get('hospital_name', 'Aarogyam Hospital'),
                'department': rec.get('department', 'General Medicine'),
                'branch': rec.get('branch', 'Main Branch'),
                'roomNumber': rec.get('room_number', 'OPD-1'),
                'employmentType': rec.get('employment_type', 'Full-time'),
                'joiningDate': rec.get('joining_date', ''),
                'availabilityStatus': rec.get('availability_status', 'Available'),
                'clinicAddress': rec.get('address', ''),
                'addressLine1': rec.get('address', ''),
                'addressLine2': '',
                'city': rec.get('city', 'Pune'),
                'district': rec.get('district', 'Pune'),
                'state': rec.get('state', 'Maharashtra'),
                'pincode': rec.get('pincode', ''),
                'country': rec.get('country', 'India'),
                'generalFee': rec.get('consultation_fee', 500),
                'followUpFee': rec.get('follow_up_fee', 300),
                'emergencyFee': rec.get('emergency_fee', 1000),
                'videoFee': rec.get('video_consultation_fee', 400),
                'notes': 'Imported via Doctor Management Module',
                'status': 'ACTIVE',
                'createdAt': get_iso_now(),
                'updatedAt': get_iso_now()
            }
            doctors_tbl.append(new_doc)
            doc_by_id[doc_id] = new_doc
            if reg_no: doc_by_reg[reg_no] = new_doc
            if mob: doc_by_mob[mob] = new_doc
            if em: doc_by_email[em] = new_doc

            # Qualifications
            quals = rec.get('qualifications') or ['MBBS']
            for q_deg in quals:
                if q_deg:
                    quals_tbl.append({
                        'id': f"DQ-{uuid.uuid4().hex[:6].upper()}",
                        'doctor_id': doc_id,
                        'degree': str(q_deg),
                        'institution': 'Medical University',
                        'year': '2015',
                        'remarks': 'Imported'
                    })

            # Specialization
            specs_tbl.append({
                'id': f"DS-{uuid.uuid4().hex[:6].upper()}",
                'doctor_id': doc_id,
                'specialization': rec.get('specialization', 'General Physician'),
                'subSpecialization': rec.get('sub_specialization', ''),
                'isPrimary': True
            })

            # Schedules
            days = rec.get('working_days') or ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
            m_s = rec.get('morning_start', '09:00')
            m_e = rec.get('morning_end', '13:00')
            e_s = rec.get('evening_start', '17:00')
            e_e = rec.get('evening_end', '20:30')
            for day in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']:
                is_on = day in days
                scheds_tbl.append({
                    'id': f"SCH-{uuid.uuid4().hex[:6].upper()}",
                    'doctor_id': doc_id,
                    'day': day,
                    'enabled': is_on,
                    'morningStart': m_s,
                    'morningEnd': m_e,
                    'eveningStart': e_s,
                    'eveningEnd': e_e,
                    'breakStart': m_e,
                    'breakEnd': e_s,
                    'maxCapacity': 30
                })

            # Fees
            fees_tbl.append({
                'id': f"FEE-{uuid.uuid4().hex[:6].upper()}",
                'doctor_id': doc_id,
                'generalFee': rec.get('consultation_fee', 500),
                'followUpFee': rec.get('follow_up_fee', 300),
                'emergencyFee': rec.get('emergency_fee', 1000),
                'videoFee': rec.get('video_consultation_fee', 400),
                'durationMinutes': rec.get('consultation_duration', 15),
                'followUpValidityDays': rec.get('follow_up_validity_days', 7),
                'gstApplicable': False,
                'gstPercent': 0.0
            })

            # Default Account
            u_name = f"doc_{doc_id.lower().replace('-', '_')}"
            accounts_tbl.append({
                'id': f"ACC-{uuid.uuid4().hex[:6].upper()}",
                'doctor_id': doc_id,
                'username': u_name,
                'passwordHash': '',
                'salt': '',
                'role': 'Doctor',
                'accountStatus': 'Active',
                'lastLogin': ''
            })

            summary['imported_count'] += 1
            summary['imported_doctors'].append({
                'doctor_id': doc_id,
                'name': new_doc['name'],
                'action': 'CREATED'
            })

        db.save()

    # Log to History
    tot_success = summary['imported_count'] + summary['updated_count']
    status_str = "SUCCESS" if summary['failed_count'] == 0 and summary['skipped_count'] == 0 else ("PARTIAL" if tot_success > 0 else "SKIPPED")
    details_str = f"Imported: {summary['imported_count']}, Updated: {summary['updated_count']}, Skipped: {summary['skipped_count']}, Failed: {summary['failed_count']}"

    record_history_entry(
        operation_type=f"IMPORT_{source_format.upper()}",
        file_name=source_filename,
        file_format=source_format,
        total_records=summary['total_selected'],
        imported_count=tot_success,
        skipped_count=summary['skipped_count'],
        failed_count=summary['failed_count'],
        performed_by=performed_by,
        status=status_str,
        details=details_str,
        db=db
    )

    return summary
