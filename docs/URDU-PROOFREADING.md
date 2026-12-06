# Urdu proofreading sheet

How to use: read the Urdu column. Reply with the row number and either OK or your corrected wording. Words in {braces} are filled in by the app (a name, a time, a number): keep them as written, but you may move them within the sentence.

Rules the app follows: short sentences, polite but plain, no exclamation marks, no emoji. Medical wording is careful: the app only does a pre-check and the blood bank decides. Numbers are western digits (0-9). Blood groups stay as O+, A-, AB+ and so on.

Please also tell me if a word sounds like a literal translation, too formal, or not what people in Islamabad and Rawalpindi would say.


## A. WhatsApp messages the app sends

These arrive as chat messages, so they matter most.

| # | Key | English | Urdu | Your verdict |
|---|---|---|---|---|
| 1 | `understood` | I understood: {units} bag(s) of {group} at {hospital}, needed {when}. {reason}. If a donor accepts, your number is shared with them. Is this right? | میں نے یہ سمجھا ہے: {hospital} میں {units} بیگ {group}، {when}۔ {reason}۔ اگر کوئی ڈونر ہاں کہے گا تو آپ کا نمبر اس کے ساتھ شیئر ہوگا۔ کیا یہ درست ہے؟ | |
| 2 | `btn_confirm` | Looks right, send | ٹھیک ہے، بھیجیں | |
| 3 | `btn_fix` | Fix something | کچھ درست کریں | |
| 4 | `fix_prompt` | Send the corrected message in one line, for example: PIMS, O+, 2 bags, tomorrow morning. | درست کیا ہوا پیغام ایک سطر میں بھیجیں، مثلاً: PIMS, O+, 2 بیگ، کل صبح۔ | |
| 5 | `ambiguous_hospital` | Which hospital do you mean: {options}? Reply with the name. | آپ کس ہسپتال کی بات کر رہے ہیں: {options}؟ نام لکھ کر بھیجیں۔ | |
| 6 | `request_open` | Request {code} is open. We are asking donors near {hospital}. Track it: {url} | درخواست {code} کھل گئی ہے۔ ہم {hospital} کے قریب ڈونرز سے پوچھ رہے ہیں۔ دیکھیں: {url} | |
| 7 | `held_review` | Request {code} is waiting for a coordinator to check it before donors are asked. Blood cannot be bought or sold on Red Connect. | درخواست {code} کو پہلے کوآرڈینیٹر دیکھے گا، پھر ڈونرز سے پوچھا جائے گا۔ ریڈ کنیکٹ پر خون کی خرید و فروخت نہیں ہوتی۔ | |
| 8 | `wave` | We asked {n} donors within {km} km. | ہم نے {km} کلومیٹر کے اندر {n} ڈونرز سے پوچھا ہے۔ | |
| 9 | `donor_confirmed` | {name} has confirmed and is about {eta} minutes away. Call: {phone}. After the donation, tap Donated. | {name} نے ہاں کہہ دی ہے، تقریباً {eta} منٹ میں پہنچ جائیں گے۔ نمبر: {phone}۔ عطیے کے بعد Donated دبائیں۔ | |
| 10 | `btn_donated` | Donated | عطیہ دے دیا | |
| 11 | `btn_noshow` | Did not come | نہیں آئے | |
| 12 | `covered` | All {n} bags are covered. Thank you for using Red Connect. | ضرورت کے مطابق خون کا انتظام ہو گیا ہے۔ شکریہ۔ | |
| 13 | `fulfilled` | All donations are confirmed. Thank you. | تمام عطیات کی تصدیق ہو گئی ہے۔ شکریہ۔ | |
| 14 | `still_looking` | We are still looking and have widened the search. A coordinator has been told. | ہم ابھی تلاش کر رہے ہیں، دائرہ بڑھا دیا ہے۔ کوآرڈینیٹر کو بتا دیا گیا ہے۔ | |
| 15 | `cancelled` | Request {code} is closed. Donors will not be asked again. | درخواست {code} بند ہو گئی ہے۔ ڈونرز سے دوبارہ نہیں پوچھا جائے گا۔ | |
| 16 | `offer` | {group} blood is needed at {hospital}, {km} km from you, {when}. {reason}. Your number will be shared if you accept. Can you donate? | {hospital} میں {group} خون کی ضرورت ہے، آپ سے {km} کلومیٹر دور، {when}۔ {reason}۔ اگر آپ ہاں کہیں گے تو آپ کا نمبر شیئر کیا جائے گا۔ کیا آپ عطیہ دے سکتے ہیں؟ | |
| 17 | `btn_donate` | I can donate | ہاں، دے سکتا ہوں | |
| 18 | `btn_cant` | I can't | نہیں دے سکتا | |
| 19 | `offer_accepted` | Thank you. {hospital}, {area}. The location pin is below. {contact} | شکریہ۔ {hospital}، {area}۔ لوکیشن پن نیچے ہے۔ {contact} | |
| 20 | `contact_shared` | The requester will call you. | درخواست دینے والا آپ کو کال کرے گا۔ | |
| 21 | `contact_number` | Requester number: {phone}. | درخواست دینے والے کا نمبر: {phone}۔ | |
| 22 | `offer_declined` | Understood, thank you. We will ask again only when it fits. | ٹھیک ہے، شکریہ۔ ہم مناسب وقت پر ہی دوبارہ پوچھیں گے۔ | |
| 23 | `offer_closed` | Thank you. This request is already covered. | شکریہ۔ اس درخواست کا انتظام ہو چکا ہے۔ | |
| 24 | `offer_unclear` | Please tap a button, or reply 1 to donate and 2 if you cannot. | بٹن دبائیں، یا عطیے کے لیے 1 اور نہ دے سکنے کے لیے 2 لکھیں۔ | |
| 25 | `donation_thanks` | Thank you for donating. You can donate again from {date}. | عطیہ دینے کا شکریہ۔ آپ {date} سے دوبارہ عطیہ دے سکتے ہیں۔ | |
| 26 | `stop_ack` | You will not get more messages from Red Connect. Send JOIN to start again. | اب ریڈ کنیکٹ سے پیغام نہیں آئیں گے۔ دوبارہ شروع کرنے کے لیے JOIN لکھیں۔ | |
| 27 | `help` | Tell us what blood you need, for example: PIMS mein kal subah tak 2 bag O+ chahiye. To donate, send JOIN. | بتائیں کس گروپ کا خون چاہیے، مثلاً: PIMS میں کل صبح تک 2 بیگ O+ چاہیے۔ ڈونر بننے کے لیے JOIN لکھیں۔ | |
| 28 | `text_only` | We can only read text messages for now. Please type your request. | ابھی ہم صرف لکھا ہوا پیغام پڑھ سکتے ہیں۔ براہِ کرم لکھ کر بھیجیں۔ | |
| 29 | `no_offer` | There is no open request waiting for your answer. | اس وقت کوئی درخواست آپ کے جواب کی منتظر نہیں۔ | |
| 30 | `status` | Request {code}: {covered} of {needed} bags covered, {onway} donor(s) on the way. Status: {status}. | درخواست {code}: {needed} میں سے {covered} بیگ پورے، {onway} ڈونر راستے میں۔ حالت: {status}۔ | |
| 31 | `status_none` | You have no open request. Send your need in one message to start one. | آپ کی کوئی درخواست کھلی نہیں۔ نئی درخواست کے لیے ایک پیغام میں ضرورت لکھیں۔ | |
| 32 | `join_name` | Welcome to Red Connect. We will message you when your blood group is needed nearby, and your number is shared only if you accept. By continuing you agree to this. What is your full name? | ریڈ کنیکٹ میں خوش آمدید۔ آپ کے قریب آپ کے گروپ کی ضرورت پر پیغام آئے گا، اور نمبر صرف ہاں کہنے پر شیئر ہوگا۔ آگے بڑھنے کا مطلب آپ کی رضامندی ہے۔ آپ کا پورا نام؟ | |
| 33 | `join_group` | Which blood group are you? Reply like O+ or AB-. If you do not know, reply SKIP and ask the blood bank at your next visit. | آپ کا بلڈ گروپ؟ O+ یا AB- کی طرح لکھیں۔ اگر معلوم نہیں تو SKIP لکھیں۔ | |
| 34 | `join_group_skip` | We need your blood group to match you safely. Please ask the blood bank, then send JOIN again. | محفوظ میچ کے لیے بلڈ گروپ ضروری ہے۔ بلڈ بینک سے پوچھ کر دوبارہ JOIN لکھیں۔ | |
| 35 | `join_sex` | Are you male or female? Reply M or F. | آپ مرد ہیں یا عورت؟ M یا F لکھیں۔ | |
| 36 | `join_dob` | What is your date of birth? Reply like 14-03-1994. | آپ کی تاریخِ پیدائش؟ 14-03-1994 کی طرح لکھیں۔ | |
| 37 | `join_weight` | Do you weigh 50 kg or more? Reply YES or NO. | کیا آپ کا وزن 50 کلو یا زیادہ ہے؟ YES یا NO لکھیں۔ | |
| 38 | `join_last` | When did you last donate blood? Reply like 20-09-2026, or NEVER. | آخری بار کب عطیہ دیا؟ 20-09-2026 کی طرح لکھیں، یا NEVER۔ | |
| 39 | `join_location` | Please share your location so we can find requests near you. Tap the button below. We store only an approximate area. | اپنی لوکیشن شیئر کریں تاکہ آپ کے قریب کی درخواستیں مل سکیں۔ نیچے بٹن دبائیں۔ | |
| 40 | `join_location_only` | Please use the Send location button. A typed address is not enough. | براہِ کرم Send location بٹن استعمال کریں۔ | |
| 41 | `join_done` | You are registered, {name}. We will message you when your blood group is needed near you and you are eligible. This is a pre-check. The blood bank makes the final decision. | آپ رجسٹر ہو گئے، {name}۔ جب آپ کے قریب آپ کے گروپ کی ضرورت ہوگی تو ہم پیغام دیں گے۔ یہ ابتدائی جانچ ہے، حتمی فیصلہ بلڈ بینک کرتا ہے۔ | |
| 42 | `join_bad` | I could not read that. {hint} | یہ سمجھ نہیں آیا۔ {hint} | |
| 43 | `join_exists` | This number is already registered. Open the web app to change your details. | یہ نمبر پہلے سے رجسٹر ہے۔ | |

## B. Follow-up questions when a request is incomplete

Asked one at a time, on the website and on WhatsApp.

| # | Key | English | Urdu | Your verdict |
|---|---|---|---|---|
| 44 | `follow-up: blood_group` | Which blood group is needed? For example O+ or A-. | کون سا بلڈ گروپ چاہیے؟ مثلاً O+ یا A-۔ | |
| 45 | `follow-up: hospital` | Which hospital is the patient in? | مریض کس ہسپتال میں ہے؟ | |
| 46 | `follow-up: units` | How many bags are needed? | کتنے بیگ چاہئیں؟ | |

## C. Website: navigation, home page, request form

| # | Key | English | Urdu | Your verdict |
|---|---|---|---|---|
| 47 | `nav.request` | Request blood | خون کی درخواست | |
| 48 | `nav.donor` | Become a donor | ڈونر بنیں | |
| 49 | `nav.console` | Coordinator | کوآرڈینیٹر | |
| 50 | `nav.home` | Home | ہوم | |
| 51 | `lang.en` | English | English | |
| 52 | `lang.ur` | اردو | اردو | |
| 53 | `home.title` | Need blood? Describe it in one message. | خون چاہیے؟ ایک پیغام میں بتائیں۔ | |
| 54 | `home.sub` | Write it in Urdu, Roman Urdu or English. We find eligible donors near the hospital and keep you updated. | اردو، رومن اردو یا انگریزی میں لکھیں۔ ہم ہسپتال کے قریب اہل ڈونرز تلاش کرتے ہیں اور آپ کو خبر دیتے رہتے ہیں۔ | |
| 55 | `home.placeholder` | PIMS mein kal subah tak 2 bag O+ chahiye | PIMS mein kal subah tak 2 bag O+ chahiye | |
| 56 | `home.cta` | Request blood | خون کی درخواست | |
| 57 | `home.boardTitle` | Open now in Islamabad and Rawalpindi | اسلام آباد اور راولپنڈی میں اس وقت کھلی درخواستیں | |
| 58 | `home.boardEmpty` | No open requests right now. If you need blood, start above. | اس وقت کوئی کھلی درخواست نہیں۔ اگر آپ کو خون چاہیے تو اوپر سے شروع کریں۔ | |
| 59 | `home.boardError` | Live requests are unavailable. You can still request blood above. | براہِ راست درخواستیں دستیاب نہیں۔ آپ پھر بھی اوپر سے درخواست کر سکتے ہیں۔ | |
| 60 | `home.how` | How it works | یہ کیسے کام کرتا ہے | |
| 61 | `home.how1` | You describe the need. | آپ ضرورت بتاتے ہیں۔ | |
| 62 | `home.how2` | We find eligible donors nearby and ask them. | ہم قریبی اہل ڈونرز تلاش کر کے ان سے پوچھتے ہیں۔ | |
| 63 | `home.how3` | You see who confirmed, by first name. | آپ دیکھتے ہیں کہ کس نے ہاں کی، پہلے نام کے ساتھ۔ | |
| 64 | `home.how4` | You confirm each donation. | آپ ہر عطیے کی تصدیق کرتے ہیں۔ | |
| 65 | `home.donorTitle` | Become a donor | ڈونر بنیں | |
| 66 | `home.donorText` | Register once. We ask you only when your blood group is needed near you, and only when you are eligible. Your number is shared only when you say yes to a request. | ایک بار رجسٹر کریں۔ ہم آپ سے صرف تب پوچھتے ہیں جب آپ کے قریب آپ کے بلڈ گروپ کی ضرورت ہو اور آپ اہل ہوں۔ آپ کا نمبر صرف تب شیئر ہوتا ہے جب آپ کسی درخواست پر ہاں کہیں۔ | |
| 67 | `home.donorCta` | Join as a donor | ڈونر کے طور پر شامل ہوں | |
| 68 | `home.coverage` | Red Connect covers Islamabad and Rawalpindi for now. | ریڈ کنیکٹ فی الحال اسلام آباد اور راولپنڈی میں ہے۔ | |
| 69 | `home.sampleNote` | Sample requests are shown until real ones arrive. | حقیقی درخواستیں آنے تک نمونے کی درخواستیں دکھائی جاتی ہیں۔ | |
| 70 | `home.sticky` | Request blood | خون کی درخواست | |
| 71 | `urg.critical` | Critical | انتہائی ضروری | |
| 72 | `urg.urgent` | Urgent | فوری | |
| 73 | `urg.planned` | Planned | طے شدہ | |
| 74 | `status.open` | Open | کھلی | |
| 75 | `status.pending_review` | Waiting for review | جائزے کی منتظر | |
| 76 | `status.covered` | Covered | پوری ہو گئی | |
| 77 | `status.closed` | Closed | بند | |
| 78 | `status.cancelled` | Cancelled | منسوخ | |
| 79 | `status.expired` | Expired | مدت ختم | |
| 80 | `req.title` | Request blood | خون کی درخواست | |
| 81 | `req.step` | Step {n} of {total} | مرحلہ {n} از {total} | |
| 82 | `req.s1` | Describe | بتائیں | |
| 83 | `req.s2` | What we understood | ہم نے کیا سمجھا | |
| 84 | `req.s3` | Confirm | تصدیق | |
| 85 | `req.s4` | Tracking | ٹریکنگ | |
| 86 | `req.messageLabel` | Your message | آپ کا پیغام | |
| 87 | `req.phoneLabel` | Your mobile number | آپ کا موبائل نمبر | |
| 88 | `req.phoneHint` | Donors who accept can reach you on this number. Format: 0300 1234567 | ہاں کہنے والے ڈونرز اسی نمبر پر آپ سے رابطہ کریں گے۔ مثال: 0300 1234567 | |
| 89 | `req.next` | Read my message | میرا پیغام پڑھیں | |
| 90 | `req.reading` | Reading your message | آپ کا پیغام پڑھا جا رہا ہے | |
| 91 | `req.understood` | What we understood | ہم نے کیا سمجھا | |
| 92 | `req.yourMessage` | Your message | آپ کا پیغام | |
| 93 | `req.field.group` | Blood group | بلڈ گروپ | |
| 94 | `req.field.bags` | Bags | بیگ | |
| 95 | `req.field.hospital` | Hospital | ہسپتال | |
| 96 | `req.field.needed` | Needed by | کب تک چاہیے | |
| 97 | `req.field.urgency` | Urgency | ضرورت کی نوعیت | |
| 98 | `req.from` | from | اس سے لیا | |
| 99 | `req.assumed` | assumed | اندازہ | |
| 100 | `req.assumedBags` | assumed 1 bag, you did not say | ایک بیگ فرض کیا، آپ نے تعداد نہیں بتائی | |
| 101 | `req.notMentioned` | Not mentioned: {items} | نہیں بتایا: {items} | |
| 102 | `req.patient` | patient name (optional) | مریض کا نام (اختیاری) | |
| 103 | `req.change` | Change | تبدیل کریں | |
| 104 | `req.looksRight` | Looks right, send | ٹھیک ہے، بھیجیں | |
| 105 | `req.send` | Send to donors | ڈونرز کو بھیجیں | |
| 106 | `req.fix` | Fix something | کچھ درست کریں | |
| 107 | `req.share` | Share my number with donors who accept | ہاں کہنے والے ڈونرز کے ساتھ میرا نمبر شیئر کریں | |
| 108 | `req.answerPlaceholder` | Type your answer | اپنا جواب لکھیں | |
| 109 | `req.answer` | Send answer | جواب بھیجیں | |
| 110 | `req.pickGroup` | We could not read the blood group. Type it like O+, or choose it below. | ہم بلڈ گروپ نہیں پڑھ سکے۔ اسے O+ کی طرح لکھیں، یا نیچے سے چنیں۔ | |
| 111 | `req.pickHospital` | Which hospital do you mean? | آپ کس ہسپتال کی بات کر رہے ہیں؟ | |
| 112 | `req.unlisted` | This hospital is not on our list. A coordinator will check it. | یہ ہسپتال ہماری فہرست میں نہیں ہے۔ کوآرڈینیٹر اسے دیکھے گا۔ | |
| 113 | `req.unlistedNote` | We will use the middle of {city} to look for donors until a coordinator sets the exact place. | جب تک کوآرڈینیٹر صحیح جگہ نہ لگائے، ہم {city} کے وسط کے قریب ڈونرز تلاش کریں گے۔ | |
| 114 | `req.payment` | Your message mentions payment. Blood cannot be bought or sold here. A coordinator will review this request first. | آپ کے پیغام میں رقم کا ذکر ہے۔ یہاں خون خریدا یا بیچا نہیں جا سکتا۔ پہلے کوآرڈینیٹر اس درخواست کو دیکھے گا۔ | |
| 115 | `req.paymentShort` | Mentions payment | رقم کا ذکر ہے | |
| 116 | `req.search` | Search for a hospital | ہسپتال تلاش کریں | |
| 117 | `req.bagsLabel` | Number of bags | بیگ کی تعداد | |
| 118 | `req.cancel` | Cancel | منسوخ کریں | |
| 119 | `req.fallback` | We read this with simple rules because the reading service is not available. Please check every line. | پڑھنے کی سروس دستیاب نہیں، اس لیے ہم نے سادہ اصولوں سے پڑھا ہے۔ ہر سطر دیکھ لیں۔ | |
| 120 | `req.sent` | Sent to donors | ڈونرز کو بھیج دیا گیا | |
| 121 | `req.needTime` | not mentioned | نہیں بتایا | |
| 122 | `req.error.generic` | We could not read that. Try again, or write the blood group and hospital in a short line. | ہم یہ نہیں پڑھ سکے۔ دوبارہ کوشش کریں، یا بلڈ گروپ اور ہسپتال ایک چھوٹی سطر میں لکھیں۔ | |
| 123 | `status.fulfilled` | Donations confirmed | عطیات کی تصدیق ہو گئی | |

## D. Website: tracking page

| # | Key | English | Urdu | Your verdict |
|---|---|---|---|---|
| 124 | `track.title` | Request {code} | درخواست {code} | |
| 125 | `track.neededBy` | Needed by {when} | درکار: {when} | |
| 126 | `track.bagsText` | {n} of {total} bags covered | {total} میں سے {n} بیگ پورے | |
| 127 | `track.onTheWay` | {n} on the way | {n} راستے میں | |
| 128 | `track.donors` | Confirmed donors | تصدیق کرنے والے ڈونرز | |
| 129 | `track.noDonors` | No donor has confirmed yet. We are asking donors near the hospital. | ابھی کسی ڈونر نے تصدیق نہیں کی۔ ہم ہسپتال کے قریب ڈونرز سے پوچھ رہے ہیں۔ | |
| 130 | `track.timeline` | Activity | سرگرمی | |
| 131 | `track.share` | Share this request | یہ درخواست شیئر کریں | |
| 132 | `track.cancel` | Cancel request | درخواست منسوخ کریں | |
| 133 | `track.covered` | Covered elsewhere | کہیں اور سے مل گیا | |
| 134 | `track.confirmCancel` | Cancel this request? Donors will stop being asked. | یہ درخواست منسوخ کریں؟ ڈونرز سے پوچھنا بند ہو جائے گا۔ | |
| 135 | `track.confirmCovered` | Mark as covered elsewhere? Donors will stop being asked. | کہیں اور سے مل گیا لکھ دیں؟ ڈونرز سے پوچھنا بند ہو جائے گا۔ | |
| 136 | `track.yes` | Yes, continue | ہاں، جاری رکھیں | |
| 137 | `track.no` | Keep it open | کھلی رہنے دیں | |
| 138 | `track.notFound` | We could not find that request. Check the code in your link. | ہمیں یہ درخواست نہیں ملی۔ اپنے لنک میں کوڈ دیکھ لیں۔ | |
| 139 | `track.review` | A coordinator is checking this request before donors are asked. | ڈونرز سے پوچھنے سے پہلے کوآرڈینیٹر اس درخواست کو دیکھ رہا ہے۔ | |
| 140 | `track.copied` | Link copied | لنک کاپی ہو گیا | |
| 141 | `track.approx` | about | تقریباً | |
| 142 | `track.etaMin` | about {n} min away | تقریباً {n} منٹ کے فاصلے پر | |
| 143 | `track.menu` | More actions | مزید اقدامات | |
| 144 | `track.mine` | Your donors | آپ کے ڈونرز | |
| 145 | `track.call` | Call {name} | {name} کو کال کریں | |
| 146 | `track.donated` | Donated | عطیہ دے دیا | |
| 147 | `track.noShow` | Did not come | نہیں آئے | |
| 148 | `track.donatedDone` | Donation confirmed | عطیے کی تصدیق ہو گئی | |
| 149 | `track.noShowDone` | Did not come. We are looking for a replacement. | نہیں آئے۔ ہم متبادل ڈھونڈ رہے ہیں۔ | |
| 150 | `track.mineNote` | Only you can see these numbers. After the donation, tap Donated so the bag is counted. | یہ نمبر صرف آپ دیکھ سکتے ہیں۔ عطیے کے بعد بیگ گننے کے لیے "عطیہ دے دیا" دبائیں۔ | |
| 151 | `track.why` | Why | وجہ | |

## E. Website: donor registration and profile

| # | Key | English | Urdu | Your verdict |
|---|---|---|---|---|
| 152 | `donor.accept` | I can donate | ہاں، دے سکتا ہوں | |
| 153 | `donor.decline` | I can't | نہیں دے سکتا | |
| 154 | `donor.offerFrom` | {km} km away | {km} کلومیٹر دور | |
| 155 | `donor.shareNote` | Your number is shared with the requester only if you accept. | آپ کا نمبر صرف ہاں کہنے پر درخواست دہندہ کو دکھایا جاتا ہے۔ | |
| 156 | `donor.accepted` | You said yes. Please go to the hospital. | آپ نے ہاں کہا ہے۔ براہ کرم ہسپتال پہنچیں۔ | |
| 157 | `donor.requesterPhone` | Requester | درخواست دہندہ | |
| 158 | `donor.expiresAt` | Answer by {when} | جواب دیں: {when} | |
| 159 | `donor.offerClosed` | This request is already covered or has expired. Thank you. | یہ درخواست پوری ہو چکی ہے یا مدت ختم ہو گئی۔ شکریہ۔ | |
| 160 | `donor.pastOffers` | Earlier requests | پچھلی درخواستیں | |
| 161 | `join.title` | Become a donor | ڈونر بنیں | |
| 162 | `join.sub` | Takes about a minute. We only share your number with someone when you say yes to their request. | تقریباً ایک منٹ لگتا ہے۔ آپ کا نمبر صرف تب شیئر ہوتا ہے جب آپ کسی درخواست پر ہاں کہیں۔ | |
| 163 | `join.name` | Full name | پورا نام | |
| 164 | `join.phone` | Mobile number | موبائل نمبر | |
| 165 | `join.group` | Blood group | بلڈ گروپ | |
| 166 | `join.groupHint` | If you do not know it, ask the blood bank at your next visit. Do not guess. | اگر آپ کو معلوم نہیں تو اگلی بار بلڈ بینک سے پوچھ لیں۔ اندازہ نہ لگائیں۔ | |
| 167 | `join.sex` | Sex | جنس | |
| 168 | `join.male` | Male | مرد | |
| 169 | `join.female` | Female | عورت | |
| 170 | `join.other` | Other | دیگر | |
| 171 | `join.dob` | Date of birth | تاریخِ پیدائش | |
| 172 | `join.weight` | Weight | وزن | |
| 173 | `join.under50` | Under 50 kg | 50 کلو سے کم | |
| 174 | `join.over50` | 50 kg or more | 50 کلو یا زیادہ | |
| 175 | `join.area` | Your area | آپ کا علاقہ | |
| 176 | `join.areaPick` | Choose your area | اپنا علاقہ چنیں | |
| 177 | `join.last` | Last donation (optional) | آخری عطیہ (اختیاری) | |
| 178 | `join.consent` | We only share your number with someone when you say yes to their request. | آپ کا نمبر صرف تب شیئر ہوتا ہے جب آپ کسی درخواست پر ہاں کہیں۔ | |
| 179 | `join.consentLabel` | I agree to be contacted about blood requests near me. | میں اپنے قریب خون کی درخواستوں کے لیے رابطے کی اجازت دیتا یا دیتی ہوں۔ | |
| 180 | `join.submit` | Join as a donor | ڈونر کے طور پر شامل ہوں | |
| 181 | `join.precheck` | This is a pre-check. The blood bank makes the final decision. | یہ ابتدائی جانچ ہے۔ حتمی فیصلہ بلڈ بینک کرتا ہے۔ | |
| 182 | `join.done` | You are registered | آپ رجسٹر ہو گئے | |
| 183 | `donor.hi` | Hi {name} | السلام علیکم {name} | |
| 184 | `donor.available` | Available | دستیاب | |
| 185 | `donor.unavailable` | Not available | دستیاب نہیں | |
| 186 | `donor.snoozed` | Paused until {date} | {date} تک وقفہ | |
| 187 | `donor.snooze7` | Pause for 7 days | 7 دن کا وقفہ | |
| 188 | `donor.snooze30` | Pause for 30 days | 30 دن کا وقفہ | |
| 189 | `donor.resume` | Make me available | مجھے دستیاب کریں | |
| 190 | `donor.pause` | Not available | دستیاب نہیں | |
| 191 | `donor.open` | Open requests for you | آپ کے لیے کھلی درخواستیں | |
| 192 | `donor.noOffers` | No request needs you right now. We will message you when one does. | اس وقت کسی درخواست کو آپ کی ضرورت نہیں۔ ضرورت پڑنے پر ہم آپ کو پیغام دیں گے۔ | |
| 193 | `donor.history` | History | تاریخچہ | |
| 194 | `donor.helped` | {n} requests helped | {n} درخواستوں میں مدد | |
| 195 | `donor.lastDonation` | Last donation {date} | آخری عطیہ {date} | |
| 196 | `donor.noDonation` | No donation recorded yet | ابھی کوئی عطیہ درج نہیں | |
| 197 | `donor.stats` | Asked {a} times, replied {b}, accepted {c}, showed up {d}. | {a} بار پوچھا گیا، {b} کا جواب دیا، {c} قبول کیں، {d} میں پہنچے۔ | |
| 198 | `donor.delete` | Delete my account and data | میرا اکاؤنٹ اور ڈیٹا حذف کریں | |
| 199 | `donor.deleteConfirm` | Delete your account? Your name, number and location are removed. This cannot be undone. | اکاؤنٹ حذف کریں؟ آپ کا نام، نمبر اور مقام ہٹا دیا جائے گا۔ یہ واپس نہیں ہو سکتا۔ | |
| 200 | `donor.sample` | Sample donor | نمونہ ڈونر | |
| 201 | `donor.login` | Open your profile from the link we sent you, or register again. | ہمارے بھیجے ہوئے لنک سے اپنی پروفائل کھولیں، یا دوبارہ رجسٹر کریں۔ | |
| 202 | `donor.eligibleNow` | You are eligible now. | آپ ابھی اہل ہیں۔ | |
| 203 | `donor.eligibleFrom` | You can donate again from {date}. | آپ {date} سے دوبارہ عطیہ دے سکتے ہیں۔ | |

## F. Website: everything else

| # | Key | English | Urdu | Your verdict |
|---|---|---|---|---|
| 204 | `board.sample` | Sample | نمونہ | |
| 205 | `board.needed` | Needed | درکار | |
| 206 | `board.bagsOf` | {n} of {total} bags covered | {total} میں سے {n} بیگ پورے | |
| 207 | `board.ago.min` | {n} min ago | {n} منٹ پہلے | |
| 208 | `board.ago.hr` | {n} hr ago | {n} گھنٹے پہلے | |
| 209 | `board.justNow` | just now | ابھی | |
| 210 | `common.loading` | Loading | لوڈ ہو رہا ہے | |
| 211 | `common.retry` | Try again | دوبارہ کوشش کریں | |
| 212 | `common.close` | Close | بند کریں | |
| 213 | `common.save` | Save | محفوظ کریں | |
| 214 | `common.back` | Back | واپس | |
| 215 | `common.optional` | optional | اختیاری | |
| 216 | `common.error` | Something went wrong. Try again. | کچھ غلط ہو گیا۔ دوبارہ کوشش کریں۔ | |
| 217 | `common.sample` | Sample data | نمونے کا ڈیٹا | |
| 218 | `common.signOut` | Sign out | سائن آؤٹ | |
| 219 | `footer.maps` | Map data from OpenStreetMap contributors. | نقشے کا ڈیٹا اوپن اسٹریٹ میپ کے رضاکاروں سے۔ | |
| 220 | `footer.synthetic` | Demo donors and sample requests are synthetic. No real patient or donor data is used. | ڈیمو ڈونرز اور نمونے کی درخواستیں مصنوعی ہیں۔ کوئی حقیقی مریض یا ڈونر ڈیٹا استعمال نہیں ہوتا۔ | |

Total: 220 Urdu strings.
