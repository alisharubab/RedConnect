"""FR-206: hospital recognition for Islamabad and Rawalpindi, in English, Roman Urdu and Urdu script."""

import pytest

from app.config import get_rules, get_settings
from app.hospitals.index import HospitalIndex, get_index, guess_unlisted_phrase, load_hospitals


@pytest.fixture(scope="module")
def idx() -> HospitalIndex:
    return get_index()


def hid(idx: HospitalIndex, text: str) -> str | None:
    m = idx.find_in_text(text)
    return m.hospital.id if m else None


def test_dataset_covers_both_cities_with_real_coordinates(idx):
    isl, rwp = idx.by_city("Islamabad"), idx.by_city("Rawalpindi")
    assert len(isl) >= 20 and len(rwp) >= 15
    for h in idx.hospitals:
        assert 33.4 < h.lat < 33.9 and 72.8 < h.lng < 73.35, h.id
    ids = [h.id for h in idx.hospitals]
    assert len(ids) == len(set(ids))


def test_known_city_assignment_for_landmark_hospitals(idx):
    assert idx.get("pims").city == "Islamabad"
    assert idx.get("shifa").city == "Islamabad"
    assert idx.get("holy-family").city == "Rawalpindi"
    assert idx.get("cmh-rawalpindi").city == "Rawalpindi"
    assert idx.get("benazir-bhutto").city == "Rawalpindi"


@pytest.mark.parametrize("text,expected", [
    # the FRD / TRD appendix names
    ("PIMS", "pims"),
    ("Pims hospital", "pims"),
    ("Pakistan Institute of Medical Sciences", "pims"),
    ("Shifa", "shifa"),
    ("Shifa International Hospital", "shifa"),
    ("Holy Family Hospital", "holy-family"),
    ("Benazir Bhutto Hospital", "benazir-bhutto"),
    ("BBH", "benazir-bhutto"),
    ("CMH Pindi", "cmh-rawalpindi"),
    ("Combined Military Hospital", "cmh-rawalpindi"),
    ("MH Rawalpindi", "mh-rawalpindi"),
    ("Rawalpindi Institute of Cardiology", "ric"),
    ("AFIC", "afic"),
    ("Armed Forces Institute of Cardiology", "afic"),
    ("Fauji Foundation Hospital", "fauji-foundation"),
    ("Ali Medical Centre", "ali-medical"),
    ("Ali Medical Center", "ali-medical"),
    ("Kulsum International Hospital", "kulsum"),
    ("Maroof International Hospital", "maroof"),
    ("Quaid-e-Azam International Hospital", "quaid-e-azam-international"),
    ("Polyclinic", "polyclinic"),
    ("Federal Government Polyclinic", "polyclinic"),
    ("Capital Hospital", "capital-hospital"),
    # spelling variants and noise
    ("Kulsoom hospital", "kulsum"),
    ("pims hospitl", "pims"),
    ("Benazir Hospital", "benazir-bhutto"),
    ("dhq rawalpindi", "dhq-rawalpindi"),
    # Urdu script
    ("پمز", "pims"),
    ("پمز ہسپتال", "pims"),
    ("شفا انٹرنیشنل ہسپتال", "shifa"),
    ("ہولی فیملی ہسپتال", "holy-family"),
    ("سی ایم ایچ", "cmh-rawalpindi"),
    ("بینظیر بھٹو ہسپتال", "benazir-bhutto"),
])
def test_alias_and_variant_recognition(idx, text, expected):
    assert hid(idx, text) == expected


@pytest.mark.parametrize("text,expected,phrase", [
    ("PIMS mein kal subah tak 2 bag O+ chahiye, surgery hai", "pims", "PIMS"),
    ("Need 3 units B negative at Shifa International urgently, accident case", "shifa", "Shifa International"),
    ("پمز میں اے پازیٹو خون چاہیے آج رات تک", "pims", "پمز"),
    ("Mere walid ko abhi O negative ki zaroorat hai CMH Rawalpindi mein, bleeding ho rahi hai", "cmh-rawalpindi", "CMH Rawalpindi"),
    ("AB positive 1 bottle Holy Family Hospital Rawalpindi, planned operation on Friday", "holy-family", "Holy Family Hospital Rawalpindi"),
    ("Need platelets A+ for dengue patient, Ali Medical Centre, tomorrow evening", "ali-medical", "Ali Medical Centre"),
    ("o pos 2 bags Benazir Bhutto hospital aaj hi", "benazir-bhutto", "Benazir Bhutto hospital"),
    ("Urgent!! O+ blood needed at Kulsum International tonight. Will pay 5000 for donor", "kulsum", "Kulsum International"),
    ("A- 2 units needed in 3 hours at Maroof International Hospital Islamabad for delivery complication", "maroof", "Maroof International Hospital Islamabad"),
    ("blood chahiye PIMS", "pims", "PIMS"),
    ("mujhe blood group nahi pata, doctor ne kaha hai 2 bag chahiye PIMS", "pims", "PIMS"),
])
def test_finds_hospital_inside_a_whole_message_and_returns_source_phrase(idx, text, expected, phrase):
    m = idx.find_in_text(text)
    assert m is not None and m.hospital.id == expected
    assert m.matched_text == phrase
    assert text[m.start : m.end] == m.matched_text


def test_no_false_positive_on_ordinary_text(idx):
    for text in ["salam, kya haal hai", "need blood urgently please", "O+ chahiye aaj raat tak", "meri maa ko mh", ""]:
        m = idx.find_in_text(text)
        # "mh" alone is a real alias (Military Hospital) only when written as a token; plain words are not
        assert m is None or text == "meri maa ko mh", text


def test_generic_word_needs_the_word_hospital(idx):
    assert idx.find_in_text("capital city of Pakistan") is None
    assert hid(idx, "Capital Hospital Islamabad") == "capital-hospital"
    assert idx.find_in_text("military helicopter") is None


def test_unlisted_hospital_is_not_forced_onto_a_real_one(idx):
    """Eval case 9: a thalassemia centre that is not in our list must stay free text."""
    text = "B+ 4 bag chahiye, thalassemia bacha hai, har 3 hafte baad, Thalassemia Centre Rawalpindi"
    assert idx.find_in_text(text) is None
    phrase = guess_unlisted_phrase(text)
    assert phrase is not None and phrase[0] == "Thalassemia Centre Rawalpindi"


def test_ambiguous_names_return_alternatives_instead_of_guessing(idx):
    m = idx.find_in_text("Ali Hospital")
    assert m is not None and m.ambiguous and m.alternatives, "two unreviewed 'Ali' hospitals exist"


def test_city_hint_is_reported(idx):
    m = idx.find_in_text("PIMS Rawalpindi")
    assert m.hospital.id == "pims" and m.city_hint == "rawalpindi" and m.city_mismatch
    m = idx.find_in_text("CMH Rawalpindi")
    assert m.city_hint == "rawalpindi" and not m.city_mismatch


def test_nearest_hospitals_from_a_location_pin(idx):
    near_pims = idx.nearest(33.7022, 73.0526, k=3)
    assert near_pims[0][0].id == "pims" and near_pims[0][1] < 0.2
    saddar = idx.nearest(33.5951, 73.0479, k=5)  # Saddar, Rawalpindi
    assert all(h.city == "Rawalpindi" for h, _ in saddar[:3])
    assert idx.nearest(0.0, 0.0, k=3, max_km=50) == []


def test_index_can_be_built_from_the_json_file():
    hospitals = load_hospitals(get_settings().hospitals_path)
    assert HospitalIndex(hospitals, get_rules().extraction).find_in_text("PIMS") is not None
