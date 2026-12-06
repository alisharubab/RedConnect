from app.privacy import mask_phone, normalize_phone, phone_for_viewer, redact_phones


def test_normalize_phone_formats():
    for raw in ("03001234567", "+923001234567", "923001234567", "0300-1234567", "0300 123 4567", "3001234567", "00923001234567"):
        assert normalize_phone(raw) == "+923001234567", raw


def test_normalize_rejects_non_mobile():
    for raw in ("", "12345", "+14155550123", "0511234567", "abc"):
        assert normalize_phone(raw) is None, raw


def test_mask_phone_hides_number_keeps_shape():
    masked = mask_phone("+923001234567")
    assert masked == "+92 3** *** *67"
    assert "1234" not in masked and "300" not in masked
    assert mask_phone(None) is None


def test_viewer_sees_raw_phone_only_when_revealed():
    assert phone_for_viewer("+923001234567", revealed=True) == "+923001234567"
    assert phone_for_viewer("+923001234567", revealed=False) == "+92 3** *** *67"


def test_redact_phones_for_logs_and_traces():
    text = "call me on 0300-1234567 or +923211234567 please"
    out = redact_phones(text)
    assert "1234567" not in out and "3211234567" not in out
    assert out.count("+92***") == 2 and "67" in out
