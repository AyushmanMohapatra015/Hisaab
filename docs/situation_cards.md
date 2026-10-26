# Recording situation cards — 60 synthetic situations

HUMAN: ask at least three consenting speakers (including one woman) on at least two phones. Explain each situation, then let the speaker use natural Hindi/Hinglish rather than read a fixed transcript. All names, rates and payments below are fictional. Never use real wage data or personal identifiers. Save clean audio plus a truth JSON; record ambient noise separately and note its licence/consent.

Each card can generate several speaker recordings. Cards marked Hinglish can mix English naturally. A yes/no card needs the stated confirmation context. Include half-day and colloquial amounts without prompting exact wording. See `eval/corpus/README.md` for labels.

| # | स्थिति (Hindi) | Situation (English) |
|---|---|---|
| 1 | आज शर्मा जी: एक दिन, दिहाड़ी पाँच सौ, मिले दो सौ। | Sharma: today, one day at 500, received 200. |
| 2 | आज वर्मा जी: दो दिन, रेट चार सौ पचास, मिले तीन सौ। | Verma: two days at 450, received 300. |
| 3 | कल खान साहब: आधा दिन, रेट छह सौ, मिले सौ। | Khan: yesterday, half day at 600, received 100. |
| 4 | परसों शर्मा जी: तीन दिन, दिहाड़ी सात सौ, मिले हजार। | Sharma: two days ago, three days at 700, received 1000. |
| 5 | आज गुप्ता जी: एक दिन, रेट साढ़े तीन सौ, मिले डेढ़ सौ। | Gupta: today, one day at 350, received 150. |
| 6 | आज शर्मा जी की साइट पर one day, rate five hundred, payment two hundred। Hinglish। | Sharma site: one day, rate 500, payment 200. Hinglish. |
| 7 | कल वर्मा जी: डेढ़ दिन, दिहाड़ी आठ सौ, मिले पाँच सौ। | Verma: yesterday, 1.5 days at 800, received 500. |
| 8 | आज खान साहब: ढाई दिन, दिहाड़ी छह सौ, मिले हजार। | Khan: today, 2.5 days at 600, received 1000. |
| 9 | आज गुप्ता जी: चार दिन, रेट पाँच सौ, मिले बारह सौ। | Gupta: today, four days at 500, received 1200. |
| 10 | आज Sharma ji site पर two days, daily rate six hundred, मिले चार सौ। Hinglish। | Sharma site: two days at 600, received 400. Hinglish. |
| 11 | कल शर्मा जी: एक दिन, रेट नौ सौ, मिले पूरे नौ सौ। | Sharma: yesterday, one day at 900, all 900 received. |
| 12 | आज वर्मा जी: पाँच दिन, रेट चार सौ, मिले पंद्रह सौ। | Verma: today, five days at 400, received 1500. |
| 13 | आज खान साहब: एक दिन, दिहाड़ी पाँच हजार, मिले सौ। बड़ी रकम पर सवाल अपेक्षित। | Khan: today, one day at 5000, received 100; expect a plausibility check. |
| 14 | Verma ji: आधा दिन work, rate eight hundred, payment one hundred। Hinglish। | Verma: half day at 800, received 100. Hinglish. |
| 15 | आज शर्मा जी: दो दिन, रेट पाँच सौ, मिले तीन सौ। वही स्थिति दस मिनट में दोहराएँ। | Sharma: two days at 500, received 300; repeat within ten minutes. |
| 16 | आज शर्मा जी के यहाँ काम किया, एक दिन की दिहाड़ी छह सौ; कुछ नहीं मिला। | Sharma: today one day at 600, no payment. |
| 17 | कल वर्मा जी: दो दिन काम, दिहाड़ी साढ़े चार सौ। | Verma: yesterday two days at 450. |
| 18 | परसों खान साहब: आधा दिन काम, दिहाड़ी सात सौ। | Khan: two days ago half day at 700. |
| 19 | आज गुप्ता जी के यहाँ काम किया; दिहाड़ी बताना भूल जाएँ। | Gupta: worked today; deliberately omit the rate. |
| 20 | आज एक दिन काम, रेट पाँच सौ; मालिक का नाम न बताएँ। | One day today at 500; omit employer. |
| 21 | Sharma ji site पर today work, daily rate six hundred। Hinglish। | Sharma: today work at 600. Hinglish. |
| 22 | आज वर्मा जी के यहाँ आठ घंटे काम किया। | Verma: worked eight hours today; expect days-only guidance. |
| 23 | आज शर्मा जी और वर्मा जी दोनों के यहाँ काम किया। | Worked for both Sharma and Verma today; expect one-at-a-time clarification. |
| 24 | शर्मा जी से आज दो सौ रुपये मिले। | Received 200 from Sharma today. |
| 25 | कल वर्मा जी ने पाँच सौ दिए। | Verma paid 500 yesterday. |
| 26 | खान साहब से डेढ़ सौ मिले। | Received 150 from Khan. |
| 27 | गुप्ता जी ने अठारह सौ रुपये दिए। | Gupta paid 1800. |
| 28 | Sharma ji से payment three hundred मिला। Hinglish। | Received payment 300 from Sharma. Hinglish. |
| 29 | आज वर्मा जी से पैसे मिले; रकम छोड़ दें। | Verma paid today; deliberately omit amount. |
| 30 | खान साहब से दो-तीन सौ मिले; अनुमान जैसा बोलें। | Khan paid two-or-three hundred; an ambiguous range. |
| 31 | गुप्ता जी से पौने पाँच सौ मिले। | Received 475 from Gupta. |
| 32 | शर्मा जी से पाँच सौ एडवांस मिले। | Sharma paid a 500 advance. |
| 33 | वर्मा जी से एक हजार पेशगी मिली। | Verma paid a 1000 advance. |
| 34 | खान साहब ने ढाई सौ एडवांस दिया। | Khan paid a 250 advance. |
| 35 | Gupta ji से advance two thousand मिला। Hinglish। | Gupta paid a 2000 advance. Hinglish. |
| 36 | शर्मा जी का कितना बाकी है पूछें। | Ask Sharma's outstanding balance. |
| 37 | वर्मा जी का हिसाब बताने को कहें। | Ask for Verma's balance. |
| 38 | खान साहब को कितना देना है पूछें। | Ask how much Khan owes. |
| 39 | गुप्ता जी का बाकी कितना है पूछें। | Ask Gupta's outstanding balance. |
| 40 | सबका हिसाब बताने को कहें। | Ask for everyone's balances. |
| 41 | सभी का हिसाब बताने को कहें, बिना नाम के। | Ask for all balances without naming an employer. |
| 42 | कोई मालिक चुनें जिसका रिकॉर्ड खाली है; उसका बाकी पूछें। | Ask for an employer with no entries. |
| 43 | मालिक का नाम छोड़े बिना/छोड़कर बाकी पूछें जब कई मालिक हों। | Ask a balance while omitting the employer with multiple employers present. |
| 44 | आखिरी एंट्री हटाने को कहें; अभी पुष्टि न करें। | Ask to remove the last entry; wait for read-back. |
| 45 | आखिरी वाला हटाओ कहें और फिर हाँ बोलें। | Ask to undo, then confirm yes. |
| 46 | गलती का एहसास हो: गलत कहें जब कोई पुष्टि लंबित न हो। | Say wrong while idle; expect undo intent. |
| 47 | एंट्री हटाने को कहें, फिर नहीं बोलें। | Ask to undo, then reject it. |
| 48 | सही हिसाब सुनकर हाँ बोलें। | Say yes after a correct read-back. |
| 49 | सही हिसाब सुनकर ठीक है बोलें। | Say okay after a correct read-back. |
| 50 | सही हिसाब सुनकर बिल्कुल बोलें। | Say certainly after a correct read-back. |
| 51 | गलत रकम सुनकर नहीं बोलें। | Say no after a wrong amount. |
| 52 | गलत मालिक सुनकर गलत बोलें जब पुष्टि लंबित हो। | Say wrong while confirmation is pending. |
| 53 | हिसाब सुनकर रुको, फिर से बोलें। | Say stop/repeat after a read-back. |
| 54 | आज शर्मा जी: आधा दिन, दिहाड़ी पाँच सौ। | Sharma: half day today at 500. |
| 55 | आज वर्मा जी: डेढ़ दिन, दिहाड़ी ढाई हजार। | Verma: 1.5 days at 2500. |
| 56 | खान साहब से सवा सौ मिले। | Received 125 from Khan. |
| 57 | गुप्ता जी से पौने दो सौ मिले। | Received 175 from Gupta. |
| 58 | शर्मा जी से साढ़े तीन सौ मिले। | Received 350 from Sharma. |
| 59 | वर्मा जी से सवा पाँच सौ मिले। | Received 525 from Verma. |
| 60 | खान साहब से डेढ़ हजार मिले। | Received 1500 from Khan. |

Coverage overlaps intentionally: Hinglish and fractions also occur in work/payment cards. Before labelling, resolve the exact employer spelling, recording date and intended fields with the speaker. Cards containing unsupported English number words are useful failure cases; do not rewrite transcripts to make the parser pass.
