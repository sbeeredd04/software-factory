"""Seed behaviour: tenants. Golden cases run through the command line."""
import pytest


@pytest.mark.feature("S02")
def test_add_tenant(case):
    # seed: tests/test_tenants.py
    case('empty', [], "add-tenant ann 'Ann Archer' --email Ann@Example.com --on 2026-01-01", 0, ['tenant ann added with gate code 100001'])


@pytest.mark.feature("S02")
def test_gate_codes_in_order(case):
    # seed: tests/test_tenants.py
    case('desk', [], "add-tenant dee 'Dee Dunn' --email dee@example.com --on 2026-01-02", 0, ['tenant dee added with gate code 100004'])


@pytest.mark.feature("S02")
def test_tenant_bad_id(case):
    # seed: tests/test_tenants.py
    case('empty', [], "add-tenant Ann 'Ann' --email ann@example.com", 2, "error: bad tenant id: 'Ann'")


@pytest.mark.feature("S02")
def test_tenant_bad_email(case):
    # seed: tests/test_tenants.py
    case('empty', [], "add-tenant ann 'Ann' --email ann-at-example", 2, "error: bad email: 'ann-at-example'")


@pytest.mark.feature("S02")
def test_tenant_bad_phone(case):
    # seed: tests/test_tenants.py
    case('empty', [], "add-tenant ann 'Ann' --email ann@example.com --phone abc", 2, "error: bad phone: 'abc'")


@pytest.mark.feature("S02")
def test_tenant_blank_name(case):
    # seed: tests/test_tenants.py
    case('empty', [], "add-tenant ann '  ' --email ann@example.com", 2, 'error: name must not be blank')


@pytest.mark.feature("S02")
def test_tenant_twice(case):
    # seed: tests/test_tenants.py
    case('desk', [], "add-tenant ann 'Ann Again' --email ann2@example.com --on 2026-01-02", 4, 'error: tenant ann already exists')


@pytest.mark.feature("S02")
def test_tenants_list(case):
    # seed: tests/test_tenants.py
    case('desk', ['move-in A101 ann --on 2026-01-05'], 'tenants', 0, ['ann | Ann Archer | ann@example.com | 1 active', 'bob | Bob Baker | bob@example.com | 0 active', 'cy | Cy Cole | cy@example.com | 0 active'])


@pytest.mark.feature("S02")
def test_tenant_show(case):
    # seed: tests/test_tenants.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-out 1 --on 2026-02-10', 'move-in A102 ann --on 2026-02-11'], 'tenant ann', 0, ['ann | Ann Archer | ann@example.com | 555-0101', 'gate code 100001', 'lease 1 | A101 | 2026-01-05 to 2026-02-10', 'lease 2 | A102 | since 2026-02-11'])


@pytest.mark.feature("S02")
def test_tenant_missing(case):
    # seed: tests/test_tenants.py
    case('desk', [], 'tenant zed', 3, 'error: no tenant zed')


@pytest.mark.feature("S02")
def test_contact_change(case):
    # seed: tests/test_tenants.py
    case('desk', [], 'contact bob --phone 555-0199 --on 2026-01-03', 0, ['tenant bob updated'])


@pytest.mark.feature("S02")
def test_contact_unchanged(case):
    # seed: tests/test_tenants.py
    case('desk', [], 'contact bob --on 2026-01-03', 0, ['tenant bob unchanged'])


@pytest.mark.feature("S02")
def test_contact_shown(case):
    # seed: tests/test_tenants.py
    case('desk', ['contact bob --email BOB@new.example.com --on 2026-01-03'], 'tenant bob', 0, ['bob | Bob Baker | bob@new.example.com | -', 'gate code 100002'])


@pytest.mark.feature("S02")
def test_notes(case):
    # seed: tests/test_tenants.py
    case('desk', ["note ann 'called about the door' --on 2026-01-03", "note ann 'paid by phone' --on 2026-01-04"], 'notes ann', 0, ['2026-01-03 | called about the door', '2026-01-04 | paid by phone'])


@pytest.mark.feature("S02")
def test_no_notes(case):
    # seed: tests/test_tenants.py
    case('desk', [], 'notes ann', 0, ['no notes'])


@pytest.mark.feature("S02")
def test_fixture_tenant(case):
    # seed: tests/test_tenants.py
    case('fixture', [], 'tenant ada-abbot', 0, ['ada-abbot | Ada Abbot | ada.abbot@example.com | 555-1037', 'gate code 100001', 'lease 1 | C303 | since 2025-01-02'])


@pytest.mark.feature("S02")
def test_fixture_tenants(case):
    # seed: tests/test_tenants.py
    case('fixture', [], 'tenants', 0, ['abel-grant | Abel Grant | abel.grant@example.com | 1 active', 'ada-abbot | Ada Abbot | ada.abbot@example.com | 1 active', 'bea-hale | Bea Hale | bea.hale@example.com | 1 active', 'ben-brook | Ben Brook | ben.brook@example.com | 0 active', 'cora-cole | Cora Cole | cora.cole@example.com | 1 active', 'cyd-irwin | Cyd Irwin | cyd.irwin@example.com | 1 active', 'dev-dunn | Dev Dunn | dev.dunn@example.com | 0 active', 'dora-judd | Dora Judd | dora.judd@example.com | 1 active', 'eli-ellis | Eli Ellis | eli.ellis@example.com | 1 active', 'emil-keane | Emil Keane | emil.keane@example.com | 0 active', 'fay-ford | Fay Ford | fay.ford@example.com | 0 active', 'flo-lowe | Flo Lowe | flo.lowe@example.com | 0 active', 'gia-marsh | Gia Marsh | gia.marsh@example.com | 1 active', 'gus-grant | Gus Grant | gus.grant@example.com | 1 active', 'hana-hale | Hana Hale | hana.hale@example.com | 1 active', 'hugo-nash | Hugo Nash | hugo.nash@example.com | 1 active', 'iris-oakes | Iris Oakes | iris.oakes@example.com | 1 active', 'ivo-irwin | Ivo Irwin | ivo.irwin@example.com | 0 active', 'jory-pryce | Jory Pryce | jory.pryce@example.com | 1 active', 'jun-judd | Jun Judd | jun.judd@example.com | 1 active', 'kai-keane | Kai Keane | kai.keane@example.com | 1 active', 'kit-quill | Kit Quill | kit.quill@example.com | 0 active', 'lena-lowe | Lena Lowe | lena.lowe@example.com | 1 active', 'lou-reyes | Lou Reyes | lou.reyes@example.com | 1 active', 'mae-shaw | Mae Shaw | mae.shaw@example.com | 1 active', 'milo-marsh | Milo Marsh | milo.marsh@example.com | 1 active', 'ned-tate | Ned Tate | ned.tate@example.com | 0 active', 'nora-nash | Nora Nash | nora.nash@example.com | 1 active', 'oona-abbot | Oona Abbot | oona.abbot@example.com | 1 active', 'otto-oakes | Otto Oakes | otto.oakes@example.com | 1 active', 'pete-brook | Pete Brook | pete.brook@example.com | 1 active', 'pia-pryce | Pia Pryce | pia.pryce@example.com | 0 active', 'quin-quill | Quin Quill | quin.quill@example.com | 1 active', 'rhea-cole | Rhea Cole | rhea.cole@example.com | 0 active', 'rosa-reyes | Rosa Reyes | rosa.reyes@example.com | 1 active', 'saul-shaw | Saul Shaw | saul.shaw@example.com | 1 active', 'sid-dunn | Sid Dunn | sid.dunn@example.com | 1 active', 'tali-ellis | Tali Ellis | tali.ellis@example.com | 1 active', 'tess-tate | Tess Tate | tess.tate@example.com | 0 active', 'ugo-ford | Ugo Ford | ugo.ford@example.com | 1 active', 'uma-abbot | Uma Abbot | uma.abbot@example.com | 1 active', 'vera-grant | Vera Grant | vera.grant@example.com | 1 active', 'vic-brook | Vic Brook | vic.brook@example.com | 1 active', 'will-hale | Will Hale | will.hale@example.com | 1 active', 'wren-cole | Wren Cole | wren.cole@example.com | 0 active', 'xavi-dunn | Xavi Dunn | xavi.dunn@example.com | 0 active', 'yara-ellis | Yara Ellis | yara.ellis@example.com | 1 active', 'zane-ford | Zane Ford | zane.ford@example.com | 1 active'])


@pytest.mark.feature("S02")
def test_alt_contact(case):
    # seed: tests/test_tenants.py
    case('desk', [], "alt-contact ann 'Al Archer' 555-0111 brother --on 2026-01-02", 0, ['contact 1: Al Archer (brother) for ann'])


@pytest.mark.feature("S02")
def test_alt_contacts_max(case):
    # seed: tests/test_tenants.py
    case('desk', ["alt-contact ann 'Al Archer' 555-0111 brother --on 2026-01-02", "alt-contact ann 'Amy Archer' 555-0112 sister --on 2026-01-02"], "alt-contact ann 'Abe Archer' 555-0113 father --on 2026-01-02", 4, 'error: ann already has 2 contacts')


@pytest.mark.feature("S02")
def test_merge_tenants(case):
    # seed: tests/test_tenants.py
    case('desk', ['move-in A101 bob --on 2026-01-05'], 'merge-tenants ann bob --on 2026-01-10', 0, ['merged bob into ann (2 records)'])


@pytest.mark.feature("S02")
def test_merge_self(case):
    # seed: tests/test_tenants.py
    case('desk', [], 'merge-tenants ann ann --on 2026-01-10', 4, 'error: cannot merge a tenant into itself')


@pytest.mark.feature("S02")
def test_merged_gate_code_dead(case):
    # seed: tests/test_tenants.py
    case('desk', ['move-in A101 bob --on 2026-01-05', 'merge-tenants ann bob --on 2026-01-10'], 'gate 100002 --on 2026-01-11', 0, ['denied: unknown code'])


@pytest.mark.feature("S02")
def test_merged_leases_move(case):
    # seed: tests/test_tenants.py
    case('desk', ['move-in A101 bob --on 2026-01-05', 'merge-tenants ann bob --on 2026-01-10'], 'tenant ann', 0, ['ann | Ann Archer | ann@example.com | 555-0101', 'gate code 100001', 'lease 1 | A101 | since 2026-01-05'])


@pytest.mark.feature("S02")
def test_id_check(case):
    # seed: tests/test_tenants.py
    case('desk', [], 'id-check ann --kind license --last4 1234 --on 2026-01-02', 0, ['ann: license ending 1234 checked'])


@pytest.mark.feature("S02")
def test_find_by_list_tenants_after_merge(case):
    # seed: tests/test_tenants.py
    case('desk', ['merge-tenants ann bob --on 2026-01-10'], 'tenants', 0, ['ann | Ann Archer | ann@example.com | 0 active', 'cy | Cy Cole | cy@example.com | 0 active'])
