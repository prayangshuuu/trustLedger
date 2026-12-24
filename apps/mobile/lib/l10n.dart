/// UI strings. Bangla is the default language; English is the toggle.
const Map<String, Map<String, String>> _strings = {
  'app_name': {'bn': 'ট্রাস্টলেজার', 'en': 'TrustLedger'},
  'tagline': {
    'bn': 'আপনার ফোনের অভ্যাসই আপনার ক্রেডিট পরিচয়। ন্যায্য, গোপনীয় ও ব্যাখ্যাযোগ্য।',
    'en': 'Your phone habits become your credit identity. Fair, private and explainable.',
  },
  'start': {'bn': 'শুরু করুন', 'en': 'Get started'},
  'use_own_data': {'bn': 'নিজের তথ্য দিয়ে যাচাই করুন', 'en': 'Use my own data'},
  'try_demo': {'bn': 'ডেমো চেষ্টা করুন', 'en': 'Try a demo'},
  'hide_demo': {'bn': 'ডেমো লুকান', 'en': 'Hide demo'},
  'demo_mode': {'bn': 'ডেমো মোড: একটি চরিত্র বেছে নিন', 'en': 'Demo mode: pick a persona'},
  'consent_title': {'bn': 'আপনার সম্মতি', 'en': 'Your consent'},
  'consent_intro': {
    'bn': 'কোন তথ্য ব্যবহার করা যাবে আপনি ঠিক করুন। যেকোনো সময় সেটিংস থেকে বন্ধ করতে পারবেন।',
    'en': 'You decide which data we may use. You can turn any of it off later in Settings.',
  },
  'src_sms': {'bn': 'লেনদেনের এসএমএস', 'en': 'Transaction SMS'},
  'src_sms_d': {
    'bn': 'মোবাইল ওয়ালেটের এসএমএস থেকে শুধু হিসাব (আয়, বিল, সঞ্চয়)। কাঁচা এসএমএস সংরক্ষণ হয় না।',
    'en': 'Only totals from wallet SMS (income, bills, savings). Raw SMS is never stored.',
  },
  'src_bills': {'bn': 'ইউটিলিটি বিল', 'en': 'Utility bills'},
  'src_bills_d': {'bn': 'বিল সময়মতো দিচ্ছেন কিনা দেখতে।', 'en': 'To see if bills are paid on time.'},
  'src_recharge': {'bn': 'মোবাইল রিচার্জ', 'en': 'Mobile recharge'},
  'src_recharge_d': {'bn': 'রিচার্জের নিয়মিততা।', 'en': 'How regularly you recharge.'},
  'src_ocr': {'bn': 'বিলের ছবি (ওসিআর)', 'en': 'Bill photos (OCR)'},
  'src_ocr_d': {
    'bn': 'ছবি এনক্রিপ্ট করে সর্বোচ্চ ৩০ দিন রাখা হয়।',
    'en': 'Photos are encrypted and kept for at most 30 days.',
  },
  'src_farm': {'bn': 'ধান চাষ', 'en': 'Rice farming'},
  'src_farm_d': {
    'bn':
        'স্যাটেলাইটের ছবিতে জমির ফসল দেখে মৌসুমি আয় হিসাব করতে। জমির অবস্থান নাসার তথ্যসেবায় পাঠানো হয়, আপনার পরিচয় নয়।',
    'en':
        'To estimate seasonal income from satellite images of your field. The field’s location is sent to a NASA data service, without your identity.',
  },
  'farm_intro': {
    'bn':
        'জমিতে দাঁড়িয়ে “আমার অবস্থান” চাপুন, অথবা মানচিত্র থেকে অবস্থান লিখুন। আমরা অবস্থান সংরক্ষণ করি না।',
    'en': 'Stand in your field and use your location, or enter it from a map. We don’t store the location.',
  },
  'farm_crops': {'bn': 'কোন ধান চাষ করেন?', 'en': 'Which rice do you grow?'},
  'crop_boro': {'bn': 'বোরো', 'en': 'Boro'},
  'crop_aman': {'bn': 'আমন', 'en': 'Aman'},
  'farm_area': {'bn': 'জমির পরিমাণ (শতাংশ)', 'en': 'Field size (decimals)'},
  'latitude': {'bn': 'অক্ষাংশ', 'en': 'Latitude'},
  'longitude': {'bn': 'দ্রাঘিমাংশ', 'en': 'Longitude'},
  'farm_here': {'bn': 'আমার অবস্থান', 'en': 'Use my location'},
  'farm_check': {'bn': 'জমি যাচাই করুন', 'en': 'Check my field'},
  'farm_checking': {
    'bn': 'স্যাটেলাইটের ছবি দেখা হচ্ছে। এক মিনিট পর্যন্ত লাগতে পারে।',
    'en': 'Checking satellite images. This can take up to a minute.',
  },
  'farm_outside': {
    'bn': 'অবস্থানটি বাংলাদেশের বাইরে। সংখ্যাগুলো যাচাই করুন।',
    'en': 'This location is outside Bangladesh. Check the numbers.',
  },
  'farm_no_location': {
    'bn': 'অবস্থান পাওয়া যায়নি। মানচিত্র থেকে সংখ্যাগুলো লিখুন।',
    'en': 'We couldn’t get your location. Enter the numbers from a map.',
  },
  'farm_seen': {'bn': 'গত মৌসুমে ফসল দেখা গেছে', 'en': 'crop seen last season'},
  'farm_not_seen': {
    'bn': 'গত মৌসুমে ফসল দেখা যায়নি, তাই আয় ধরা হয়নি',
    'en': 'no crop seen last season, so no income was counted',
  },
  'farm_cloudy': {
    'bn': 'মেঘের কারণে দেখা যায়নি, তাই আয় ধরা হয়নি',
    'en': 'too cloudy to check, so no income was counted',
  },
  'farm_income': {'bn': 'ফসলের মূল্য', 'en': 'Harvest value'},
  'farm_cost': {'bn': 'চাষের খরচ', 'en': 'Growing cost'},
  'farm_estimate': {
    'bn': 'জাতীয় গড় ফলন ও দামের ভিত্তিতে আনুমানিক হিসাব। একজন কর্মকর্তা এটি যাচাই করবেন।',
    'en': 'An estimate from national average yields and prices. A staff member will check it.',
  },
  'khata': {'bn': 'খাতার পাতা', 'en': 'Khata page'},
  'khata_entries': {'bn': 'টি হিসাব', 'en': 'entries'},
  'khata_in': {'bn': 'পেয়েছি', 'en': 'Received'},
  'khata_out': {'bn': 'বাকি দিয়েছি', 'en': 'Given on credit'},
  'khata_check': {
    'bn': 'ছবি পড়তে ভুল হতে পারে। খাতার সঙ্গে প্রতিটি লাইন মিলিয়ে নিন, তারপর সেভ করুন।',
    'en': 'The photo may be misread. Compare every line with your khata, then save.',
  },
  'khata_unchecked': {'bn': 'মিলিয়ে না নিলে গণনা হবে না', 'en': 'Won’t count until you check it'},
  'khata_customer': {'bn': 'ক্রেতার নাম', 'en': 'Customer'},
  'khata_add': {'bn': 'লাইন যোগ করুন', 'en': 'Add a line'},
  'khata_unsure': {'bn': 'এই সংখ্যাটি অস্পষ্ট', 'en': 'This number was unclear'},
  'after_harvest': {
    'bn': 'কিস্তি শুরু হবে আপনার ফসল তোলার পর।',
    'en': 'Repayments start after your harvest.',
  },
  'next_due': {'bn': 'পরের কিস্তি:', 'en': 'Next payment:'},
  'src_bhorsha': {'bn': 'ভরসা কথোপকথন', 'en': 'Bhorsha chat'},
  'src_bhorsha_d': {
    'bn': 'ইতিহাস না থাকলে ১৪টি সহজ প্রশ্ন।',
    'en': '14 simple questions if you have no history.',
  },
  'continue': {'bn': 'এগিয়ে যান', 'en': 'Continue'},
  'connect_title': {'bn': 'তথ্য যুক্ত করুন', 'en': 'Connect your data'},
  'import_sms': {'bn': 'নমুনা এসএমএস আনুন', 'en': 'Import sample SMS'},
  'sms_loaded': {'bn': 'টি এসএমএস প্রস্তুত', 'en': 'SMS ready'},
  'upload_bill': {'bn': 'বিলের ছবি আপলোড করুন', 'en': 'Upload a bill photo'},
  'bill_done': {'bn': 'বিল পড়া হয়েছে', 'en': 'Bill read'},
  'web_sms_note': {
    'bn': 'লেনদেনের এসএমএস পেস্ট করুন। আমরা একবার পড়ে শুধু হিসাব রাখি; কাঁচা এসএমএস সংরক্ষণ হয় না।',
    'en': 'Paste your transaction SMS. We read them once and keep only the totals; raw SMS is never stored.',
  },
  'paste_sms_hint': {'bn': 'প্রতি লাইনে একটি এসএমএস পেস্ট করুন', 'en': 'Paste one SMS per line'},
  'use_pasted': {'bn': 'পেস্ট করা এসএমএস ব্যবহার করুন', 'en': 'Use pasted SMS'},
  'upload_txt': {'bn': '.txt ফাইল', 'en': '.txt file'},
  'choose_photo': {'bn': 'ছবি বেছে নিন', 'en': 'Choose photo'},
  'take_photo': {'bn': 'ক্যামেরা', 'en': 'Camera'},
  'drop_hint': {'bn': 'অথবা ছবি এখানে টেনে আনুন', 'en': 'or drop a photo anywhere'},
  'get_score': {'bn': 'আমার স্কোর দেখুন', 'en': 'See my score'},
  'review_title': {'bn': 'তথ্য পর্যালোচনা ও সংশোধন', 'en': 'Review Extracted Data'},
  'review_intro': {
    'bn': 'নিচের তথ্যগুলো যাচাই করুন। ভুল থাকলে পরিবর্তন বা মুছে ফেলতে পারেন।',
    'en': 'Please review the extracted data. You can edit or remove any incorrect rows.',
  },
  'low_confidence': {'bn': 'যাচাই প্রয়োজন', 'en': 'Verify'},
  'confirm_data': {'bn': 'নিশ্চিত করুন এবং স্কোর হিসাব করুন', 'en': 'Confirm & Calculate Score'},
  'data_quality_title': {'bn': 'তথ্যের মান ও সত্যতা', 'en': 'Data Quality & Verification'},
  'sources_used': {'bn': 'ব্যবহৃত উৎস', 'en': 'Sources used'},
  'months_covered': {'bn': 'লেনদেনের সময়কাল', 'en': 'Time period'},
  'transactions_count': {'bn': 'মোট লেনদেন', 'en': 'Total transactions'},
  'data_confidence': {'bn': 'তথ্যের নির্ভরযোগ্যতা', 'en': 'Data confidence'},
  'edit': {'bn': 'সম্পাদনা', 'en': 'Edit'},
  'delete': {'bn': 'মুছুন', 'en': 'Delete'},
  'save': {'bn': 'সংরক্ষণ', 'en': 'Save'},
  'amount': {'bn': 'পরিমাণ (৳)', 'en': 'Amount (BDT)'},
  'type': {'bn': 'ধরন', 'en': 'Type'},
  'provider': {'bn': 'প্রতিষ্ঠান', 'en': 'Provider'},
  'date': {'bn': 'তারিখ', 'en': 'Date'},
  'err_deepseek_down': {
    'bn': 'এআই সার্ভিস সাময়িকভাবে সংযোগহীন। কিছুক্ষণ পর আবার চেষ্টা করুন।',
    'en': 'AI service is temporarily unavailable. Please retry shortly.',
  },
  'processing': {'bn': 'আপনার তথ্য যাচাই হচ্ছে…', 'en': 'Checking your data…'},
  'step_data_agent': {'bn': 'তথ্য প্রস্তুত', 'en': 'Data prepared'},
  'step_bhorsha_router': {'bn': 'ইতিহাস যাচাই', 'en': 'History checked'},
  'step_scoring_agent': {'bn': 'স্কোর হিসাব', 'en': 'Score computed'},
  'step_explainer_agent': {'bn': 'কারণ ব্যাখ্যা', 'en': 'Reasons explained'},
  'step_fairness_agent': {'bn': 'ন্যায্যতা যাচাই', 'en': 'Fairness checked'},
  'step_finalize': {'bn': 'সিদ্ধান্ত সংরক্ষিত', 'en': 'Decision saved'},
  'your_score': {'bn': 'আপনার ট্রাস্টলেজার স্কোর', 'en': 'Your TrustLedger score'},
  'band_Excellent': {'bn': 'চমৎকার', 'en': 'Excellent'},
  'band_Good': {'bn': 'ভালো', 'en': 'Good'},
  'band_Fair': {'bn': 'মোটামুটি', 'en': 'Fair'},
  'band_Building': {'bn': 'গড়ে উঠছে', 'en': 'Building'},
  'why': {'bn': 'কেন এই স্কোর?', 'en': 'Why this score?'},
  'helped': {'bn': 'যা সাহায্য করেছে', 'en': 'What helped'},
  'improve': {'bn': 'যা উন্নত করা যায়', 'en': 'What to improve'},
  'tips': {'bn': 'পরামর্শ', 'en': 'Tips'},
  'source': {'bn': 'সূত্র', 'en': 'Source'},
  'see_offer': {'bn': 'ঋণ প্রস্তাব দেখুন', 'en': 'See loan offer'},
  'offer_title': {'bn': 'আপনার ঋণ প্রস্তাব', 'en': 'Your loan offer'},
  'offer_amount': {'bn': 'ঋণের পরিমাণ', 'en': 'Loan amount'},
  'installments': {'bn': '৩ মাসিক কিস্তি', 'en': '3 monthly installments'},
  'accept': {'bn': 'গ্রহণ করুন', 'en': 'Accept'},
  'review': {
    'bn': 'আপনার আবেদনটি একজন কর্মকর্তা দেখবেন। ফল শীঘ্রই জানানো হবে।',
    'en': 'A loan officer will review your application soon.',
  },
  'rejected': {
    'bn': 'এবার অনুমোদন হয়নি। নিচের পরামর্শগুলো মানলে স্কোর বাড়বে।',
    'en': 'Not approved this time. Following the tips below will raise your score.',
  },
  'repay_title': {'bn': 'কিস্তি ও ঋণসীমা', 'en': 'Repayments and limit'},
  'pay_installment': {'bn': 'কিস্তি পরিশোধ করুন', 'en': 'Pay installment'},
  'paid_on_time': {'bn': 'সময়মতো পরিশোধ', 'en': 'Paid on time'},
  'limit_ladder': {'bn': 'ঋণসীমার সিঁড়ি', 'en': 'Limit ladder'},
  'ladder_hint': {
    'bn': 'পরপর ৩টি কিস্তি সময়মতো দিলে ঋণসীমা ২০% বাড়ে।',
    'en': '3 on-time installments raise your limit by 20%.',
  },
  'unlock_limit': {'bn': 'নতুন ঋণসীমা চালু করুন', 'en': 'Unlock new limit'},
  'current_limit': {'bn': 'বর্তমান ঋণসীমা', 'en': 'Current limit'},
  'bhorsha_title': {'bn': 'ভরসা কথোপকথন', 'en': 'Bhorsha chat'},
  'bhorsha_intro': {
    'bn': 'আপনার কোনো ওয়ালেট ইতিহাস নেই, তাই কিছু সহজ প্রশ্ন করব। নিজের অভিজ্ঞতা থেকে উত্তর দিন।',
    'en': 'You have no wallet history, so I will ask a few simple questions. Answer from your own life.',
  },
  'type_answer': {'bn': 'আপনার উত্তর লিখুন…', 'en': 'Type your answer…'},
  'send': {'bn': 'পাঠান', 'en': 'Send'},
  'bhorsha_done': {'bn': 'মূল্যায়ন শেষ! স্কোর দেখুন', 'en': 'Done! See your score'},
  'settings': {'bn': 'সেটিংস', 'en': 'Settings'},
  'active_consents': {'bn': 'চালু সম্মতি', 'en': 'Active consents'},
  'revoke': {'bn': 'বন্ধ করুন', 'en': 'Revoke'},
  'delete_data': {'bn': 'আমার সব তথ্য মুছুন', 'en': 'Delete all my data'},
  'delete_confirm': {
    'bn': 'আপনার সব তথ্য স্থায়ীভাবে মুছে যাবে। নিশ্চিত?',
    'en': 'All your data will be permanently deleted. Are you sure?',
  },
  'deleted': {'bn': 'আপনার সব তথ্য মুছে ফেলা হয়েছে।', 'en': 'All your data has been deleted.'},
  'cancel': {'bn': 'বাতিল', 'en': 'Cancel'},
  'confirm': {'bn': 'হ্যাঁ, মুছুন', 'en': 'Yes, delete'},
  'retry': {'bn': 'আবার চেষ্টা করুন', 'en': 'Try again'},
  'err_network': {
    'bn': 'ইন্টারনেট সংযোগ পাওয়া যাচ্ছে না। সংযোগ দেখে আবার চেষ্টা করুন।',
    'en': 'No internet connection. Check your connection and try again.',
  },
  'err_server': {
    'bn': 'সার্ভারে সমস্যা হয়েছে। কিছুক্ষণ পর আবার চেষ্টা করুন।',
    'en': 'Server problem. Please try again shortly.',
  },
  'err_consent': {'bn': 'এই কাজের জন্য আপনার সম্মতি প্রয়োজন।', 'en': 'Your consent is needed for this.'},
  'err_generic': {'bn': 'কিছু একটা ভুল হয়েছে।', 'en': 'Something went wrong.'},
  'home': {'bn': 'প্রথম পাতা', 'en': 'Home'},
};

String tr(String key, String lang) => _strings[key]?[lang] ?? _strings[key]?['en'] ?? key;

const _bnDigits = ['০', '১', '২', '৩', '৪', '৫', '৬', '৭', '৮', '৯'];

/// Format a number with Bangla digits when the language is Bangla.
String num2(num value, String lang) {
  final s = value is int ? value.toString() : value.toStringAsFixed(0);
  if (lang != 'bn') return s;
  return s.split('').map((c) => int.tryParse(c) != null ? _bnDigits[int.parse(c)] : c).join();
}

const _monthsBn = [
  'জানু',
  'ফেব্রু',
  'মার্চ',
  'এপ্রিল',
  'মে',
  'জুন',
  'জুলাই',
  'আগস্ট',
  'সেপ্টে',
  'অক্টো',
  'নভে',
  'ডিসে',
];
const _monthsEn = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/// "2027-05" -> "May 2027"
String monthName(String iso, String lang) {
  final p = iso.split('-');
  return '${(lang == 'bn' ? _monthsBn : _monthsEn)[int.parse(p[1]) - 1]} ${num2(int.parse(p[0]), lang)}';
}

/// "2027-05-01" -> "1 May 2027"
String shortDate(String iso, String lang) =>
    '${num2(int.parse(iso.split('-')[2]), lang)} ${monthName(iso.substring(0, 7), lang)}';
