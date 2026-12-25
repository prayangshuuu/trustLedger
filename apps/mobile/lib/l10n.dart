/// UI strings. Bangla is the default language; English is the toggle.
const Map<String, Map<String, String>> _strings = {
  'app_name': {'bn': 'ট্রাস্টলেজার', 'en': 'TrustLedger'},
  'tagline': {
    'bn': 'আপনার ফোনের অভ্যাসই আপনার ক্রেডিট পরিচয়। ন্যায্য, গোপনীয় ও ব্যাখ্যাযোগ্য।',
    'en': 'Your phone habits become your credit identity. Fair, private and explainable.',
  },
  'welcome_title': {
    'bn': 'প্রতিদিনের লেনদেন থেকেই আপনার ক্রেডিট স্কোর।',
    'en': 'A credit score from your everyday finances.',
  },
  'start': {'bn': 'শুরু করুন', 'en': 'Get started'},
  'use_own_data': {'bn': 'নিজের তথ্য দিয়ে যাচাই করুন', 'en': 'Use my own data'},
  'try_demo': {'bn': 'নমুনা অ্যাকাউন্টে প্রবেশ করুন', 'en': 'Sign in with a sample account'},
  'demo_mode': {'bn': 'পাসওয়ার্ড লাগবে না। সব তথ্য কৃত্রিম।', 'en': 'No password needed. All the data is made up.'},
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
    'bn': 'জমিতে দাঁড়িয়ে “আমার অবস্থান” চাপুন, অথবা মানচিত্র থেকে অবস্থান লিখুন। আমরা অবস্থান সংরক্ষণ করি না।',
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
  'after_harvest': {'bn': 'কিস্তি শুরু হবে আপনার ফসল তোলার পর।', 'en': 'Repayments start after your harvest.'},
  'next_due': {'bn': 'পরের কিস্তি:', 'en': 'Next payment:'},
  'src_bhorsha': {'bn': 'ভরসা কথোপকথন', 'en': 'Bhorsha chat'},
  'src_bhorsha_d': {'bn': 'ইতিহাস না থাকলে ১৪টি সহজ প্রশ্ন।', 'en': '14 simple questions if you have no history.'},
  'continue': {'bn': 'এগিয়ে যান', 'en': 'Continue'},
  'connect_title': {'bn': 'তথ্য যুক্ত করুন', 'en': 'Connect your data'},
  'import_sms': {'bn': 'নমুনা এসএমএস আনুন', 'en': 'Import sample SMS'},
  'sms_loaded': {'bn': 'টি এসএমএস প্রস্তুত', 'en': 'SMS ready'},
  'upload_bill': {'bn': 'বিলের ছবি আপলোড করুন', 'en': 'Upload a bill photo'},
  'khata_done': {'bn': 'খাতার পাতা পড়া হয়েছে', 'en': 'Khata page read'},
  'terms_title': {'bn': 'ঋণের শর্ত', 'en': 'Loan terms'},
  'terms_rate': {'bn': 'বার্ষিক সুদের হার', 'en': 'Yearly interest rate'},
  'terms_fees': {'bn': 'ফি ও অন্যান্য খরচ', 'en': 'Fees and other charges'},
  'terms_total': {'bn': 'মোট পরিশোধ', 'en': 'Total to repay'},
  'terms_sample': {
    'bn':
        'এগুলো নমুনা শর্ত, কোনো আসল টাকা লেনদেন হয় না। আসল ঋণে সুদ ও ফি ঋণদাতা ঠিক করবে, আর গ্রহণের আগে তা এখানে দেখানো হবে।',
    'en':
        'These are sample terms and no real money moves. For a real loan, the lender sets the interest and fees, and you will see them here before you accept.',
  },
  'terms_agree': {'bn': 'আমি শর্তগুলো পড়েছি এবং মেনে নিচ্ছি', 'en': 'I have read these terms and agree to them'},
  'ask_person': {'bn': 'একজন কর্মকর্তাকে দেখতে বলুন', 'en': 'Ask a person to check'},
  'ask_person_note': {
    'bn': 'ফল ঠিক মনে না হলে একজন ঋণ কর্মকর্তাকে আপনার আবেদন দেখতে বলতে পারেন।',
    'en': 'If this looks wrong, you can ask a loan officer to look at your application.',
  },
  'asked_person': {
    'bn': 'আপনার আবেদন একজন ঋণ কর্মকর্তার কাছে পাঠানো হয়েছে।',
    'en': 'Your application has been sent to a loan officer.',
  },
  'my_data': {'bn': 'আমার তথ্য', 'en': 'My data'},
  'notice_title': {'bn': 'গোপনীয়তার বিবরণ', 'en': 'Privacy notice'},
  'notice_read': {'bn': 'গোপনীয়তার বিবরণ পড়ুন', 'en': 'Read the privacy notice'},
  'notice_abroad': {
    'bn': 'আপনার তথ্য বাংলাদেশের বাইরের একটি সার্ভারে প্রক্রিয়া করা হয়।',
    'en': 'Your data is processed on a server outside Bangladesh.',
  },
  'notice_use_t': {'bn': 'আমরা কী ব্যবহার করি', 'en': 'What we use'},
  'notice_use': {
    'bn': 'শুধু আপনি যে উৎসগুলো চালু করেন। এসএমএস ও স্টেটমেন্ট একবার পড়ে আমরা মোট হিসাব রাখি, মূল লেখা রাখি না।',
    'en':
        'Only the sources you switch on. We read messages and statements once and keep the totals, not the text itself.',
  },
  'notice_group': {
    'bn':
        'লিঙ্গ, এলাকা ও বিভাগ আমরা জানতে চাই অনুমোদন ন্যায্য হচ্ছে কি না দেখতে। এগুলো আপনার স্কোরের অংশ নয়, তবে অনুমোদনের সীমা দলভেদে আলাদা।',
    'en':
        'We ask for your gender, area and division to check that approvals are fair. They are not part of your score, but the approval cut-off differs by group.',
  },
  'notice_where_t': {'bn': 'তথ্য কোথায় যায়', 'en': 'Where your data goes'},
  'notice_ai': {
    'bn': 'ফোন ও পরিচয়পত্রের নম্বর বাদ দিয়ে কিছু লেখা বাংলাদেশের বাইরের এআই সেবা ডিপসিকে পাঠানো হয়।',
    'en': 'Some text is sent to DeepSeek, an AI service outside Bangladesh, after phone and ID numbers are removed.',
  },
  'notice_farm': {
    'bn': 'ধানের জমি যাচাই করলে জমির অবস্থান নাম ছাড়া নাসার একটি সেবায় পাঠানো হয়।',
    'en': 'If you check a rice field, its location is sent to a NASA service without your name.',
  },
  'notice_keep_t': {'bn': 'কতদিন রাখা হয়', 'en': 'How long we keep it'},
  'notice_keep': {
    'bn': 'ছবি সর্বোচ্চ ৩০ দিনের মতো। বাকি তথ্য আপনি মুছে না ফেলা পর্যন্ত।',
    'en': 'Photos for about 30 days. Everything else until you delete it.',
  },
  'notice_rights_t': {'bn': 'আপনি যা করতে পারেন', 'en': 'What you can do'},
  'notice_rights': {
    'bn':
        'সেটিংস থেকে যেকোনো সময় সম্মতি বন্ধ করতে, তথ্যের কপি নিতে বা সব মুছে ফেলতে পারবেন। আবেদন নাকচ হলে একজন ঋণ কর্মকর্তাকে দেখতে বলতে পারবেন।',
    'en':
        'In Settings you can withdraw consent, get a copy of your data or delete everything at any time. If you are declined, you can ask a loan officer to look.',
  },
  'notice_test_t': {'bn': 'এটি পরীক্ষামূলক সেবা', 'en': 'This is a test service'},
  'notice_test': {
    'bn': 'ট্রাস্টলেজার ব্যাংক নয়, এখানে আসল ঋণ দেওয়া হয় না। অন্য কারও তথ্য যোগ করবেন না।',
    'en': 'TrustLedger is not a bank and gives no real loans here. Do not add another person’s records.',
  },
  'copy_data': {'bn': 'আমার তথ্য কপি করুন', 'en': 'Copy my data'},
  'data_copied': {
    'bn': 'কপি হয়েছে। নোট বা ইমেইলে পেস্ট করে রাখুন।',
    'en': 'Copied. Paste it into a note or an email to keep it.',
  },
  'ev_asked': {'bn': 'আবেদনকারী দেখতে বলেছেন', 'en': 'Borrower asked for a check'},
  'yes': {'bn': 'হ্যাঁ', 'en': 'Yes'},
  'email': {'bn': 'ইমেইল', 'en': 'Email'},
  'email_hint': {'bn': 'সাইন ইনের কোড এই ঠিকানায় যাবে।', 'en': 'Your sign-in codes go to this address.'},
  'email_add': {
    'bn': 'এই অ্যাকাউন্টে ইমেইল নেই। কোড পেতে একটি ইমেইল যোগ করুন।',
    'en': 'This account has no email yet. Add one to get your code.',
  },
  'email_taken': {'bn': 'এই ইমেইলে আগে থেকেই একটি অ্যাকাউন্ট আছে।', 'en': 'This email already has an account.'},
  'code_title': {'bn': 'ইমেইলের কোড দিন', 'en': 'Enter the code from your email'},
  'code_sent': {
    'bn': '{email} ঠিকানায় ৬ সংখ্যার কোড পাঠিয়েছি। না পেলে স্প্যাম ফোল্ডার দেখুন।',
    'en': 'We sent a 6-digit code to {email}. If you can’t find it, check your spam folder.',
  },
  'code': {'bn': 'কোড', 'en': 'Code'},
  'code_resend': {'bn': 'নতুন কোড পাঠান', 'en': 'Send a new code'},
  'code_resent': {'bn': 'নতুন কোড পাঠানো হয়েছে।', 'en': 'A new code is on its way.'},
  'code_wrong': {'bn': 'কোডটি মেলেনি। আবার দেখে লিখুন।', 'en': 'That code is not right. Check it and try again.'},
  'step_expired': {'bn': 'সময় শেষ হয়ে গেছে। আবার শুরু করুন।', 'en': 'This sign-in has expired. Start again.'},
  'try_later': {
    'bn': 'অনেকবার চেষ্টা হয়েছে। একটু পরে আবার চেষ্টা করুন।',
    'en': 'Too many tries. Wait a little and try again.',
  },
  'mail_failed': {
    'bn': 'কোড পাঠানো যায়নি। একটু পরে আবার চেষ্টা করুন।',
    'en': 'We couldn’t send the code. Try again in a moment.',
  },
  'bio_title': {'bn': 'আঙুলের ছাপ বা মুখ যাচাই', 'en': 'Check your fingerprint or face'},
  'bio_note': {
    'bn': 'যাচাই হয় আপনার ডিভাইসেই। আপনার আঙুলের ছাপ বা মুখের ছবি আমাদের কাছে আসে না।',
    'en': 'Your device does the check. Your fingerprint or face is never sent to us.',
  },
  'bio_button': {'bn': 'আঙুলের ছাপ বা মুখ দিয়ে এগিয়ে যান', 'en': 'Continue with fingerprint or face'},
  'bio_failed': {'bn': 'যাচাই হয়নি। আবার চেষ্টা করুন।', 'en': 'The check didn’t go through. Try again.'},
  'bio_missing': {
    'bn': 'এই ডিভাইসে আঙুলের ছাপ বা মুখ যাচাই চালু নেই। ডিভাইসের সেটিংসে চালু করুন, অথবা অন্য ডিভাইস ব্যবহার করুন।',
    'en':
        'Fingerprint or face check is not set up on this device. Turn it on in the device settings, or use another device.',
  },
  'start_again': {'bn': 'আবার শুরু করুন', 'en': 'Start again'},
  'amount_limit': {'bn': 'সর্বোচ্চ ৳ ৫০,০০০', 'en': 'Up to ৳ 50,000'},
  'existing_loans': {'bn': 'অন্য ঋণের মাসিক কিস্তি (৳)', 'en': 'Monthly payments on other loans (BDT)'},
  'existing_hint': {'bn': 'অন্য ঋণ না থাকলে ০ লিখুন।', 'en': 'Enter 0 if you have no other loans.'},
  'notice_sign_in_t': {'bn': 'সাইন ইন', 'en': 'Signing in'},
  'notice_sign_in': {
    'bn':
        'আপনার ইমেইল শুধু সাইন ইনের কোড পাঠাতে ব্যবহার হয়। আঙুলের ছাপ বা মুখ আপনার ডিভাইসেই থাকে, আমরা শুধু একটি ডিজিটাল চাবি রাখি।',
    'en':
        'We use your email only to send sign-in codes. Your fingerprint or face stays on your device, and we keep only a digital key.',
  },
  'notice_contact_t': {'bn': 'যোগাযোগ', 'en': 'Contact'},
  'notice_contact': {
    'bn': 'আপনার তথ্য নিয়ে প্রশ্ন থাকলে লিখুন: {contact}',
    'en': 'Questions about your data: {contact}',
  },
  'ev_debt': {'bn': 'অন্য ঋণের মাসিক কিস্তি (আবেদনকারীর কথা)', 'en': 'Payments on other loans (borrower’s own word)'},
  'ev_debt_share': {'bn': 'সব কিস্তি আয়ের কত অংশ', 'en': 'All repayments as a share of income'},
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
  'connect_intro': {
    'bn': 'যে উৎসগুলোর অনুমতি দিয়েছেন, সেখান থেকে তথ্য যোগ করুন।',
    'en': 'Add records from the sources you’ve allowed.',
  },
  'delete_note': {
    'bn': 'আপনার আবেদন ও এর সাথে যুক্ত সব তথ্য স্থায়ীভাবে মুছে যাবে।',
    'en': 'Permanently removes your application and its data.',
  },
  'staff_portal': {'bn': 'কর্মীদের পোর্টাল', 'en': 'Staff portal'},
  'sign_in': {'bn': 'প্রবেশ করুন', 'en': 'Sign in'},
  'sign_out': {'bn': 'সাইন আউট', 'en': 'Sign out'},
  'create_account': {'bn': 'অ্যাকাউন্ট তৈরি করুন', 'en': 'Create account'},
  'register_intro': {
    'bn': 'আপনার আবেদন ও স্কোর দেখতে একটি অ্যাকাউন্ট তৈরি করুন।',
    'en': 'Create an account to access your applications and scores.',
  },
  'login_intro': {
    'bn': 'আপনার আবেদন ও পছন্দগুলো দেখতে প্রবেশ করুন।',
    'en': 'Sign in to see your applications and manage your preferences.',
  },
  'login_invalid': {'bn': 'ব্যবহারকারীর নাম বা পাসওয়ার্ড সঠিক নয়।', 'en': 'The username or password is incorrect.'},
  'username_taken': {'bn': 'এই ব্যবহারকারীর নামটি ইতিমধ্যে নেওয়া হয়েছে।', 'en': 'This username is already in use.'},
  'demo_sign_in': {
    'bn': 'অথবা নমুনা অ্যাকাউন্টে প্রবেশ করুন। পাসওয়ার্ড লাগবে না।',
    'en': 'Or sign in with a sample account. No password needed.',
  },
  'demo_borrower': {'bn': 'ঋণগ্রহীতা', 'en': 'Borrower'},
  'demo_borrower_note': {'bn': 'তথ্য যোগ করুন, স্কোর ও ঋণ দেখুন', 'en': 'Add records, see your score and loan'},
  'demo_officer': {'bn': 'ঋণ কর্মকর্তা', 'en': 'Loan officer'},
  'demo_officer_note': {'bn': 'আবেদন ও প্রমাণ যাচাই করুন (ইংরেজিতে)', 'en': 'Review applications and their evidence'},
  'username': {'bn': 'ব্যবহারকারীর নাম', 'en': 'Username'},
  'password': {'bn': 'পাসওয়ার্ড', 'en': 'Password'},
  'password_hint': {'bn': 'কমপক্ষে ১২টি অক্ষর।', 'en': 'At least 12 characters.'},
  'gender': {'bn': 'লিঙ্গ', 'en': 'Gender'},
  'region': {'bn': 'এলাকার ধরন', 'en': 'Area type'},
  'division': {'bn': 'বিভাগ', 'en': 'Division'},
  'woman': {'bn': 'নারী', 'en': 'Woman'},
  'man': {'bn': 'পুরুষ', 'en': 'Man'},
  'urban': {'bn': 'শহর', 'en': 'Urban'},
  'rural': {'bn': 'গ্রাম', 'en': 'Rural'},
  'Barishal': {'bn': 'বরিশাল', 'en': 'Barishal'},
  'Chattogram': {'bn': 'চট্টগ্রাম', 'en': 'Chattogram'},
  'Dhaka': {'bn': 'ঢাকা', 'en': 'Dhaka'},
  'Khulna': {'bn': 'খুলনা', 'en': 'Khulna'},
  'Mymensingh': {'bn': 'ময়মনসিংহ', 'en': 'Mymensingh'},
  'Rajshahi': {'bn': 'রাজশাহী', 'en': 'Rajshahi'},
  'Rangpur': {'bn': 'রংপুর', 'en': 'Rangpur'},
  'Sylhet': {'bn': 'সিলেট', 'en': 'Sylhet'},
  'select_one': {'bn': 'বেছে নিন', 'en': 'Select an option'},
  'my_dashboard': {'bn': 'ড্যাশবোর্ড', 'en': 'My dashboard'},
  'dashboard_intro': {
    'bn': 'আপনার আবেদন, স্কোর ও প্রোফাইল এক জায়গায়।',
    'en': 'See your applications and scores, and manage your profile.',
  },
  'new_application': {'bn': 'নতুন আবেদন', 'en': 'New application'},
  'applications': {'bn': 'আবেদনসমূহ', 'en': 'Applications'},
  'no_applications': {'bn': 'এখনো কোনো আবেদন নেই।', 'en': 'You have no applications yet.'},
  'profile_title': {'bn': 'আপনার প্রোফাইল', 'en': 'Your profile'},
  'profile_saved': {'bn': 'প্রোফাইল সংরক্ষণ হয়েছে।', 'en': 'Your profile was saved.'},
  'view_score': {'bn': 'স্কোর দেখুন', 'en': 'View score'},
  'status_disbursed': {'bn': 'বিতরণ হয়েছে', 'en': 'Disbursed'},
  'status_repaid': {'bn': 'পরিশোধ হয়েছে', 'en': 'Repaid'},
  'status_draft': {'bn': 'খসড়া', 'en': 'Draft'},
  'edit_draft': {'bn': 'খসড়া সম্পাদনা করুন', 'en': 'Edit application draft'},
  'delete_draft': {'bn': 'খসড়া মুছবেন?', 'en': 'Delete this draft?'},
  'delete_draft_note': {
    'bn': 'এই খসড়াটি আপনার আবেদন তালিকা থেকে মুছে যাবে।',
    'en': 'This draft will be removed from your application list.',
  },
  'resume': {'bn': 'চালিয়ে যান', 'en': 'Resume'},
  'status_pending': {'bn': 'অপেক্ষমাণ', 'en': 'Pending'},
  'ocr_unavailable': {
    'bn': 'এখন বিলের ছবি পড়া যাচ্ছে না। লেনদেনের এসএমএস যোগ করতে পারেন।',
    'en': 'Bill processing is unavailable. You can still add transaction messages.',
  },
  'bhorsha_unavailable': {
    'bn': 'এখন ভরসা চালু নেই। লেনদেনের তথ্য যোগ করতে পারেন।',
    'en': 'Bhorsha is unavailable. You can still add transaction records.',
  },
  'view_assessment': {'bn': 'মূল্যায়নের বিস্তারিত দেখুন', 'en': 'View assessment details'},
  'assessment_title': {'bn': 'ঋণ মূল্যায়ন', 'en': 'Credit assessment'},
  'assessment_eligible': {'bn': 'মডেলের মানদণ্ড পূরণ হয়েছে', 'en': 'Meets model criteria'},
  'assessment_ineligible': {
    'bn': 'এই আবেদনের জন্য মডেলের মানদণ্ড পূরণ হয়নি।',
    'en': 'This request did not meet the model criteria.',
  },
  'review_pending': {'bn': 'এই আবেদন পর্যালোচনার অপেক্ষায় আছে।', 'en': 'This application is awaiting review.'},
  'lender_only': {
    'bn': 'এই স্কোর মূল্যায়নের জন্য। ঋণ বিতরণ নিশ্চিত করতে ঋণদাতার পদক্ষেপ প্রয়োজন।',
    'en': 'This is a credit assessment. Disbursement requires a participating lender.',
  },
  'latest_score': {'bn': 'সর্বশেষ স্কোর', 'en': 'Latest score'},
  'sample_bill': {'bn': 'নমুনা বিল ব্যবহার করুন', 'en': 'Use a sample bill'},
  'no_upload_sources': {
    'bn': 'তথ্য যোগ করতে সম্মতি থেকে এসএমএস, বিল, ব্যাংক বা ধান চাষ চালু করুন।',
    'en': 'To add records, allow SMS, bills, a bank account or rice farming in your consent settings.',
  },
  'loading': {'bn': 'লোড হচ্ছে…', 'en': 'Loading…'},
  'src_bank': {'bn': 'ব্যাংক বা এম-পেসা টিল', 'en': 'Bank or M-Pesa till'},
  'bank_title': {'bn': 'ব্যাংক হিসাব', 'en': 'Bank account'},
  'src_bank_d': {
    'bn': 'ব্যাংকের লেনদেন বা দোকানের বিক্রি থেকে আয়, বিল ও সঞ্চয় হিসাব করতে। আপনার টোকেন সংরক্ষণ করা হয় না।',
    'en': 'To estimate income, bills and savings from bank transactions or shop sales. Your token is not stored.',
  },
  'bank_intro': {
    'bn':
        'ওপেন ব্যাংক প্রজেক্টের মাধ্যমে আপনার লেনদেন পড়া হবে। টোকেন শুধু এই কাজে ব্যবহার হয়, সংরক্ষণ করা হয় না। ব্যাংকের পাসওয়ার্ড কখনও এখানে লিখবেন না।',
    'en':
        'We read your transactions through Open Bank Project. The token is used only for this and is not stored. Never enter your bank password here.',
  },
  'bank_token': {'bn': 'ব্যাংকের অ্যাক্সেস টোকেন', 'en': 'Bank access token'},
  'bank_find': {'bn': 'আমার হিসাবগুলো দেখান', 'en': 'Show my accounts'},
  'bank_pick': {'bn': 'কোন হিসাব ব্যবহার করবেন?', 'en': 'Which account should we use?'},
  'bank_none': {'bn': 'এই টোকেনে কোনো হিসাব পাওয়া যায়নি।', 'en': 'No accounts were found for this token.'},
  'bank_refused': {
    'bn': 'ব্যাংক এই টোকেন গ্রহণ করেনি। নতুন টোকেন নিয়ে আবার চেষ্টা করুন।',
    'en': 'The bank did not accept this token. Get a new one and try again.',
  },
  'bank_down': {
    'bn': 'ব্যাংকের সঙ্গে এখন যোগাযোগ করা যাচ্ছে না। পরে আবার চেষ্টা করুন।',
    'en': 'The bank can’t be reached right now. Try again later.',
  },
  'bank_empty': {'bn': 'এই হিসাবে কোনো লেনদেন পাওয়া যায়নি।', 'en': 'No transactions were found in this account.'},
  'bank_done': {'bn': 'টি ব্যাংক লেনদেন যোগ হয়েছে', 'en': 'bank transactions added'},
  'bank_sample': {'bn': 'নমুনা ব্যাংক হিসাব ব্যবহার করুন', 'en': 'Use a sample bank account'},
  'statement_title': {'bn': 'বিকাশ বা নগদ স্টেটমেন্ট', 'en': 'bKash or Nagad statement'},
  'statement_intro': {
    'bn':
        'বিকাশ বা নগদ অ্যাপ থেকে গত ৬ মাসের স্টেটমেন্টের পিডিএফ নিয়ে এখানে দিন। ফাইল ও পাসওয়ার্ড সংরক্ষণ করা হয় না। আপনার পিন কখনও এখানে লিখবেন না।',
    'en':
        'Get a PDF statement of the last 6 months from your bKash or Nagad app and add it here. The file and its password are not stored. Never enter your PIN here.',
  },
  'statement_password': {
    'bn': 'পিডিএফের পাসওয়ার্ড (সাধারণত আপনার মোবাইল নম্বর)',
    'en': 'PDF password (usually your mobile number)',
  },
  'statement_pick': {'bn': 'স্টেটমেন্ট বেছে নিন', 'en': 'Choose statement'},
  'statement_sample': {'bn': 'নমুনা স্টেটমেন্ট ব্যবহার করুন', 'en': 'Use a sample statement'},
  'statement_done': {'bn': 'টি লেনদেন যোগ হয়েছে', 'en': 'transactions added'},
  'statement_locked': {
    'bn': 'এই পাসওয়ার্ডে পিডিএফ খোলেনি। আপনার ১১ সংখ্যার মোবাইল নম্বর দিয়ে চেষ্টা করুন।',
    'en': 'This password did not open the PDF. Try your 11-digit mobile number.',
  },
  'statement_unreadable': {
    'bn':
        'এই পিডিএফ থেকে লেনদেন পড়া যায়নি। অ্যাপ থেকে পাওয়া আসল স্টেটমেন্ট দিন, অথবা বিকাশ বা নগদের এসএমএস যোগ করুন।',
    'en':
        'The transactions in this PDF could not be read. Use the original statement from the app, or add your bKash or Nagad SMS.',
  },
  'till_title': {'bn': 'দোকানের এম-পেসা টিল', 'en': 'Shop M-Pesa till'},
  'till_intro': {
    'bn':
        'গত ৪৮ ঘণ্টায় ক্রেতাদের দেওয়া টাকা সাফারিকম থেকে পড়া হবে। আরও পুরোনো বিক্রির জন্য এসএমএস যোগ করুন। টোকেন সংরক্ষণ করা হয় না। এম-পেসা পিন কখনও এখানে লিখবেন না।',
    'en':
        'We read customer payments from the last 48 hours, which is all Safaricom provides. Add your SMS for older sales. The token is not stored. Never enter your M-Pesa PIN here.',
  },
  'till_number': {'bn': 'টিল বা পেবিল নম্বর', 'en': 'Till or paybill number'},
  'till_token': {'bn': 'দারাজা অ্যাক্সেস টোকেন', 'en': 'Daraja access token'},
  'till_find': {'bn': 'বিক্রি আনুন', 'en': 'Get my sales'},
  'till_refused': {
    'bn': 'এম-পেসা এই টোকেন বা নম্বর গ্রহণ করেনি। দুটিই যাচাই করুন।',
    'en': 'M-Pesa did not accept this token or number. Check both and try again.',
  },
  'till_down': {
    'bn': 'এম-পেসার সঙ্গে এখন যোগাযোগ করা যাচ্ছে না। পরে আবার চেষ্টা করুন।',
    'en': 'M-Pesa can’t be reached right now. Try again later.',
  },
  'till_empty': {'bn': 'গত ৪৮ ঘণ্টায় কোনো বিক্রি পাওয়া যায়নি।', 'en': 'No sales were found in the last 48 hours.'},
  'till_done': {'bn': 'টি বিক্রি যোগ হয়েছে', 'en': 'sales added'},
  'till_sample': {'bn': 'নমুনা টিল ব্যবহার করুন', 'en': 'Use a sample till'},
  'due_date': {'bn': 'পরিশোধের শেষ তারিখ', 'en': 'Due date'},
  'assistant_nav': {'bn': 'প্রশ্ন করুন', 'en': 'Ask'},
  'assistant_title': {'bn': 'সহকারীকে প্রশ্ন করুন', 'en': 'Ask the assistant'},
  'assistant_intro': {
    'bn': 'আপনার স্কোর, তার কারণ বা টাকা-পয়সার অভ্যাস নিয়ে জানতে চান। পিন, ওটিপি বা এনআইডি লিখবেন না।',
    'en': 'Ask about your score, what shaped it, or everyday money habits. Never type a PIN, OTP or NID.',
  },
  'assistant_ask_score': {'bn': 'স্কোর নিয়ে প্রশ্ন করুন', 'en': 'Ask about this score'},
  'assistant_hello': {'bn': 'কী জানতে চান?', 'en': 'What would you like to know?'},
  'assistant_q1': {'bn': 'আমার স্কোর এমন হলো কেন?', 'en': 'Why did I get this score?'},
  'assistant_q2': {'bn': 'স্কোর বাড়াতে কী করতে পারি?', 'en': 'How can I improve my score?'},
  'assistant_q3': {'bn': 'আমার তথ্য কীভাবে ব্যবহার করা হয়?', 'en': 'How is my data used?'},
  'assistant_placeholder': {'bn': 'আপনার প্রশ্ন লিখুন', 'en': 'Type your question'},
  'assistant_thinking': {'bn': 'উত্তর তৈরি হচ্ছে…', 'en': 'Writing an answer…'},
  'assistant_related': {'bn': 'সম্পর্কিত তথ্য', 'en': 'Related reading'},
  'assistant_note': {
    'bn': 'এআই ভুল করতে পারে। এই উত্তর আপনার স্কোর বা আবেদনের সিদ্ধান্ত বদলায় না।',
    'en': 'AI can make mistakes. Answers never change your score or application.',
  },
  'assistant_unavailable': {
    'bn': 'সহকারী এখন চালু নেই। কিছুক্ষণ পর আবার চেষ্টা করুন।',
    'en': 'The assistant is not available right now. Try again later.',
  },
  'transactions': {'bn': 'লেনদেন', 'en': 'Transactions'},
  'no_transactions': {'bn': 'কোনো লেনদেন যোগ করা হয়নি।', 'en': 'No transactions were added.'},
  'other_samples': {'bn': 'অন্য নমুনা ঋণগ্রহীতা', 'en': 'Other sample borrowers'},
  'case_open': {'bn': 'খুলুন', 'en': 'Open'},
  'cases': {'bn': 'আবেদনসমূহ', 'en': 'Applications'},
  'only_waiting': {'bn': 'শুধু যেগুলো পর্যালোচনা প্রয়োজন', 'en': 'Only cases that need review'},
  'case_none': {'bn': 'এখানে কোনো আবেদন নেই।', 'en': 'No applications here.'},
  'case_title': {'bn': 'আবেদন পর্যালোচনা', 'en': 'Case review'},
  'evidence': {'bn': 'প্রমাণ', 'en': 'Evidence'},
  'ev_second': {'bn': 'দ্বিতীয় মডেল', 'en': 'Second model'},
  'ev_agrees': {'bn': 'একমত', 'en': 'Agrees'},
  'ev_differs': {'bn': 'সামান্য ভিন্ন', 'en': 'Differs slightly'},
  'ev_disagrees': {'bn': 'স্পষ্টভাবে ভিন্নমত', 'en': 'Clearly disagrees'},
  'ev_pages': {'bn': 'খাতার পাতা', 'en': 'Khata pages'},
  'ev_customers': {'bn': 'ক্রেতা', 'en': 'customers'},
  'ev_collections': {'bn': 'মাসে খাতা থেকে আদায়', 'en': 'Khata collections per month'},
  'ev_owed': {'bn': 'দোকানের পাওনা', 'en': 'Credit still owed to the shop'},
  'ev_rate': {'bn': 'আদায়ের হার', 'en': 'Credit collected'},
  'ev_debtor': {'bn': 'সবচেয়ে বড় দেনাদারের অংশ', 'en': 'Owed by the largest debtor'},
  'ev_digital': {'bn': 'ডিজিটাল বিক্রি', 'en': 'Digital sales'},
  'ev_farm': {'bn': 'জমির পরিমাণ (শতাংশ)', 'en': 'Farm size (decimals)'},
  'ev_farm_month': {'bn': 'মাসে ফসলের মূল্য (গড়)', 'en': 'Harvest value per month (average)'},
  'ev_harvest': {'bn': 'পরের ফসল', 'en': 'Next harvest'},
  'ev_self': {
    'bn':
        'এই স্কোরের আয় ঋণগ্রহীতার নিজের খাতা বা জমির তথ্য থেকে নেওয়া, অর্ধেক মূল্যে ধরা। ঋণ দেওয়ার আগে খাতা বা জমির প্রমাণ দেখুন।',
    'en':
        'The income used here comes from the borrower’s own khata or farm details, counted at half value. Check the khata or proof of land before lending.',
  },
  'ai_brief': {'bn': 'এআই সারাংশ তৈরি করুন', 'en': 'Generate AI brief'},
  'ai_busy': {'bn': 'আবেদনটি পড়া হচ্ছে…', 'en': 'Reading the case…'},
  'ai_strengths': {'bn': 'ভালো দিক', 'en': 'Strengths'},
  'ai_concerns': {'bn': 'উদ্বেগ', 'en': 'Concerns'},
  'ai_questions': {'bn': 'যা জিজ্ঞেস করবেন', 'en': 'Questions to ask'},
  'ai_note': {
    'bn': 'এআই লিখেছে। ব্যবহারের আগে যাচাই করুন। এটি সিদ্ধান্ত বদলায় না।',
    'en': 'AI-written. Check it before acting. It does not change the decision.',
  },
  'review_status': {'bn': 'পর্যালোচনার অবস্থা', 'en': 'Review status'},
  'rv_in_review': {'bn': 'পর্যালোচনায়', 'en': 'In review'},
  'rv_follow_up': {'bn': 'আরও তথ্য দরকার', 'en': 'Follow-up needed'},
  'rv_closed': {'bn': 'বন্ধ', 'en': 'Closed'},
  'review_note': {'bn': 'অভ্যন্তরীণ নোট', 'en': 'Internal note'},
  'review_save': {'bn': 'পর্যালোচনা সংরক্ষণ', 'en': 'Record review'},
  'review_history': {'bn': 'আগের পর্যালোচনা', 'en': 'Earlier reviews'},
  'review_empty': {'bn': 'এখনো কোনো পর্যালোচনা নেই।', 'en': 'No reviews yet.'},
  'staff_note': {
    'bn': 'শুধু নমুনা তথ্য। আপনার নোট অন্য ডেমো ব্যবহারকারীরাও দেখতে পান।',
    'en': 'Sample data only. Other demo visitors can see your notes.',
  },
  'demo_officer_enter': {'bn': 'নমুনা ঋণ কর্মকর্তা হিসেবে প্রবেশ', 'en': 'Sign in as the sample loan officer'},
  'score_word': {'bn': 'স্কোর', 'en': 'Score'},
  'no_connection': {'bn': 'সার্ভারে সংযোগ হচ্ছে না।', 'en': 'Can’t reach the server.'},
  'score_preview': {'bn': 'নমুনা স্কোর', 'en': 'Example score'},
  'decision': {'bn': 'সিদ্ধান্ত', 'en': 'Decision'},
  'requested_amount': {'bn': 'আবেদনের পরিমাণ', 'en': 'Requested amount'},
  'status_approved': {'bn': 'অনুমোদিত', 'en': 'Approved'},
  'status_rejected': {'bn': 'অনুমোদন হয়নি', 'en': 'Not approved'},
  'status_needs_review': {'bn': 'পর্যালোচনা প্রয়োজন', 'en': 'Needs review'},
  'status_blocked': {'bn': 'স্থগিত', 'en': 'Blocked'},
  'months': {'bn': 'মাস', 'en': 'months'},
  'summary_score': {'bn': 'আপনার ট্রাস্টলেজার স্কোর', 'en': 'Your TrustLedger score is'},
  'tx_income': {'bn': 'আয়', 'en': 'Income'},
  'tx_bill': {'bn': 'বিল', 'en': 'Bill'},
  'tx_recharge': {'bn': 'রিচার্জ', 'en': 'Recharge'},
  'tx_transfer': {'bn': 'টাকা পাঠানো', 'en': 'Transfer'},
  'tx_savings': {'bn': 'সঞ্চয়', 'en': 'Savings'},
  'tx_remittance': {'bn': 'পরিবারে পাঠানো', 'en': 'Sent to family'},
  'tx_other': {'bn': 'অন্যান্য', 'en': 'Other'},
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
  return lang == 'bn' ? bnText(s) : s;
}

/// Server-written Bangla text with its digits in Bangla too.
String bnText(String text) => text.replaceAllMapped(RegExp('[0-9]'), (m) => _bnDigits[int.parse(m[0]!)]);

/// Money with South Asian separators: ৳ 1,50,000 or ৳ ১,৫০,০০০.
String money(num value, String lang) {
  final s = value.round().toString().replaceAllMapped(RegExp(r'(\d)(?=(\d\d)*\d{3}$)'), (m) => '${m[1]},');
  return '৳ ${lang == 'bn' ? bnText(s) : s}';
}

// The model stores its reasons and tips in Bangla; these are the English versions, by feature.
// Keep in step with apps/borrower/src/lib/l10n.ts.
const _reasonsEn = <String, (String good, String bad)>{
  'bills_on_time': ('Bills paid on time', 'Bills paid late'),
  'income_volatility': ('Steady income', 'Irregular income'),
  'monthly_inflow_bdt': ('Good monthly income', 'Low monthly income'),
  'savings_ratio': ('Regular savings', 'Low savings'),
  'recharge_regularity': ('Regular mobile recharge', 'Irregular mobile recharge'),
  'months_on_wallet': ('Long wallet history', 'Short wallet history'),
  'txn_per_month': ('Regular transactions', 'Few transactions'),
  'sends_money_home': ('Regularly sends money home', 'Irregular remittances'),
  'bhorsha_score': ('Good Bhorsha result', 'Bhorsha result can improve'),
  'loan_to_income': ('Loan amount fits your income', 'Loan amount is high for your income'),
};
const _tipsEn = {
  'bills_on_time': 'Pay each bill before its due date.',
  'income_volatility': 'Deposit your income in your wallet to show a regular source.',
  'savings_ratio': 'Save at least 5% of your income every month.',
  'loan_to_income': 'Start with a small loan. Repaying on time raises your limit.',
  'months_on_wallet': 'Keep using your wallet regularly.',
  'recharge_regularity': 'Recharge your phone at regular times.',
  'bhorsha_score': 'Take the Bhorsha chat again.',
};
const _sourcesEn = {
  'ঋণ পরিশোধের শৃঙ্খলা ও ক্রেডিট স্কোর উন্নয়ন নির্দেশিকা':
      'Guide to repayment discipline and improving your credit score',
  'তথ্য অধিকার, সম্মতি ও ডিজিটাল নিরাপত্তা (Data Rights and Digital Safety)': 'Data rights, consent and digital safety',
  'পারিবারিক বাজেট ও সঞ্চয় নির্দেশিকা (Bangla Financial Literacy)': 'Guide to family budgets and savings',
  'ট্রাস্টলেজার স্কোর বোঝা ও উন্নত করার নির্দেশিকা (TrustLedger Score Guide)':
      'Guide to understanding and improving your TrustLedger score',
};

String reasonText(Map<String, dynamic> r, String lang) {
  if (lang == 'bn') return r['text'] as String;
  final en = _reasonsEn[r['feature']];
  if (en == null) return r['label'] as String;
  return r['kind'] == 'good' ? en.$1 : en.$2;
}

String tipText(Map<String, dynamic> tip, String lang) =>
    lang == 'bn' ? bnText(tip['text'] as String) : _tipsEn[tip['feature']] ?? tip['text'] as String;

String sourceTitle(String title, String lang) => lang == 'bn' ? title : _sourcesEn[title] ?? title;

/// Date read from a bill or message ("2027-05-01", "2027-05-01T10:00:00" or "2027-05"); other text unchanged.
String readDate(Object? raw, String lang) {
  final text = '${raw ?? ''}';
  final m = RegExp(r'^\d{4}-(0[1-9]|1[0-2])(-\d{2})?(?=$|[T ])').firstMatch(text);
  if (m == null) return text;
  return m[2] == null ? monthName(m[0]!, lang) : shortDate(m[0]!, lang);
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

/// Name of a sample borrower.
String personaName(String key, String lang) => switch ((key, lang)) {
  ('moon', 'bn') => 'মুন, পোশাক শ্রমিক',
  ('student', 'bn') => 'রাফি, ছাত্র ও ফ্রিল্যান্সার',
  ('homemaker', 'bn') => 'রিনা, গৃহিণী (ভরসা সম্পন্ন)',
  ('newcomer', 'bn') => 'মিতু, নতুন (কোনো ইতিহাস নেই)',
  ('moon', _) => 'Moon, garment worker',
  ('student', _) => 'Rafi, student and freelancer',
  ('homemaker', _) => 'Rina, homemaker (Bhorsha done)',
  _ => 'Mitu, newcomer (no history)',
};
