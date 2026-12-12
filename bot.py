from app.db import read_consent, save_consent

WELCOME = (
    "سلام! من LUNA AI هستم. 🌙\n\n"
    "فعلاً مدیریت تنظیمات و راهنمای سامانه فعال است. "
    "تبدیل زندهٔ صدا/چهره و اتصال به تماس بله هنوز فعال نیست.\n\n"
    "برای دیدن فرمان‌ها /help را بفرست."
)

HELP = (
    "فرمان‌های LUNA AI:\n"
    "/start — شروع\n"
    "/help — فهرست فرمان‌ها\n"
    "/guide — راهنمای شروع و روش استفاده\n"
    "/about — لونا چیست و برای چه کاری ساخته شده؟\n"
    "/status — وضعیت قابلیت‌ها\n"
    "/fal — توضیح اتصال اختیاری به fal.ai\n"
    "/privacy — وضعیت رضایت‌های ذخیره‌شده\n"
    "/consent audio on — ثبت اجازهٔ پردازش صدای خودت برای قابلیت آینده\n"
    "/consent audio off — لغو اجازهٔ صوت\n"
    "/consent avatar on — ثبت اجازهٔ پردازش تصویر خودت برای قابلیت آینده\n"
    "/consent avatar off — لغو اجازهٔ تصویر\n\n"
    "ثبت اجازه به معنی فعال بودن موتور پردازش نیست."
)

ABOUT = (
    "LUNA AI یک پنل و ربات کمکی برای مدیریت تنظیمات رسانه‌ای است. 🌙\n\n"
    "در نسخهٔ ۰٫۸٫۲، کارهای واقعی آن شامل پنل وب، API، ذخیرهٔ ترجیحات حریم خصوصی و پاسخ به فرمان‌های ربات بله است.\n\n"
    "هدف توسعهٔ بعدی: اتصال امن به سرویس‌های پردازش رسانه‌ای برای محتوای خود کاربر با رضایت روشن.\n\n"
    "این نسخه هنوز تماس زندهٔ بله را تغییر نمی‌دهد و خودش صدای زنده یا تصویر تماس را دریافت نمی‌کند."
)

GUIDE = (
    "راهنمای شروع LUNA AI\n\n"
    "۱) /start را بفرست تا ربات معرفی شود.\n"
    "۲) /help فهرست فرمان‌ها را نشان می‌دهد.\n"
    "۳) /about توضیح می‌دهد لونا چیست و چه کاری انجام می‌دهد.\n"
    "۴) /status وضعیت واقعی بخش‌ها را نشان می‌دهد.\n"
    "۵) /privacy ترجیحات ذخیره‌شدهٔ همین گفتگو را نشان می‌دهد.\n"
    "۶) برای ثبت یا لغو ترجیح پردازش صدای خودت از /consent audio on یا /consent audio off استفاده کن.\n"
    "۷) برای تصویر/آواتار از /consent avatar on یا /consent avatar off استفاده کن.\n"
    "۸) /fal توضیح اتصال اختیاری سرویس fal.ai را می‌دهد.\n\n"
    "نکته: ثبت رضایت به معنی فعال شدن موتور نیست. تا وقتی موتور و مسیر فنی تأیید نشده‌اند، هیچ پردازش صوت یا ویدئوی زنده انجام نمی‌شود."
)

FAL_INFO = (
    "fal.ai یک سرویس ابری برای اجرای مدل‌های هوش مصنوعی تصویر، ویدئو و صداست.\n\n"
    "نقش پیشنهادی در LUNA: سرور LUNA درخواست مجاز را به مدل انتخاب‌شده در fal.ai می‌فرستد و نتیجه را دریافت می‌کند. فایل ZIP ربات در fal.ai میزبانی نمی‌شود؛ خود برنامه باید روی میزبان وب اجرا شود.\n\n"
    "برای اتصال، مدیر سرور باید FAL_KEY را فقط در بخش Environment/Secrets میزبان تنظیم کند. کلید نباید در کد مرورگر، مخزن عمومی یا پیام چت قرار بگیرد.\n\n"
    "در این نسخه فقط محل تنظیم کلید و نمایش وضعیت اولیه آماده است؛ هیچ مدل یا درخواست پولی انتخاب و اجرا نشده است. مدل‌های معمولی تولید/پردازش رسانه لزوماً برای تماس زنده مناسب نیستند."
)

STATUS = (
    "وضعیت فعلی LUNA AI 0.8.2:\n"
    "• هسته و API: فعال\n"
    "• ربات پیام‌رسان بله: پشتیبانی پایه آمادهٔ پیکربندی\n"
    "• پردازش زندهٔ صدا: موتور متصل نیست\n"
    "• آواتار ویدئویی: موتور متصل نیست\n"
    "• هماهنگی لب: پیاده‌سازی نشده\n"
    "• اتصال به تماس زندهٔ بله: تأییدنشده و متصل نیست"
)


def handle_text(chat_key: str, text: str) -> str | None:
    command = text.strip().split()
    if not command:
        return "پیامت دریافت شد. برای راهنما /help را بفرست."
    head = command[0].split("@", 1)[0].lower()
    if head in ("/start", "start"):
        return WELCOME
    if head in ("/help", "help"):
        return HELP
    if head in ("/guide", "guide"):
        return GUIDE
    if head in ("/about", "about"):
        return ABOUT
    if head in ("/fal", "fal"):
        return FAL_INFO
    if head in ("/status", "status"):
        return STATUS
    if head in ("/privacy", "privacy"):
        c = read_consent(chat_key)
        return (
            "تنظیمات رضایت ثبت‌شده برای همین گفتگو:\n"
            f"• پردازش صوت: {'مجاز' if c['audio_processing'] else 'غیرفعال'}\n"
            f"• پردازش تصویر: {'مجاز' if c['avatar_processing'] else 'غیرفعال'}\n\n"
            "این تنظیمات فقط ترجیح شما را ذخیره می‌کنند؛ هیچ رسانه‌ای در این نسخه پردازش نمی‌شود."
        )
    if head == "/consent":
        if len(command) != 3 or command[1].lower() not in ("audio", "avatar") or command[2].lower() not in ("on", "off"):
            return "فرمت درست: /consent audio on یا /consent avatar off\nبرای راهنمای کامل /help را بفرست."
        current = read_consent(chat_key)
        audio = current["audio_processing"]
        avatar = current["avatar_processing"]
        enabled = command[2].lower() == "on"
        if command[1].lower() == "audio":
            audio = enabled
        else:
            avatar = enabled
        save_consent(chat_key, audio, avatar)
        return "تنظیم رضایت ذخیره شد. یادآوری: موتور پردازش هنوز نصب/فعال نیست و این تنظیم به‌تنهایی هیچ صدا یا تصویری را پردازش نمی‌کند."
    return "این فرمان را نمی‌شناسم. برای دیدن فرمان‌های موجود /help را بفرست."
