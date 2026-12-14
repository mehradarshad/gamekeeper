const catalog = [
  {
    "k": "spy",
    "low": 3,
    "high": 10,
    "fa": [
      "🕵️ جاسوس",
      "یک نفر کلمهٔ متفاوت می‌گیرد. نوبتی سرنخ بدهید و خصوصی رأی بدهید. فقط بیشترین رأی بدون تساوی جاسوس را می‌گیرد.",
      "دور هم صحبت کنید و دکمهٔ بعدی را بزنید.",
      "در گروه یا تماس سرنخ بدهید و نوبت را رد کنید."
    ],
    "en": [
      "🕵️ Spy",
      "One player gets a different word. Give clues in turns and vote privately. Only a unique top vote catches the spy.",
      "Speak, then pass.",
      "Use a group or call and pass."
    ]
  },
  {
    "k": "mafia",
    "low": 6,
    "high": 15,
    "fa": [
      "🌙 مافیا",
      "شب مافیا قربانی، پزشک نجات‌یافته و کارآگاه مظنون را انتخاب می‌کنند. 🕶 مافیا و 🏙 شهر است. روز بحث و سپس رأی مخفی است. تساوی حذف ندارد. برابری تعداد به سود مافیاست.",
      "شب گوشی‌ها را خصوصی نگه دارید.",
      "روز در گروه یا تماس صحبت کنید."
    ],
    "en": [
      "🌙 Mafia",
      "At night Mafia pick a victim, the doctor saves and the detective checks (🕶 Mafia or 🏙 town). Discuss by day, then vote privately. Ties spare everyone. Mafia win at parity.",
      "Keep phones private.",
      "Discuss by group or call."
    ]
  },
  {
    "k": "raaz",
    "low": 3,
    "high": 10,
    "fa": [
      "🤫 این راز مال کیه؟",
      "متن کوتاه و غیرحساس را با دستور خصوصی بفرستید. صاحب هر متن در پایان برای کل روم مشخص می‌شود. در دور خودتان رد کنید.",
      "گوشی‌ها خصوصی بمانند.",
      "حدس‌ها فقط در پی‌وی ثبت می‌شوند."
    ],
    "en": [
      "🤫 Whose secret?",
      "Send a harmless statement by DM. Players guess the author. All names and statements are revealed to the room at the end.",
      "Skip your own statement.",
      "Vote by DM."
    ]
  },
  {
    "k": "fake",
    "low": 3,
    "high": 10,
    "fa": [
      "🎨 هنرمند جعلی",
      "هنرمند فقط موضوع را می‌داند. هر نفر یک خط می‌کشد. پس از یک دور، میزبان رأی‌گیری را باز می‌کند. هنرمند لو رفته یک حدس دارد.",
      "یک کاغذ را بچرخانید.",
      "با تختهٔ مشترک یا ارسال تصویر ویرایش‌شده در گروه بازی کنید."
    ],
    "en": [
      "🎨 Fake artist",
      "One artist gets only the category. Add one stroke each. After a round the host opens voting. A caught artist gets a final guess.",
      "Pass a sheet of paper.",
      "Use a shared whiteboard or edit a picture in the group."
    ]
  },
  {
    "k": "charades",
    "low": 2,
    "high": 10,
    "fa": [
      "🎭 پانتومیم",
      "اجراکننده بدون حرف کلمه را نشان می‌دهد.",
      "اجراکننده نام کسی را که درست گفت در پی‌وی بزند.",
      "با تماس تصویری اجرا کنید و با /guess حدس بزنید."
    ],
    "en": [
      "🎭 Charades",
      "Act out the word silently.",
      "The actor selects the correct guesser by DM.",
      "Use video chat and /guess."
    ]
  },
  {
    "k": "truths",
    "low": 3,
    "high": 12,
    "fa": [
      "🤥 دو حقیقت و یک دروغ",
      "بازیکن منتخب دو حقیقت و یک دروغ را به ترتیب می‌فرستد. ربات آن‌ها را بر می‌زند. دروغ را پیدا کنید.",
      "قبل از انتخاب با هم صحبت کنید.",
      "در گروه یا تماس گفت‌وگو کنید."
    ],
    "en": [
      "🤥 Two truths and a lie",
      "The speaker submits two truths then a lie. Find the lie after shuffling.",
      "Discuss together.",
      "Discuss in a group or call."
    ]
  },
  {
    "k": "names",
    "low": 2,
    "high": 15,
    "fa": [
      "🔤 اسم‌فامیل",
      "اسم، شهر و خوراکی با حرف انتخابی بفرستید. پاسخ یکتا ۱۰ و تکراری ۵ امتیاز دارد. میزبان می‌تواند برگهٔ نامعتبر را رد کند.",
      "با هم بررسی کنید.",
      "برگه‌ها در روم بررسی می‌شوند."
    ],
    "en": [
      "🔤 Categories",
      "Submit a name, city and food with the given letter. Unique answers earn 10, shared ones 5. Host may reject invalid sheets.",
      "Review together.",
      "Review in the room."
    ]
  },
  {
    "k": "dare",
    "low": 2,
    "high": 15,
    "fa": [
      "🎤 جرئت یا حقیقت",
      "نوبتی انتخاب کنید. رد کردن همیشه آزاد است. این بازی امتیاز ندارد.",
      "بلند جواب بدهید یا اجرا کنید.",
      "از گروه یا تماس استفاده کنید."
    ],
    "en": [
      "🎤 Truth or dare",
      "Choose in turn. Passing is always allowed. Unranked.",
      "Speak or perform.",
      "Use a group or call."
    ]
  },
  {
    "k": "who",
    "low": 3,
    "high": 10,
    "fa": [
      "❓ من کی‌ام؟",
      "همه جز یک نفر کلمه را می‌دانند. او با پرسش بله و خیر حدس می‌زند.",
      "حدس نهایی را با /guess ثبت کنید.",
      "سؤال‌ها در گروه یا تماس، پاسخ نهایی با /guess."
    ],
    "en": [
      "❓ Who am I?",
      "One person asks yes/no questions to find the hidden word.",
      "Submit with /guess.",
      "Discuss in a group or call, then /guess."
    ]
  },
  {
    "k": "taboo",
    "low": 4,
    "high": 12,
    "fa": [
      "🚫 کلمه ممنوعه",
      "با سرنخ بدون گفتن پاسخ یا کلمهٔ ممنوعه بازی کنید. تشخیص خطا با میزبان است.",
      "حدس درست را هم با /guess ثبت کنید.",
      "گروه یا تماس برای سرنخ و /guess برای جواب."
    ],
    "en": [
      "🚫 Forbidden word",
      "Give clues without saying the target or forbidden word. Host judges fouls.",
      "Submit using /guess.",
      "Use a group or call and /guess."
    ]
  },
  {
    "k": "rps",
    "low": 2,
    "high": 2,
    "fa": [
      "✊ سنگ کاغذ قیچی",
      "حرکت‌ها تا انتخاب هر دو نفر پنهان می‌ماند.",
      "هر نفر روی گوشی خودش انتخاب کند.",
      "دکمه‌ها را در همان چت بزنید."
    ],
    "en": [
      "✊ Rock paper scissors",
      "Moves stay hidden until both choose.",
      "Use separate phones.",
      "Tap in chat."
    ]
  },
  {
    "k": "xo",
    "low": 2,
    "high": 2,
    "fa": [
      "⭕ دوز",
      "سه نشان را در یک خط قرار دهید.",
      "نوبتی خانه‌ها را بزنید.",
      "روی صفحهٔ مشترک نوبتی بازی کنید."
    ],
    "en": [
      "⭕ Tic-tac-toe",
      "Get three in a row.",
      "Take turns.",
      "Use the shared board."
    ]
  },
  {
    "k": "number",
    "low": 2,
    "high": 10,
    "fa": [
      "🔢 حدس عدد",
      "عدد بین ۱ تا ۱۰۰۰ را با راهنمایی بالاتر و پایین‌تر حدس بزنید.",
      "نوبتی حدس‌ها را ثبت کنید.",
      "از /number و عدد استفاده کنید."
    ],
    "en": [
      "🔢 Guess the number",
      "Find the number from 1 to 1000 with higher/lower hints.",
      "Take turns.",
      "Use /number."
    ]
  },
  {
    "k": "quiz",
    "low": 1,
    "high": 20,
    "fa": [
      "💡 اطلاعات عمومی",
      "پنج سؤال چهارگزینه‌ای. بیشترین پاسخ درست برنده است. تک‌نفره تمرینی است.",
      "هر نفر جداگانه پاسخ بدهد.",
      "انتخاب‌ها تا پاسخ همه پنهان‌اند."
    ],
    "en": [
      "💡 Trivia",
      "Five questions. Most correct answers win. Solo is practice.",
      "Answer independently.",
      "Answers are hidden until all submit."
    ]
  }
];
