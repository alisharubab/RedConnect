"""Writes extraction_cases.jsonl. Reference time: Sunday 2026-12-06 14:00 PKT (TRD appendix B).
Cases 1-13 are the TRD appendix. Add every failure found in testing as a new case."""
import json
import pathlib

C = []
def case(text, **e):
    e.setdefault("payment", False)
    e.setdefault("recurring", False)
    e.setdefault("intent", "new_request")
    e.setdefault("asks", None)
    C.append({"id": len(C) + 1, "text": text, "expect": e})

# --- TRD appendix B, cases 1-13
case("PIMS mein kal subah tak 2 bag O+ chahiye, surgery hai", blood_group="O+", units=2, hospital="pims", urgency="urgent", needed_by_date="2026-12-07", needed_by_hour=9)
case("Need 3 units B negative at Shifa International urgently, accident case", blood_group="B-", units=3, hospital="shifa", urgency="critical")
case("پمز میں اے پازیٹو خون چاہیے آج رات تک", blood_group="A+", units=1, hospital="pims", urgency="urgent", needed_by_date="2026-12-06")
case("blood chahiye PIMS", blood_group=None, units=None, hospital="pims", asks="blood_group")
case("AB positive 1 bottle Holy Family Hospital Rawalpindi, planned operation on Friday", blood_group="AB+", units=1, hospital="holy-family", urgency="planned", needed_by_date="2026-12-11")
case("Mere walid ko abhi O negative ki zaroorat hai CMH Rawalpindi mein, bleeding ho rahi hai", blood_group="O-", units=1, hospital="cmh-rawalpindi", urgency="critical", needed_by_date="2026-12-06")
case("Need platelets A+ for dengue patient, Ali Medical Centre, tomorrow evening", blood_group="A+", units=1, hospital="ali-medical", urgency="urgent", component="platelets")
case("o pos 2 bags Benazir Bhutto hospital aaj hi", blood_group="O+", units=2, hospital="benazir-bhutto", urgency="urgent", needed_by_date="2026-12-06")
case("B+ 4 bag chahiye, thalassemia bacha hai, har 3 hafte baad, Thalassemia Centre Rawalpindi", blood_group="B+", units=4, hospital="unlisted", urgency="planned", recurring=True)
case("Urgent!! O+ blood needed at Kulsum International tonight. Will pay 5000 for donor", blood_group="O+", units=1, hospital="kulsum", payment=True)
case("mujhe blood group nahi pata, doctor ne kaha hai 2 bag chahiye PIMS", blood_group=None, units=2, hospital="pims", asks="blood_group")
case("A- 2 units needed in 3 hours at Maroof International Hospital Islamabad for delivery complication", blood_group="A-", units=2, hospital="maroof", urgency="critical", needed_by_date="2026-12-06", needed_by_hour=17)
case("salam, kya haal hai", intent="other", blood_group=None, units=None, hospital=None)
# --- more cases: noisy typing, mixed scripts, Urdu script, wrong-looking inputs, other intents
case("Urgent! need AB- 2 bags at Holy Family Rawalpindi tonight", blood_group="AB-", units=2, hospital="holy-family", urgency="urgent", needed_by_date="2026-12-06")
case("بی پازیٹو خون شفا انٹرنیشنل ہسپتال میں کل صبح چاہیے", blood_group="B+", units=1, hospital="shifa", urgency="urgent", needed_by_date="2026-12-07")
case("oo positive chahiye PIMS", blood_group=None, units=None, hospital="pims", asks="blood_group")
case("O++ 2 bag chahiye CMH", blood_group=None, units=2, hospital="cmh-rawalpindi", asks="blood_group")
case("need A negative blood for my mother at Polyclinic Islamabad tomorrow morning", blood_group="A-", units=1, hospital="polyclinic", urgency="urgent", needed_by_date="2026-12-07")
case("BBH Rawalpindi mein B+ chahiye 3 bottles aaj raat", blood_group="B+", units=3, hospital="benazir-bhutto", urgency="urgent", needed_by_date="2026-12-06")
case("AFIC mein O+ 2 bag kal", blood_group="O+", units=2, hospital="afic", urgency="urgent", needed_by_date="2026-12-07")
case("Please help O- blood 1 unit at Fauji Foundation Hospital, accident", blood_group="O-", units=1, hospital="fauji-foundation", urgency="critical")
case("mujhe A+ ki zaroorat hai, hospital Kulsoom International, 2 bag, 6 baje tak", blood_group="A+", units=2, hospital="kulsum", urgency="critical", needed_by_date="2026-12-06", needed_by_hour=18)
case("ab positive 1 pint DHQ Rawalpindi on monday", blood_group="AB+", units=1, hospital="dhq-rawalpindi", urgency="urgent", needed_by_date="2026-12-07")
case("Need blood", blood_group=None, units=None, hospital=None, asks="blood_group")
case("O+ chahiye", blood_group="O+", units=None, hospital=None, asks="hospital")
case("hello, how can I register as a donor?", intent="join_donor", blood_group=None, units=None, hospital=None)
case("JOIN", intent="join_donor", blood_group=None, units=None, hospital=None)
case("can i donate blood today? my last donation was 2 months ago", intent="eligibility_question", blood_group=None, units=None, hospital=None)
case("status of my request?", intent="status_check", blood_group=None, units=None, hospital=None)
case("Sorry 2 units A- needed Shifa tonight, will give 10000 rupees", blood_group="A-", units=2, hospital="shifa", payment=True)
case("Urgent o neg blood Holy Family Hospital 2 hours mein", blood_group="O-", units=1, hospital="holy-family", urgency="critical", needed_by_date="2026-12-06", needed_by_hour=16)
case("پمز میں او نیگیٹو ۲ بیگ آج رات", blood_group="O-", units=2, hospital="pims", urgency="urgent", needed_by_date="2026-12-06")
case("A+ 1 unit pims hospitl tomorrow 10 am", blood_group="A+", units=1, hospital="pims", urgency="urgent", needed_by_date="2026-12-07", needed_by_hour=10)

out = pathlib.Path(__file__).with_name("extraction_cases.jsonl")
out.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in C) + "\n", encoding="utf-8")
print(len(C), "cases ->", out)
