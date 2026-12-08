"""Message catalogue (FRD section 8). Short, sentence case, no emoji, no exclamation marks.

English, Roman Urdu and Urdu script. The Urdu script text needs a native-speaker proofread before the demo.
"""

from __future__ import annotations

from typing import Literal

Lang = Literal["en", "roman_ur", "ur"]

C: dict[str, dict[str, str]] = {
    "understood": {
        "en": "I understood: {units} bag(s), group {group}, at {hospital}, needed {when}. {reason}. {patient}If a donor accepts, your number is shared with them. Is this right?",
        "roman_ur": "Maine samjha: {hospital} mein {units} bag, group {group}, {when}. {reason}. {patient}Agar koi donor haan karega to uske sath aap ka number share hoga. Sahi hai?",
        "ur": "میں نے یہ سمجھا ہے: {hospital} میں {units} بیگ، گروپ {group}، {when}۔ {reason}۔ {patient}اگر کوئی ڈونر ہاں کہے گا تو آپ کا نمبر اس کے ساتھ شیئر ہوگا۔ کیا یہ درست ہے؟",
    },
    "btn_confirm": {"en": "Looks right, send", "roman_ur": "Sahi hai, bhejein", "ur": "ٹھیک ہے، بھیجیں"},
    "btn_fix": {"en": "Fix something", "roman_ur": "Kuch theek karein", "ur": "کچھ درست کریں"},
    "fix_prompt": {
        "en": "Send the corrected message in one line, for example: PIMS, O+, 2 bags, tomorrow morning.",
        "roman_ur": "Theek kiya hua paigham ek line mein bhejein, masalan: PIMS, O+, 2 bag, kal subah.",
        "ur": "درست کیا ہوا پیغام ایک سطر میں بھیجیں، مثلاً: PIMS, O+, 2 بیگ، کل صبح۔",
    },
    "ambiguous_hospital": {
        "en": "Which hospital do you mean: {options}? Reply with the name.",
        "roman_ur": "Aap kis hospital ki baat kar rahe hain: {options}? Naam likh kar bhejein.",
        "ur": "آپ کس ہسپتال کی بات کر رہے ہیں: {options}؟ نام لکھ کر بھیجیں۔",
    },
    "request_open": {
        "en": "Request {code} is open. We are asking donors near {hospital}. Track it: {url}",
        "roman_ur": "Request {code} khul gayi hai. Hum {hospital} ke qareeb donors se pooch rahe hain. Dekhein: {url}",
        "ur": "درخواست {code} کھل گئی ہے۔ ہم {hospital} کے قریب ڈونرز سے پوچھ رہے ہیں۔ دیکھیں: {url}",
    },
    "held_review": {
        "en": "Request {code} is waiting for a coordinator to check it before donors are asked. Blood cannot be bought or sold on Red Connect.",
        "roman_ur": "Request {code} ko pehle coordinator dekhega, phir donors se poocha jayega. Red Connect par khoon ki khareed o farokht nahi hoti.",
        "ur": "درخواست {code} کو پہلے کوآرڈینیٹر دیکھے گا، پھر ڈونرز سے پوچھا جائے گا۔ ریڈ کنیکٹ پر خون کی خرید و فروخت نہیں ہوتی۔",
    },
    "wave": {
        "en": "We asked {n} donors within {km} km.",
        "roman_ur": "Humne {km} km ke andar {n} donors se poocha hai.",
        "ur": "ہم نے {km} کلومیٹر کے اندر {n} ڈونرز سے پوچھا ہے۔",
    },
    "donor_confirmed": {
        "en": "{name} has confirmed and is about {eta} minutes away. Call: {phone}. After the donation, tap Donated.",
        "roman_ur": "{name} ne haan kar di hai, taqreeban {eta} minute mein pohanch jayenge. Number: {phone}. Donation ke baad Donated dabayein.",
        "ur": "{name} نے ہاں کہہ دی ہے، تقریباً {eta} منٹ میں پہنچ جائیں گے۔ نمبر: {phone}۔ عطیے کے بعد Donated دبائیں۔",
    },
    "patient_line": {  # sent to a donor only after they accept
        "en": "Patient: {who}.",
        "roman_ur": "Mareez: {who}.",
        "ur": "مریض: {who}۔",
    },
    "patient_after_accept": {
        "en": "Donors see these details only after they accept.",
        "roman_ur": "Donors ko yeh tafseel sirf haan karne ke baad dikhai jati hai.",
        "ur": "ڈونرز کو یہ تفصیل صرف ہاں کہنے کے بعد دکھائی جاتی ہے۔",
    },
    "patient_age": {"en": "age {n}", "roman_ur": "umar {n} saal", "ur": "عمر {n} سال"},
    "patient_case": {"en": "Case: {case}.", "roman_ur": "Case: {case}.", "ur": "کیس: {case}۔"},
    "donor_confirmed_no_eta": {  # the donor did not say how long they need
        "en": "{name} has confirmed. Call: {phone}. After the donation, tap Donated.",
        "roman_ur": "{name} ne haan kar di hai. Number: {phone}. Donation ke baad Donated dabayein.",
        "ur": "{name} نے ہاں کہہ دی ہے۔ نمبر: {phone}۔ عطیے کے بعد Donated دبائیں۔",
    },
    "btn_donated": {"en": "Donated", "roman_ur": "Donate kar diya", "ur": "عطیہ دے دیا"},
    "btn_noshow": {"en": "Did not come", "roman_ur": "Nahi aaye", "ur": "نہیں آئے"},
    "covered": {
        "en": "All {n} bags are covered. Thank you for using Red Connect.",
        "roman_ur": "Sab {n} bag ka intezam ho gaya hai. Red Connect istemal karne ka shukriya.",
        "ur": "ضرورت کے مطابق خون کا انتظام ہو گیا ہے۔ شکریہ۔",
    },
    "fulfilled": {
        "en": "All donations are confirmed. Thank you.",
        "roman_ur": "Tamam donations ki tasdeeq ho gayi hai. Shukriya.",
        "ur": "تمام عطیات کی تصدیق ہو گئی ہے۔ شکریہ۔",
    },
    "still_looking": {
        "en": "We are still looking and have widened the search. A coordinator has been told.",
        "roman_ur": "Hum abhi dhoond rahe hain, search barha di hai. Coordinator ko bata diya gaya hai.",
        "ur": "ہم ابھی تلاش کر رہے ہیں، دائرہ بڑھا دیا ہے۔ کوآرڈینیٹر کو بتا دیا گیا ہے۔",
    },
    "cancelled": {
        "en": "Request {code} is closed. Donors will not be asked again.",
        "roman_ur": "Request {code} band ho gayi hai. Donors se dobara nahi poocha jayega.",
        "ur": "درخواست {code} بند ہو گئی ہے۔ ڈونرز سے دوبارہ نہیں پوچھا جائے گا۔",
    },
    "offer": {
        "en": "Blood is needed at {hospital}, {km} km from you, {when}. Group: {group}. {reason}. Your number will be shared if you accept. Can you donate?",
        "roman_ur": "{hospital} mein khoon ki zaroorat hai, aap se {km} km door, {when}. Group: {group}. {reason}. Agar aap haan karein to aap ka number share hoga. Kya aap de sakte hain?",
        "ur": "{hospital} میں خون کی ضرورت ہے، آپ سے {km} کلومیٹر دور، {when}۔ گروپ: {group}۔ {reason}۔ اگر آپ ہاں کہیں گے تو آپ کا نمبر شیئر کیا جائے گا۔ کیا آپ عطیہ دے سکتے ہیں؟",
    },
    "btn_donate": {"en": "I can donate", "roman_ur": "Haan, de sakta hun", "ur": "ہاں، دے سکتا ہوں"},
    "btn_cant": {"en": "I can't", "roman_ur": "Nahi de sakta", "ur": "نہیں دے سکتا"},
    "offer_accepted": {
        "en": "Thank you. {hospital}, {area}. The location pin is below. {contact}",
        "roman_ur": "Shukriya. {hospital}, {area}. Location pin neeche hai. {contact}",
        "ur": "شکریہ۔ {hospital}، {area}۔ لوکیشن پن نیچے ہے۔ {contact}",
    },
    "contact_shared": {
        "en": "The requester will call you.",
        "roman_ur": "Requester aap ko call karega.",
        "ur": "درخواست دینے والا آپ کو کال کرے گا۔",
    },
    "contact_number": {
        "en": "Requester number: {phone}.",
        "roman_ur": "Requester ka number: {phone}.",
        "ur": "درخواست دینے والے کا نمبر: {phone}۔",
    },
    "offer_declined": {
        "en": "Understood, thank you. We will ask again only when it fits.",
        "roman_ur": "Theek hai, shukriya. Hum sirf munasib waqt par dobara poochenge.",
        "ur": "ٹھیک ہے، شکریہ۔ ہم مناسب وقت پر ہی دوبارہ پوچھیں گے۔",
    },
    "offer_closed": {
        "en": "Thank you. This request is already covered.",
        "roman_ur": "Shukriya. Is request ka intezam ho chuka hai.",
        "ur": "شکریہ۔ اس درخواست کا انتظام ہو چکا ہے۔",
    },
    "offer_unclear": {
        "en": "Please tap a button, or reply 1 to donate and 2 if you cannot.",
        "roman_ur": "Button dabayein, ya donate karne ke liye 1 aur na kar sakne ke liye 2 likhein.",
        "ur": "بٹن دبائیں، یا عطیے کے لیے 1 اور نہ دے سکنے کے لیے 2 لکھیں۔",
    },
    "donation_thanks": {
        "en": "Thank you for donating. You can donate again from {date}.",
        "roman_ur": "Donate karne ka shukriya. Aap {date} se dobara donate kar sakte hain.",
        "ur": "عطیہ دینے کا شکریہ۔ آپ {date} سے دوبارہ عطیہ دے سکتے ہیں۔",
    },
    "stop_ack": {
        "en": "You will not get more messages from Red Connect. Send JOIN to start again.",
        "roman_ur": "Ab Red Connect se paigham nahi aayenge. Dobara shuru karne ke liye JOIN likhein.",
        "ur": "اب ریڈ کنیکٹ سے پیغام نہیں آئیں گے۔ دوبارہ شروع کرنے کے لیے JOIN لکھیں۔",
    },
    "help": {
        "en": "Send the details in one message, like this:\nName: Ambreen Ahmad\nAge: 60\nCase: ITP\nBlood Group Required: O+ (or Any)\nBags Required: 2\nNeeded By: tonight 9 pm\nHospital: Shifa International\nAttendant Contact: 0313 5037478\n\nTo donate, send JOIN. To change language, send Roman Urdu or Urdu.",
        "roman_ur": "Tamam tafseel ek message mein bhejein, is tarah:\nName: Ambreen Ahmad\nAge: 60\nCase: ITP\nBlood Group Required: O+ (ya Any)\nBags Required: 2\nNeeded By: aaj raat 9 baje\nHospital: Shifa International\nAttendant Contact: 0313 5037478\n\nDonor banne ke liye JOIN likhein. English ke liye English likhein.",
        "ur": "تمام تفصیل ایک پیغام میں اس طرح بھیجیں:\nName: Ambreen Ahmad\nAge: 60\nCase: ITP\nBlood Group Required: O+ (یا Any)\nBags Required: 2\nNeeded By: آج رات 9 بجے\nHospital: Shifa International\nAttendant Contact: 0313 5037478\n\nڈونر بننے کے لیے JOIN لکھیں۔ زبان بدلنے کے لیے English لکھیں۔",
    },
    "help_receiver": {
        "en": "You are in the RECEIVER test chat. This chat is for asking for blood. Send the request in one message:\nName: Ambreen Ahmad\nAge: 60\nCase: ITP\nBlood Group Required: O+ (or Any)\nBags Required: 2\nNeeded By: tonight 9 pm\nHospital: Shifa International\nAttendant Contact: 0313 5037478\n\nDonor steps happen in the DONOR chat. To change language, send Roman Urdu or Urdu.",
    },
    "help_donor": {
        "en": "You are in the DONOR test chat. This chat is for giving blood. Send JOIN to register as a donor (name, blood group, sex, date of birth, weight, last donation, location). When a request matches you, an offer arrives here: reply 1 to accept or 2 to decline. To ask for blood, use the RECEIVER chat. To change language, send Roman Urdu or Urdu.",
    },
    "role_note_donor": {
        "en": "Note: this is the DONOR test chat, so this request is being created by the donor. Blood requests are normally sent from the RECEIVER chat.",
    },
    "tag_donor": {"en": "Donor registration: ", "roman_ur": "Donor registration: ", "ur": "ڈونر رجسٹریشن: "},
    "tag_request": {"en": "Blood request: ", "roman_ur": "Blood request: ", "ur": "خون کی درخواست: "},
    "text_only": {
        "en": "We can only read text messages for now. Please type your request.",
        "roman_ur": "Abhi hum sirf likha hua paigham parh sakte hain. Barah e karam likh kar bhejein.",
        "ur": "ابھی ہم صرف لکھا ہوا پیغام پڑھ سکتے ہیں۔ براہِ کرم لکھ کر بھیجیں۔",
    },
    "no_offer": {
        "en": "There is no open request waiting for your answer.",
        "roman_ur": "Abhi koi request aap ke jawab ka intezar nahi kar rahi.",
        "ur": "اس وقت کوئی درخواست آپ کے جواب کی منتظر نہیں۔",
    },
    "status": {
        "en": "Request {code}: {covered} of {needed} bags covered, {onway} donor(s) on the way. Status: {status}.",
        "roman_ur": "Request {code}: {needed} mein se {covered} bag poore, {onway} donor raaste mein. Halat: {status}.",
        "ur": "درخواست {code}: {needed} میں سے {covered} بیگ پورے، {onway} ڈونر راستے میں۔ حالت: {status}۔",
    },
    "status_none": {
        "en": "You have no open request. Send your need in one message to start one.",
        "roman_ur": "Aap ki koi request khuli nahi hai. Nayi request ke liye ek paigham mein zaroorat likhein.",
        "ur": "آپ کی کوئی درخواست کھلی نہیں۔ نئی درخواست کے لیے ایک پیغام میں ضرورت لکھیں۔",
    },
    # donor onboarding (FR-102)
    "join_name": {
        "en": "Welcome to Red Connect. We will message you when your blood group is needed nearby, and your number is shared only if you accept. By continuing you agree to this. What is your full name?",
        "roman_ur": "Red Connect mein khush amdeed. Aap ke qareeb aap ke group ki zaroorat par paigham aayega, aur number sirf haan karne par share hoga. Aage barhne ka matlab aap ki razamandi hai. Aap ka poora naam?",
        "ur": "ریڈ کنیکٹ میں خوش آمدید۔ آپ کے قریب آپ کے گروپ کی ضرورت پر پیغام آئے گا، اور نمبر صرف ہاں کہنے پر شیئر ہوگا۔ آگے بڑھنے کا مطلب آپ کی رضامندی ہے۔ آپ کا پورا نام؟",
    },
    "join_group": {
        "en": "Which blood group are you? Reply like O+ or AB-. If you do not know, reply DONT KNOW. We will not send you requests until you set it, and the blood bank can test it for you.",
        "roman_ur": "Aap ka blood group? O+ ya AB- ki tarah likhein. Agar nahi pata to NAHI PATA likhein. Jab tak group set nahi hota, requests nahi bhejenge.",
        "ur": "آپ کا بلڈ گروپ؟ O+ یا AB- کی طرح لکھیں۔ اگر معلوم نہیں تو NAHI PATA لکھیں۔ جب تک گروپ طے نہ ہو، درخواستیں نہیں بھیجی جائیں گی۔",
    },
    "join_group_unknown": {
        "en": "No problem. You are registered, but we will not ask you to donate until your blood group is set. A blood bank can test it. Then open your profile and add it.",
        "roman_ur": "Koi baat nahi. Aap register ho gaye hain, magar group set hone tak donation ke liye nahi poochenge. Blood bank group test kar sakta hai. Phir apni profile mein likh dein.",
        "ur": "کوئی بات نہیں۔ آپ رجسٹر ہو گئے ہیں، مگر گروپ طے ہونے تک عطیے کے لیے نہیں پوچھیں گے۔ بلڈ بینک گروپ ٹیسٹ کر سکتا ہے۔ پھر اپنی پروفائل میں لکھ دیں۔",
    },
    "language_set": {
        "en": "Language set to English. To change it, send Roman Urdu or Urdu.",
        "roman_ur": "Zubaan Roman Urdu kar di gayi hai. English ke liye English likhein.",
        "ur": "زبان اردو کر دی گئی ہے۔ انگریزی کے لیے English لکھیں۔",
    },
    "join_group_skip": {
        "en": "We need your blood group to match you safely. Please ask the blood bank, then send JOIN again.",
        "roman_ur": "Mehfooz match ke liye blood group chahiye. Blood bank se pooch kar dobara JOIN likhein.",
        "ur": "محفوظ میچ کے لیے بلڈ گروپ ضروری ہے۔ بلڈ بینک سے پوچھ کر دوبارہ JOIN لکھیں۔",
    },
    "join_sex": {"en": "Are you male or female? Reply M or F.", "roman_ur": "Aap mard hain ya aurat? M ya F likhein.", "ur": "آپ مرد ہیں یا عورت؟ M یا F لکھیں۔"},
    "join_dob": {
        "en": "What is your date of birth? Reply like 14-03-1994.",
        "roman_ur": "Aap ki tareekh e paidaish? 14-03-1994 ki tarah likhein.",
        "ur": "آپ کی تاریخِ پیدائش؟ 14-03-1994 کی طرح لکھیں۔",
    },
    "join_weight": {
        "en": "Do you weigh 50 kg or more? Reply YES or NO.",
        "roman_ur": "Kya aap ka wazan 50 kg ya zyada hai? YES ya NO likhein.",
        "ur": "کیا آپ کا وزن 50 کلو یا زیادہ ہے؟ YES یا NO لکھیں۔",
    },
    "join_last": {
        "en": "When did you last donate blood? Reply like 20-09-2026, or NEVER.",
        "roman_ur": "Aakhri baar kab donate kiya? 20-09-2026 ki tarah likhein, ya NEVER.",
        "ur": "آخری بار کب عطیہ دیا؟ 20-09-2026 کی طرح لکھیں، یا NEVER۔",
    },
    "join_location": {
        "en": "Please share your location so we can find requests near you. Tap the button below. We store only an approximate area.",
        "roman_ur": "Apni location share karein taake aap ke qareeb ki requests mil sakein. Neeche button dabayein.",
        "ur": "اپنی لوکیشن شیئر کریں تاکہ آپ کے قریب کی درخواستیں مل سکیں۔ نیچے بٹن دبائیں۔",
    },
    "join_location_only": {
        "en": "Please use the Send location button. A typed address is not enough.",
        "roman_ur": "Barah e karam Send location button istemal karein.",
        "ur": "براہِ کرم Send location بٹن استعمال کریں۔",
    },
    "join_done": {
        "en": "You are registered, {name}. We will message you when your blood group is needed near you and you are eligible. This is a pre-check. The blood bank makes the final decision.",
        "roman_ur": "Aap register ho gaye, {name}. Jab aap ke qareeb aap ke group ki zaroorat hogi to hum paigham denge. Yeh ibtidai jaanch hai, aakhri faisla blood bank karta hai.",
        "ur": "آپ رجسٹر ہو گئے، {name}۔ جب آپ کے قریب آپ کے گروپ کی ضرورت ہوگی تو ہم پیغام دیں گے۔ یہ ابتدائی جانچ ہے، حتمی فیصلہ بلڈ بینک کرتا ہے۔",
    },
    "join_bad": {
        "en": "I could not read that. {hint}",
        "roman_ur": "Yeh samajh nahi aaya. {hint}",
        "ur": "یہ سمجھ نہیں آیا۔ {hint}",
    },
    "join_exists": {
        "en": "This number is already registered. Open the web app to change your details.",
        "roman_ur": "Yeh number pehle se registered hai.",
        "ur": "یہ نمبر پہلے سے رجسٹر ہے۔",
    },
}

WHEN_NOW = {"en": "now", "roman_ur": "abhi", "ur": "ابھی"}
WHEN_UNSPECIFIED = {"en": "soon", "roman_ur": "jald", "ur": "جلد"}


def norm_lang(lang: str | None) -> Lang:
    if lang in ("ur", "roman_ur"):
        return lang  # type: ignore[return-value]
    return "en"


def msg(key: str, lang: str | None = "en", **vars: object) -> str:
    table = C[key]
    text = table.get(norm_lang(lang)) or table["en"]
    return text.format(**vars) if vars else text
