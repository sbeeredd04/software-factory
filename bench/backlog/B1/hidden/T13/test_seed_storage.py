"""Seed behaviour: storage. Golden cases run through the command line."""
import pytest


@pytest.mark.feature("S11")
def test_fresh_db_has_no_units(case):
    # seed: tests/test_storage.py
    case('empty', [], 'units', 0, ['no units'])


@pytest.mark.feature("S11")
def test_doctor_fixture(case):
    # seed: tests/test_storage.py
    case('fixture', [], 'doctor', 0, ['ok'])


@pytest.mark.feature("S11")
def test_export_tenants(case):
    # seed: tests/test_storage.py
    case('fixture', [], 'export-tenants {tmp}/t.csv', 0, ['exported 48 tenants'])


@pytest.mark.feature("S11")
def test_export_units(case):
    # seed: tests/test_storage.py
    case('fixture', [], 'export-units', 0, ['id,size,dims,rate,climate,status', 'A101,S,5x5,45.00,no,occupied', 'A102,S,5x5,45.00,no,occupied', 'A103,S,5x5,45.00,no,available', 'A104,S,5x5,45.00,no,available', 'A105,S,5x5,45.00,no,available', 'A106,S,5x5,45.00,no,available', 'A107,S,5x5,45.00,no,occupied', 'A108,S,5x5,45.00,no,occupied', 'A109,M,5x10,89.00,no,available', 'A110,M,5x10,89.00,no,occupied', 'A111,M,5x10,89.00,no,available', 'A112,M,5x10,89.00,no,occupied', 'A113,M,5x10,89.00,no,available', 'A114,M,5x10,89.00,no,occupied', 'A115,M,5x10,89.00,no,occupied', 'A116,M,5x10,89.00,no,occupied', 'A117,M,5x10,89.00,no,occupied', 'A118,M,5x10,89.00,no,available', 'B201,L,10x10,139.00,yes,occupied', 'B202,L,10x10,139.00,yes,occupied', 'B203,L,10x10,139.00,yes,available', 'B204,L,10x10,139.00,yes,available', 'B205,L,10x10,139.00,yes,available', 'B206,L,10x10,139.00,yes,occupied', 'B207,L,10x10,139.00,yes,occupied', 'B208,L,10x10,139.00,yes,occupied', 'B209,L,10x10,139.00,yes,available', 'B210,L,10x10,139.00,yes,occupied', 'B211,L,10x10,139.00,yes,occupied', 'B212,L,10x10,139.00,yes,occupied', 'B213,M,5x10,89.00,yes,occupied', 'B214,M,5x10,89.00,yes,occupied', 'B215,M,5x10,89.00,yes,occupied', 'B216,M,5x10,89.00,yes,occupied', 'B217,M,5x10,89.00,yes,occupied', 'B218,M,5x10,89.00,yes,available', 'C301,L,10x15,165.00,no,occupied', 'C302,L,10x15,165.00,no,available', 'C303,L,10x15,165.00,no,occupied', 'C304,L,10x15,165.00,no,occupied', 'C305,L,10x15,165.00,no,available', 'C306,L,10x15,165.00,no,available', 'C307,L,10x15,165.00,no,occupied', 'C308,L,10x15,165.00,no,occupied', 'C309,XL,10x20,210.00,no,occupied', 'C310,XL,10x20,210.00,no,occupied', 'C311,XL,10x20,210.00,no,occupied', 'C312,XL,10x20,210.00,no,occupied', 'C313,XL,10x20,210.00,no,available', 'C314,XL,10x20,210.00,no,occupied', 'C315,XL,10x30,295.00,no,occupied', 'C316,XL,10x30,295.00,no,available', 'C317,XL,10x30,295.00,no,occupied'])


@pytest.mark.feature("S11")
def test_export_leases(case):
    # seed: tests/test_storage.py
    case('fixture', [], 'export-leases --on 2026-03-10', 0, ['id,unit_id,tenant_id,start_on,end_on,rate,insurance_plan,promo_code', '1,C303,ada-abbot,2025-01-02,,165.00,p10000,OPEN25', '2,C302,ben-brook,2025-01-03,2026-02-24,165.00,p5000,SPRING10', '3,C309,cora-cole,2025-01-05,,210.00,,', '4,B218,dev-dunn,2025-01-06,2026-02-04,89.00,p10000,OPEN25', '5,B204,eli-ellis,2025-01-08,2025-10-21,125.00,p10000,OPEN25', '6,C316,fay-ford,2025-01-09,2025-08-09,295.00,p5000,OPEN25', '7,B216,gus-grant,2025-01-11,,89.00,p10000,OPEN25', '8,C308,hana-hale,2025-01-12,,165.00,,', '9,B217,ivo-irwin,2025-01-15,2025-07-14,85.00,,OPEN25', '10,B213,jun-judd,2025-01-16,,85.00,,', '11,C313,kai-keane,2025-01-17,2025-08-14,210.00,,OPEN25', '12,A117,lena-lowe,2025-01-19,,75.00,p2000,OPEN25', '13,C301,milo-marsh,2025-01-22,,165.00,,', '14,B212,nora-nash,2025-01-25,2025-07-17,125.00,,OPEN25', '15,B215,otto-oakes,2025-01-26,,85.00,p2000,OPEN25', '16,A111,pia-pryce,2025-01-27,2025-05-02,75.00,p2000,SPRING10', '17,C315,quin-quill,2025-01-29,,295.00,,SPRING10', '18,B210,rosa-reyes,2025-01-30,,125.00,p5000,', '19,B206,saul-shaw,2025-01-31,,125.00,p10000,', '20,B211,tess-tate,2025-02-01,2025-05-24,125.00,p5000,OPEN25', '21,A115,uma-abbot,2025-02-03,,75.00,p10000,SPRING10', '22,C314,vic-brook,2025-02-04,,210.00,,OPEN25', '23,B208,wren-cole,2025-02-07,2025-04-07,125.00,p2000,OPEN25', '24,B205,xavi-dunn,2025-02-09,2025-07-23,125.00,p5000,OPEN25', '25,A108,yara-ellis,2025-02-12,2025-08-19,45.00,p5000,OPEN25', '26,A107,zane-ford,2025-02-14,,45.00,p2000,OPEN25', '27,A116,abel-grant,2025-02-20,2025-09-07,75.00,,OPEN25', '28,C307,bea-hale,2025-02-22,,165.00,p5000,OPEN25', '29,C312,cyd-irwin,2025-02-23,,210.00,p2000,SPRING10', '30,C317,dora-judd,2025-02-24,2025-09-05,295.00,,OPEN25', '31,B203,emil-keane,2025-02-25,2026-03-07,125.00,,OPEN25', '32,A104,flo-lowe,2025-02-28,2025-09-18,45.00,p5000,OPEN25', '33,A106,gia-marsh,2025-03-27,2025-11-09,45.00,,OPEN25', '34,B207,hugo-nash,2025-03-28,,125.00,p5000,', '35,A112,iris-oakes,2025-03-29,,75.00,,OPEN25', '36,C311,jory-pryce,2025-04-08,,210.00,,', '37,C306,kit-quill,2025-04-09,2025-07-26,165.00,,SPRING10', '38,B208,lou-reyes,2025-04-11,,125.00,p10000,SPRING10', '39,A103,mae-shaw,2025-04-15,2025-07-14,45.00,,SPRING10', '40,B209,ned-tate,2025-04-16,2026-03-06,125.00,,FRIEND15', '41,C304,oona-abbot,2025-04-18,,165.00,,', '42,A114,pete-brook,2025-04-23,2025-12-12,75.00,,', '43,A105,wren-cole,2025-04-26,2026-02-26,45.00,,', '44,C305,rhea-cole,2025-04-27,2025-11-22,165.00,,', '45,B214,sid-dunn,2025-04-29,,85.00,p2000,', '46,A109,pia-pryce,2025-05-08,2025-12-24,75.00,p10000,', '47,A110,tali-ellis,2025-05-17,,75.00,p2000,', '48,B201,ugo-ford,2025-05-18,,125.00,p2000,', '49,A101,vera-grant,2025-05-31,,45.00,,SPRING10', '50,B211,will-hale,2025-06-03,,125.00,p5000,', '51,A103,ivo-irwin,2025-07-24,2026-02-19,45.00,p5000,', '52,A113,xavi-dunn,2025-09-10,2026-01-22,89.00,p10000,', '53,A116,mae-shaw,2025-09-21,,89.00,p5000,', '54,B202,dora-judd,2025-10-02,,139.00,p5000,', '55,C317,abel-grant,2025-10-04,,295.00,p10000,', '56,A108,kai-keane,2025-10-05,,45.00,,', '57,C306,flo-lowe,2025-10-09,2026-02-07,165.00,,', '58,A102,nora-nash,2025-11-08,,45.00,p2000,', '59,B217,gia-marsh,2025-11-22,,89.00,p2000,', '60,C316,kit-quill,2025-12-16,2026-03-10,295.00,p2000,', '61,B212,yara-ellis,2025-12-19,,139.00,,', '62,C310,eli-ellis,2026-01-02,,210.00,p2000,', '63,A114,pete-brook,2026-01-18,,89.00,,'])


@pytest.mark.feature("S11", "T03")
def test_dump_json(case):
    # seed: tests/test_storage.py
    # rule: T03.R1
    case('desk', [], 'dump {tmp}/d.json', 0, ['dumped 18 rows'])


@pytest.mark.feature("S11")
def test_import_units_missing(case):
    # seed: tests/test_storage.py
    case('empty', [], 'import-units {tmp}/none.csv', 2, 'error: no file {tmp}/none.csv')


@pytest.mark.feature("S11")
def test_import_tenants_missing(case):
    # seed: tests/test_storage.py
    case('empty', [], 'import-tenants {tmp}/none.csv', 2, 'error: no file {tmp}/none.csv')


@pytest.mark.feature("S11")
def test_backup(case):
    # seed: tests/test_storage.py
    case('desk', [], 'backup {tmp}/b.db', 0, ['backup written to {tmp}/b.db'])


@pytest.mark.feature("S11")
def test_settings(case):
    # seed: tests/test_storage.py
    case('fixture', [], 'settings', 0, ['facility_name | Harbor Lane Storage', 'facility_phone | 555-0100', 'office_email | -', 'office_hours | -'])


@pytest.mark.feature("S11")
def test_doctor_desk(case):
    # seed: tests/test_storage.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20'], 'doctor', 0, ['ok'])
