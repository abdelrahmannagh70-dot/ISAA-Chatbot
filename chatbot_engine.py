import difflib
import os
import re
import sqlite3
import threading

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

THRESHOLD = 0.28
MARGIN = 0.06

FALLBACK_EN = (
    "Sorry, I don't have verified information about that. "
    "I can help with LUM courses, campus locations, contacts, and student procedures "
    "(Student App, SIS, LMS, schedules, grades, and registration)."
)
FALLBACK_AR = (
    "عذراً، معنديش معلومات موثقة عن السؤال ده حالياً. "
    "أقدر أساعدك في الأسئلة الخاصة بمواد الكلية، أماكن القاعات والمكاتب، جهات التواصل، "
    "وإجراءات تطبيق الطالب ونظام SIS وLMS (زي الجداول، الدرجات، التسجيل، وكلمة المرور)."
)

CLARIFY_EN = (
    "Your question could match more than one topic. "
    "Could you please specify which course, hall, or service you mean?"
)
CLARIFY_AR = (
    "سؤالك ممكن ينطبق على أكتر من موضوع. "
    "ممكن توضح تقصد أنهي مادة أو قاعة أو خدمة بالظبط؟"
)

EMPTY_EN = "Please type a question so I can help you."
EMPTY_AR = "من فضلك اكتب سؤالك عشان أقدر أساعدك."

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'isaa.db')

lock = threading.RLock()
conn = None

NOT_CODES = {
    'ROOM', 'HALL', 'LAB', 'GATE', 'FLOOR', 'WEEK', 'LEVEL',
    'YEAR', 'TERM', 'PAGE', 'PART', 'STEP', 'UNIT',
}
CODE_PATTERN = re.compile(r'\b([a-z]{2,4})[ _-]?([0-9]{3})\b', re.IGNORECASE)
ARABIC_CHAR_RE = re.compile(r'[\u0621-\u064A]')
LATIN_WORD_RE = re.compile(r'[A-Za-z]+')
TECH_ACRONYMS = {'LMS', 'SIS', 'LUM', 'PDF', 'AI', 'IT', 'FAQ', 'ISAA'}

# Arabic normalization tables
_AR_DIACRITICS_RE = re.compile(r'[\u064B-\u065F\u0670\u0640]')
_AR_ALEF_RE = re.compile(r'[أإآٱ]')
_EASTERN_DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
_PUNCT_RE = re.compile(r'[^\w\s\u0600-\u06FF]', re.UNICODE)
_ELONGATION_RE = re.compile(r'(.)\1{2,}')

# Glue stopwords stripped from word TF-IDF (keeps key interrogatives like who/where/what/when/how)
GLUE_STOPWORDS = {
    'a', 'an', 'the', 'is', 'are', 'was', 'were', 'am', 'be', 'been', 'being',
    'do', 'does', 'did', 'can', 'could', 'would', 'should', 'will', 'shall', 'may',
    'i', 'me', 'my', 'mine', 'we', 'our', 'you', 'your', 'he', 'she', 'it', 'they', 'them',
    'this', 'that', 'these', 'those', 'in', 'on', 'at', 'to', 'for', 'of', 'with',
    'from', 'by', 'about', 'as', 'into', 'and', 'or', 'if', 'so', 'please', 'tell',
    'want', 'need', 'know', 'find', 'get', 'see', 'give', 'have', 'has', 'had',
    'there', 'here', 'type', 'use', 'forgot', 'remember', 'trying', 'looking', 'help',
    'في', 'فى', 'من', 'على', 'علي', 'عن', 'الي', 'إلى', 'الى', 'مع', 'عند', 'عندي',
    'عندى', 'ل', 'ب', 'و', 'او', 'أو', 'هل', 'انا', 'أنا', 'انت', 'إنت', 'هو', 'هي',
    'هم', 'احنا', 'دي', 'ده', 'دول', 'اللي', 'اللى', 'التي', 'الذي', 'عايز', 'عاوز',
    'محتاج', 'ممكن', 'لو', 'سمحت', 'يا', 'جماعه', 'جماعة', 'بتاع', 'بتاعه', 'بتاعت',
    'بتاعتي', 'عشان', 'علشان', 'طب', 'يعني', 'لو', 'سمحتم', 'اقدر', 'أقدر', 'اعرف', 'أعرف',
    'اجيب', 'أجيب', 'اشوف', 'أشوف',
}

# Full stopwords for OOV coverage calculation (includes question words)
STOPWORDS = GLUE_STOPWORDS | {
    'what', 'which', 'who', 'whom', 'whose', 'where', 'when', 'why', 'how',
    'ما', 'ماذا', 'مين', 'ومين', 'ايه', 'إيه', 'ازاي', 'ازاى', 'إزاي', 'وازاي', 'كيف',
    'فين', 'وين', 'وفين', 'اين', 'أين', 'امتى', 'إمتى', 'متى', 'انهي', 'أنهي',
    'مش', 'لا', 'مفيش', 'كام', 'الساعه', 'الساعة',
}

# Bilingual synonym & dialect expansion rules: (pattern, canonical_expansion)
PHRASE_EXPANSIONS = [
    # English synonyms & paraphrases
    (r'\b(marks?|results?|scores?|gpa)\b', 'grades marks results'),
    (r'\b(timetable|timetables|schedules?|classes)\b', 'schedule timetable'),
    (r'\b(subjects?)\b', 'course subject'),
    (r'\b(drop|add|enroll|enrollment|register|registration)\b', 'register add drop course'),
    (r'\b(email|e-mail|mail)\b', 'email login sign'),
    (r'\b(sign\s*in|log\s*in|login|signin)\b', 'login sign in app'),
    (r'\b(pas+w[o0]?rd|pwd|passcode)\b', 'password'),
    (r'\b(lecturers?|professors?|profs?|instructors?|teachers?|doctors?|dr|teaches|teach)\b', 'teaches doctor lecturer'),
    (r'\b(auditorium|rooms?)\b', 'hall room'),
    (r'\b(fees|tuition|payments?|receipts?)\b', 'tuition payment receipt'),
    (r'\b(grievances?|appeals?|re-?checks?)\b', 'appeal grievance grade'),
    (r'\b(mentors?|supervisors?|advisors?|advisers?)\b', 'academic advisor'),
    (r'\b(laboratories|laboratory|labs?)\b', 'computer labs'),
    (r'\b(slides?|materials?|pdfs?|recorded\s+lectures?)\b', 'books lectures materials lms'),
    (r'\b(error|broken|down|issue|problem|not\s+working)\b', 'not working error technical problem'),

    # Arabic & Egyptian Arabic synonyms & course aliases
    (r'(?:^|\s)و?(درجات|درجاتي|درجه|نتيجه|نتيجتي|النتيجه|الدرجات|اعمال السنه|علامات|تقدير|تقديرات)(?=\s|$)',
     'درجات نتيجه grades marks results'),
    (r'(?:^|\s)و?(جدول|الجدول|مواعيد|المواعيد|محاضرات|محاضره|المحاضرات|الحصص|سكاشن|سكشن)(?=\s|$)',
     'جدول محاضرات schedule timetable'),
    (r'(?:^|\s)و?(باسورد|الباسورد|باسوورد|كلمه السر|كلمه المرور|الرقم السري)(?=\s|$)',
     'كلمه المرور باسورد password'),
    (r'(?:^|\s)و?(ادخل|اسجل دخول|دخول|تسجيل دخول|ايميل|الايميل|اكونت|حساب|السيستم|سيستم|التطبيق|الابلكيشن|الاب)(?=\s|$)',
     'تسجيل دخول تطبيق سيستم login app'),
    (r'(?:^|\s)و?(اسجل|تسجيل|اضافه|اضيف|حذف|احذف|سحب|اسحب)(?=\s|$)',
     'تسجيل مواد اضافه حذف register add drop course'),
    (r'(?:^|\s)و?(ماده|مواد|كورس|كورسات)(?=\s|$)',
     'ماده course'),
    (r'(?:^|\s)و?(مصاريف|مصروفات|المصاريف|المصروفات|دفع|رسوم|ايصال|وصل)(?=\s|$)',
     'ايصال دفع مصروفات tuition payment receipt'),
    (r'(?:^|\s)و?(تظلم|تظلمات|التماس|مراجعه الدرجات|اعاده تصحيح)(?=\s|$)',
     'تظلم درجات appeal'),
    (r'(?:^|\s)و?(شؤون الطلبه|شئون الطلبه|شؤون الطلاب|شئون الطلاب|شؤون|شئون)(?=\s|$)',
     'شؤون الطلاب student affairs'),
    (r'(?:^|\s)و?(كافتيريا|الكافتيريا|كافيتريا|كانتين|اكل|شرب|فطار)(?=\s|$)',
     'كافتيريا cafeteria'),
    (r'(?:^|\s)و?(معمل|معامل|لاب|لابات|اللابات|كمبيوتر|حاسب)(?=\s|$)',
     'معامل كمبيوتر computer labs'),
    (r'(?:^|\s)و?(سكرتاريه|السكرتاريه|السكرتير|السكرتاريا)(?=\s|$)',
     'سكرتاريه secretariat'),
    (r'(?:^|\s)و?(رئيس الجامعه)(?=\s|$)',
     'رئيس الجامعه president office'),
    (r'(?:^|\s)و?(عميد|العميد)(?=\s|$)',
     'عميد الكليه dean'),
    (r'(?:^|\s)و?(المرشد|مرشد|اكاديمي|الاكاديمي)(?=\s|$)',
     'مرشد اكاديمي academic advisor'),
    (r'(?:^|\s)و?(بيدرس|بيدرسها|بيشرح|بيدي|دكتور|دكاتره|الدكاتره|استاذ)(?=\s|$)',
     'دكتور بيدرس teaches doctor'),
    (r'(?:^|\s)و?(قاعه|القاعه|مدرج|المدرج|اوضه)(?=\s|$)',
     'قاعه hall room'),
    (r'(?:^|\s)و?(مبني|المبني|كليه|الكليه|بوابه)(?=\s|$)',
     'مبني كليه بوابه building college gate'),
    (r'(?:^|\s)و?(كويز|كويزات|الكويز|الكويزات|ميدترم|الميدترم|ميد|كوز)(?=\s|$)',
     'كويز ميدترم quiz midterm'),
    (r'(?:^|\s)و?(امتحان|امتحانات|الامتحانات|فاينال|الفاينال)(?=\s|$)',
     'امتحانات exam'),
    (r'(?:^|\s)و?(كتب|الكتب|سلايدز|السلايدز|ماتيريال|الماتيريال|مسجله|المسجله|ملفات|ملازم|محتوي)(?=\s|$)',
     'كتب محاضرات مسجله books lectures lms'),
    (r'(?:^|\s)و?(تليجرام|التليجرام|تلجرام|تيليجرام|واتساب|الواتساب|واتس|جروب|جروبات|اعلانات|اخبار)(?=\s|$)',
     'جروب تليجرام واتساب اعلانات announcements'),
    (r'(?:^|\s)و?(مش شغال|مش شغاله|مش بيفتح|مش بتفتح|واقع|معلق|عطل|ايرور|ارور|مشكله|لا يعمل|مش عارف ادخل)(?=\s|$)',
     'مشكله لا يعمل مش شغال error not working'),
    (r'(?:^|\s)و?(اتواصل|تواصل|اكلم|ابعت|اوصل)(?=\s|$)',
     'تواصل contact reach'),
    # Course Arabic aliases
    (r'(?:^|\s)(الذكاء الاصطناعي|ذكاء اصطناعي|artificial intelligence)(?=\s|$)', 'DAI313'),
    (r'(?:^|\s)(طرق احصائيه|الاحصاء|احصاء|statistical methods)(?=\s|$)', 'MAT311'),
    (r'(?:^|\s)(نظم التشغيل|نظم تشغيل|اوبريتنج|operating systems)(?=\s|$)', 'CSC312'),
    (r'(?:^|\s)(اوتوماتا|الاوتوماتا|نظريه اللغات|automata)(?=\s|$)', 'SWE311'),
    (r'(?:^|\s)(التفكير العلمي|تفكير علمي|scientific thinking)(?=\s|$)', 'SCT101'),
    (r'(?:^|\s)(كتابه التقارير|تقارير فنيه|technical report)(?=\s|$)', 'TWR101'),
]

COURSE_ALIAS_PATTERNS = [
    ('DAI313', re.compile(r'(?:الذكاء\s+الاصطناعي|ذكاء\s+اصطناعي|artificial\s+intelligence)', re.I)),
    ('MAT311', re.compile(r'(?:طرق\s+احصائيه|الاحصاء|احصاء|advanced\s+statistical\s+methods)', re.I)),
    ('CSC312', re.compile(r'(?:نظم\s+التشغيل|نظم\s+تشغيل|اوبريتنج|advanced\s+operating\s+systems)', re.I)),
    ('SWE311', re.compile(r'(?:اوتوماتا|الاوتوماتا|نظريه\s+اللغات|automata\s+and\s+language)', re.I)),
    ('SCT101', re.compile(r'(?:التفكير\s+العلمي|تفكير\s+علمي|scientific\s+thinking)', re.I)),
    ('TWR101', re.compile(r'(?:كتابه\s+التقارير|تقارير\s+فنيه|technical\s+report\s+writing)', re.I)),
]


def _ensure_database():
    """Ensure the SQLite connection exists and tables are initialized safely."""
    global conn
    if conn is not None:
        return conn

    db_dir = os.path.dirname(os.path.abspath(DB_PATH))
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    needs_build = not os.path.exists(DB_PATH) or os.path.getsize(DB_PATH) == 0
    if not needs_build:
        try:
            probe = sqlite3.connect(DB_PATH, check_same_thread=False)
            has_faqs = probe.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='faqs'"
            ).fetchone()
            faq_count = probe.execute('SELECT COUNT(*) FROM faqs').fetchone()[0] if has_faqs else 0
            probe.close()
            if not has_faqs or faq_count == 0:
                needs_build = True
        except sqlite3.Error:
            needs_build = True

    if needs_build:
        try:
            import build_database
            build_database.build_database(DB_PATH, verbose=False)
        except Exception as exc:
            raise RuntimeError(f'Database is missing or corrupted and could not be initialized: {exc}') from exc

    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def canonical_code(letters, digits):
    return (letters + digits).upper()


def normalize_digits(text):
    return text.translate(_EASTERN_DIGITS)


def normalize_arabic(text):
    """Normalize Arabic characters, remove diacritics/tatweel, unify alef/teh marbuta/alef maksura."""
    text = normalize_digits(text)
    text = _AR_DIACRITICS_RE.sub('', text)
    text = _AR_ALEF_RE.sub('ا', text)
    text = text.replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي')
    # Collapse 3+ repeated letters (e.g. ازااااي -> ازاي, hellooo -> helloo)
    text = _ELONGATION_RE.sub(r'\1', text)
    return text


def normalize_codes(text):
    """'dai 313' / 'DAI_313' / 'dai313' -> 'DAI313'."""
    text = normalize_digits(text)

    def fix(match):
        letters = match.group(1)
        if letters.upper() in NOT_CODES:
            return match.group(0)
        return canonical_code(letters, match.group(2))

    return CODE_PATTERN.sub(fix, text)


def find_course_codes(text):
    text = normalize_digits(text)
    codes = []
    for letters, digits in CODE_PATTERN.findall(text):
        if letters.upper() in NOT_CODES:
            continue
        code = canonical_code(letters, digits)
        if code not in codes:
            codes.append(code)
    return codes


def find_course_mentions(text):
    """Find explicit course codes (e.g. DAI313) or course name aliases (e.g. الذكاء الاصطناعي)."""
    codes = find_course_codes(text)
    if codes:
        return codes
    base = preprocess_base(text)
    for code, pattern in COURSE_ALIAS_PATTERNS:
        if pattern.search(base) and code not in codes:
            codes.append(code)
    return codes


def preprocess_base(text):
    """Clean, lowercase, Arabic-normalize, and normalize course codes without synonym expansion."""
    if not text:
        return ''
    text = normalize_codes(text)
    text = normalize_arabic(text)
    text = text.lower()
    text = _PUNCT_RE.sub(' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def preprocess_for_matching(text):
    """Preprocess text and append bilingual canonical concepts for matching."""
    base = preprocess_base(text)
    if not base:
        return ''
    extras = []
    for pattern, expansion in PHRASE_EXPANSIONS:
        if re.search(pattern, base):
            extras.append(expansion.lower())
    if extras:
        return f"{base} {' '.join(extras)}"
    return base


def detect_language(text):
    """Detect whether to respond in Arabic ('ar') or English ('en')."""
    if not text:
        return 'en'
    ar_chars = len(ARABIC_CHAR_RE.findall(text))
    if ar_chars == 0:
        return 'en'

    # Exclude course codes and standard tech acronyms (LMS, SIS, DAI313) when counting Latin words
    stripped = CODE_PATTERN.sub(' ', normalize_digits(text))
    latin_words = [w for w in LATIN_WORD_RE.findall(stripped) if w.upper() not in TECH_ACRONYMS]
    ar_words = re.findall(r'[\u0621-\u064A]+', text)

    if len(ar_words) >= len(latin_words) * 0.4 or ar_chars >= 3:
        # Prefer Arabic whenever the student writes Arabic phrases (even mixed with LMS/SIS/codes)
        if len(ar_words) >= 1 and (len(latin_words) <= len(ar_words) * 2):
            return 'ar'
    return 'ar' if ar_chars > sum(len(w) for w in latin_words) else 'en'


def is_arabic_text(text):
    return bool(text and len(ARABIC_CHAR_RE.findall(text)) >= 3)


def hall_codes():
    """Hall names such as DS312 look like course codes: do not treat them as unknown courses."""
    db = _ensure_database()
    rows = db.execute('SELECT room FROM locations WHERE room IS NOT NULL').fetchall()
    found = set()
    for (room,) in rows:
        for code in find_course_codes(room):
            found.add(code)
    return found


# ------------------------------------------------------------------- index
word_vectorizer = None
char_vectorizer = None
word_matrix = None
char_matrix = None
faq_ids = []
question_vocab = set()
_signature = None


def load_questions():
    db = _ensure_database()
    rows = db.execute('''
        SELECT faq_id, canonical_question FROM faqs
        UNION ALL
        SELECT faq_id, variant_text FROM question_variants
    ''').fetchall()
    ids = []
    texts = []
    base_vocab = set()
    for faq_id, text in rows:
        ids.append(faq_id)
        base = preprocess_base(text)
        for tok in base.split():
            if tok not in STOPWORDS and len(tok) >= 2:
                base_vocab.add(tok)
        texts.append(preprocess_for_matching(text))
    return ids, texts, base_vocab


def database_signature():
    """Changes whenever FAQs, variants, or translations are added/edited."""
    db = _ensure_database()
    version = db.execute('PRAGMA data_version').fetchone()[0]
    n_faqs = db.execute('SELECT COUNT(*) FROM faqs').fetchone()[0]
    n_variants = db.execute('SELECT COUNT(*) FROM question_variants').fetchone()[0]
    has_trans = db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='faq_translations'"
    ).fetchone()
    n_trans = db.execute('SELECT COUNT(*) FROM faq_translations').fetchone()[0] if has_trans else 0
    return (version, n_faqs, n_variants, n_trans)


def build_index():
    """Fit word and character TF-IDF indices once on the stored bilingual questions."""
    global word_vectorizer, char_vectorizer, word_matrix, char_matrix, faq_ids, question_vocab, _signature
    with lock:
        _ensure_database()
        ids, texts, base_vocab = load_questions()
        word_vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            sublinear_tf=True,
            stop_words=sorted(GLUE_STOPWORDS),
            token_pattern=r'(?u)\b\w+\b',
        )
        char_vectorizer = TfidfVectorizer(
            analyzer='char_wb',
            ngram_range=(3, 5),
            sublinear_tf=True,
        )
        word_matrix = word_vectorizer.fit_transform(texts)
        char_matrix = char_vectorizer.fit_transform(texts)
        faq_ids = ids
        question_vocab = set(word_vectorizer.vocabulary_.keys()) | base_vocab
        _signature = database_signature()
    return word_vectorizer, word_matrix, faq_ids


def refresh_if_changed():
    """Automatically rebuild index when DB contents change."""
    with lock:
        if _signature != database_signature():
            build_index()


def _in_domain_token(token):
    """Return True if token is in corpus vocabulary or a close typo of a domain word."""
    if token in question_vocab:
        return True
    # Check fuzzy similarity against domain vocabulary of similar length (handles typos like 'pasword')
    if len(token) < 4:
        return False
    for vocab_word in question_vocab:
        if ' ' in vocab_word or abs(len(vocab_word) - len(token)) > 2:
            continue
        if difflib.SequenceMatcher(None, token, vocab_word).ratio() >= 0.78:
            return True
    return False


def _query_coverage(raw_question):
    """Measure fraction of non-stopword query tokens that belong to the college domain."""
    expanded = preprocess_for_matching(raw_question)
    base = preprocess_base(raw_question)
    tokens = [t for t in base.split() if t not in STOPWORDS and len(t) >= 2]
    if not tokens:
        return 1.0

    # If phrase expansion added domain concepts, count those words as covered
    expanded_tokens = set(expanded.split()) - set(base.split())
    matched = 0
    for tok in tokens:
        if _in_domain_token(tok):
            matched += 1
        elif expanded_tokens and any(re.search(p, tok) for p, _ in PHRASE_EXPANSIONS):
            matched += 1
    return matched / len(tokens)


# ----------------------------------------------------------------- scoring
def score_faqs(question, allowed=None):
    """One score per FAQ: highest hybrid word+char similarity adjusted by domain coverage."""
    refresh_if_changed()
    processed = preprocess_for_matching(question)
    if not processed:
        return {}

    q_word = word_vectorizer.transform([processed])
    q_char = char_vectorizer.transform([processed])

    word_scores = cosine_similarity(q_word, word_matrix)[0]
    char_scores = cosine_similarity(q_char, char_matrix)[0]

    coverage = _query_coverage(question)
    # Damp out-of-domain queries (e.g., "What is the weather today?") so 1 stray word can't hijack
    coverage_factor = 0.10 + 0.90 * (coverage ** 1.5) if coverage < 1.0 else 1.0

    best = {}
    for i, faq_id in enumerate(faq_ids):
        if allowed is not None and faq_id not in allowed:
            continue
        combined = float((0.68 * word_scores[i] + 0.32 * char_scores[i]) * coverage_factor)
        if faq_id not in best or combined > best[faq_id]:
            best[faq_id] = combined
    return best


def top_two(best):
    first_id, first_score = None, 0.0
    second_id, second_score = None, 0.0
    for faq_id, score in best.items():
        if score > first_score:
            second_id, second_score = first_id, first_score
            first_id, first_score = faq_id, score
        elif score > second_score:
            second_id, second_score = faq_id, score
    return first_id, first_score, second_id, second_score


def _clarify_message(lang, best, first_id, second_id):
    """Build a helpful clarification message when a query is genuinely ambiguous."""
    db = _ensure_database()
    rows = db.execute(
        'SELECT faq_id, category, course_id, location_id FROM faqs WHERE faq_id IN (?, ?)',
        (first_id, second_id),
    ).fetchall()
    categories = {r[1] for r in rows}
    course_ids = {r[2] for r in rows if r[2] is not None}
    location_ids = {r[3] for r in rows if r[3] is not None}

    if categories == {'courses'} or len(course_ids) >= 2:
        codes = [r[0] for r in db.execute('SELECT code FROM courses ORDER BY course_id').fetchall()]
        codes_str = ', '.join(codes)
        if lang == 'ar':
            return f'ممكن تحدد تقصد أنهي مادة بالظبط؟ المواد المتاحة: {codes_str}.'
        return f'Which course are you asking about? Available courses: {codes_str}.'

    if categories == {'locations'} and len(location_ids) >= 2:
        if lang == 'ar':
            return 'تقصد أنهي قاعة أو مكان بالظبط؟ مثلاً: قاعة DS312 أو قاعة DD321.'
        return 'Which hall or location do you mean? For example: Hall DS312 or Hall DD321.'

    return CLARIFY_AR if lang == 'ar' else CLARIFY_EN


# --------------------------------------------------------- core retrieval API
def find_faq(question, threshold=THRESHOLD):
    """Return (result, message, best_score).
    result  = FAQ id (int), or 'fallback', or 'clarify'
    message = message to show when not directly answering (otherwise None)
    best_score = similarity score of top candidate
    """
    if not question or question.strip() == '':
        return 'clarify', EMPTY_EN, 0.0

    lang = detect_language(question)
    fallback_msg = FALLBACK_AR if lang == 'ar' else FALLBACK_EN

    with lock:
        refresh_if_changed()
        db = _ensure_database()

        # Quick check for completely out-of-domain queries
        if _query_coverage(question) < 0.20:
            return 'fallback', fallback_msg, 0.0

        allowed = None
        halls = hall_codes()
        matched_code = None
        for code in find_course_mentions(question):
            if code in halls:
                continue  # a hall name like DS312/DD321, not a course
            row = db.execute('SELECT course_id FROM courses WHERE code = ?', (code,)).fetchone()
            if row is None:
                if lang == 'ar':
                    msg = f'معنديش معلومات عن كود المادة {code}. يا ريت تتأكد من كود المادة وتجرب تاني.'
                else:
                    msg = f'I do not have information about {code}. Please check the course code.'
                return 'clarify', msg, 0.0
            rows = db.execute('SELECT faq_id FROM faqs WHERE course_id = ?', (row[0],)).fetchall()
            allowed = {r[0] for r in rows}
            matched_code = code
            break

        # Also check if user named a hall explicitly -> boost/filter hall or course-in-hall questions cleanly
        best = score_faqs(question, allowed)
        first_id, first_score, second_id, second_score = top_two(best)

        if first_id is None or first_score < threshold:
            return 'fallback', fallback_msg, float(first_score)

        # If a specific course code was matched and has a clear top FAQ, don't over-trigger clarify
        effective_margin = MARGIN * 0.5 if matched_code else MARGIN
        if second_id is not None and (first_score - second_score) < effective_margin:
            return 'clarify', _clarify_message(lang, best, first_id, second_id), float(first_score)

        return first_id, None, float(first_score)


def _fetch_answer_text(faq_id, lang):
    """Retrieve the best answer text in the requested language without inventing data."""
    db = _ensure_database()
    if lang == 'ar':
        has_trans = db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='faq_translations'"
        ).fetchone()
        if has_trans:
            row = db.execute(
                'SELECT answer_text FROM faq_translations WHERE faq_id = ? AND lang = ?',
                (faq_id, 'ar'),
            ).fetchone()
            if row and row[0]:
                return row[0]

    row = db.execute('SELECT answer_text FROM faqs WHERE faq_id = ?', (faq_id,)).fetchone()
    if not row:
        return FALLBACK_AR if lang == 'ar' else FALLBACK_EN
    answer = row[0]
    if lang == 'ar' and not is_arabic_text(answer):
        return f'الإجابة المتاحة في قاعدة البيانات:\n{answer}'
    return answer


def get_answer(question):
    """Return the answer string for a single standalone question (backward compatible)."""
    if not question or not question.strip():
        return EMPTY_EN
    lang = detect_language(question)
    result, message, _score = find_faq(question)
    if message is not None:
        return message
    with lock:
        return _fetch_answer_text(result, lang)


# --------------------------------------------------------- conversational layer
_GREETING_RE = re.compile(
    r'^(?:hi+|hello+|hey+|good\s+(?:morning|afternoon|evening)|'
    r'اهلا|أهلا|اهلين|مرحبا|مرحباً|السلام\s+عليكم|وعليكم\s+السلام|ازيك|إزيك|ازيكم|صباح\s+الخير|مساء\s+الخير|هاي|هلو)[!.,؟?\s]*$',
    re.IGNORECASE,
)
_THANKS_RE = re.compile(
    r'^(?:thanks?|thank\s+you|thx|ty|appreciated?|great\s+thanks|'
    r'شكرا|شكراً|متشكر|تسلم|تسلميلي|يعطيك\s+العافيه|يعطيك\s+العافية|جزاك\s+الله\s+خيرا|جزاك\s+الله\s+خراً|تمام\s+شكرا)[!.,؟?\s]*$',
    re.IGNORECASE,
)
_IDENTITY_RE = re.compile(
    r'(?:who\s+are\s+you|what\s+(?:can|do)\s+you\s+do|how\s+can\s+you\s+help|'
    r'انت\s+مين|إنت\s+مين|من\s+انت|بتعمل\s+ايه|تقدر\s+تساعدني\s+في\s+ايه|بتساعد\s+في\s+ايه)',
    re.IGNORECASE,
)
_FOLLOWUP_CUE_RE = re.compile(
    r'\b(?:it|its|that|there|they|them|their|same|also|and|what\s+about|how\s+about)\b|'
    r'(?:بتاعتها|بتاعه|بتاعتهم|فيها|هناك|معاهم|معاه|معاها|مكانه|مكانها|والقاعه|والقاعة|'
    r'ومين|طب\s+و|ولو|وبعدين|طيب\s+و|ازاي\s+اتواصل|اتواصل\s+معاهم)',
    re.IGNORECASE,
)

_ENTITY_PATTERNS = [
    ('Student Affairs', re.compile(r'student\s+affairs|شؤون\s+الطلاب|شئون\s+الطلاب|شؤون\s+الطلبه|شئون\s+الطلبه', re.I)),
    ('Academic advisor', re.compile(r'academic\s+advisor|المرشد\s+الاكاديمي|المرشد\s+الأكاديمي', re.I)),
    ('SIS', re.compile(r'\bSIS\b', re.I)),
    ('LMS', re.compile(r'\bLMS\b', re.I)),
    ('cafeteria', re.compile(r'cafeteria|الكافتيريا|كافتيريا', re.I)),
    ('secretariat', re.compile(r'secretariat|السكرتارية|السكرتارية|سكرتارية', re.I)),
    ('computer labs', re.compile(r'computer\s+labs?|معامل\s+الكمبيوتر', re.I)),
]


def _extract_history_pairs(history):
    """Normalize Gradio history (MessageDict list or legacy tuple list) into (role, text) pairs."""
    messages = []
    if not history:
        return messages
    for item in history:
        if isinstance(item, dict):
            role = item.get('role', '')
            content = item.get('content', '')
            if isinstance(content, list):
                # Gradio multimodal content list -> join text chunks
                parts = [p.get('text', '') if isinstance(p, dict) else str(p) for p in content]
                content = ' '.join(parts)
            if role and content:
                messages.append((role, str(content)))
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            if item[0]:
                messages.append(('user', str(item[0])))
            if item[1]:
                messages.append(('assistant', str(item[1])))
    return messages


def _extract_last_context_entity(messages):
    """Find the most recent course code, hall code, or campus entity mentioned in chat history."""
    for _role, text in reversed(messages):
        codes = find_course_codes(text)
        if codes:
            return codes[0]
        for entity_name, pattern in _ENTITY_PATTERNS:
            if pattern.search(text):
                return entity_name
    return None


def _resolve_followup(question, history):
    """Expand short or anaphoric follow-up questions using recent conversation context."""
    messages = _extract_history_pairs(history)
    if not messages:
        return question

    # 1. If the assistant just asked for clarification and user replied with a short entity/code
    last_assistant = next((txt for role, txt in reversed(messages) if role == 'assistant'), '')
    last_user = next((txt for role, txt in reversed(messages) if role == 'user'), '')
    is_last_clarify = any(
        marker in last_assistant
        for marker in (
            'Which course', 'Which hall', 'more than one topic',
            'أنهي مادة', 'أنهي قاعة', 'أكتر من موضوع', 'كود المادة',
        )
    )
    q_words = preprocess_base(question).split()
    if is_last_clarify and last_user and len(q_words) <= 4:
        return f'{last_user} {question}'

    # 2. If user already specified a course code or named entity, do not inject old context
    if find_course_codes(question) or any(p.search(question) for _, p in _ENTITY_PATTERNS):
        return question

    # 3. Inject recent entity only when follow-up cues are present or query is very short
    has_cue = bool(_FOLLOWUP_CUE_RE.search(question))
    content_tokens = [t for t in q_words if t not in STOPWORDS]
    if has_cue or len(content_tokens) <= 2:
        entity = _extract_last_context_entity(messages)
        if entity:
            return f'{question} {entity}'

    return question


def get_response(question, history=None):
    """Full conversational entry point supporting greetings, Arabic/English/mixed queries, and follow-ups."""
    if not question or not question.strip():
        return EMPTY_AR if detect_language(question or '') == 'ar' else EMPTY_EN

    cleaned = question.strip()
    lang = detect_language(cleaned)

    if _GREETING_RE.match(cleaned):
        if lang == 'ar':
            return (
                'أهلاً بك في **مساعد ISAA للطلاب**! 👋\n'
                'أقدر أساعدك في الأسئلة الخاصة بمواد الكلية والدكاترة، أماكن القاعات والمكاتب، '
                'جهات التواصل، وإجراءات تطبيق الطالب ونظام SIS وLMS.\n\n'
                'اسألني سؤالك بالعربي أو بالإنجليزي!'
            )
        return (
            'Hello! Welcome to **ISAA Assistant** 👋\n'
            'I can help you with LUM courses, lecturers, campus locations, contacts, '
            'and procedures for the Student App, SIS, and LMS.\n\n'
            'Feel free to ask in English or Arabic!'
        )

    if _THANKS_RE.match(cleaned):
        if lang == 'ar':
            return 'العفو! بالتوفيق في دراستك، ولو احتجت أي مساعدة تانية أنا موجود دايماً.'
        return "You're welcome! Best of luck with your studies — feel free to ask anytime."

    if _IDENTITY_RE.search(cleaned):
        if lang == 'ar':
            return (
                'أنا **مساعد ISAA (ISAA Assistant)**، المساعد الجامعي الذكي لطلاب كلية الحاسبات بالجامعة (LUM).\n'
                'بجاوبك من قاعدة المعرفة الموثقة للكلية عن:\n'
                '- الجداول، الدرجات، التسجيل، التظلمات، وتغيير كلمة المرور\n'
                '- تطبيق الطالب ومنصات **SIS** و **LMS**\n'
                '- المواد الدراسية، الدكاترة، وأماكن القاعات والمكاتب\n'
                '- طرق التواصل مع المرشد الأكاديمي وشؤون الطلاب والدعم الفني'
            )
        return (
            'I am **ISAA Assistant**, your LUM college student assistant.\n'
            'I answer questions from our verified college knowledge base about:\n'
            '- Class & exam schedules, grades, course registration, appeals, and passwords\n'
            '- The Student App, **SIS**, and **LMS** platforms\n'
            '- Courses, lecturers, and campus hall/office locations\n'
            '- Contacting your academic advisor, Student Affairs, and technical support'
        )

    resolved_question = _resolve_followup(cleaned, history)
    result, message, _score = find_faq(resolved_question)
    if message is not None:
        # Ensure message matches the user's current language even if resolved_question mixed languages
        if lang == 'ar' and not is_arabic_text(message):
            if result == 'fallback':
                return FALLBACK_AR
            return CLARIFY_AR
        return message

    with lock:
        return _fetch_answer_text(result, lang)


build_index()


if __name__ == '__main__':
    samples = [
        'How do I log in?',
        'Who teaches dai 313?',
        'Where is hall DD321?',
        'What is CS999?',
        'Where is the nearest pharmacy?',
        'إزاي أعرف جدول المحاضرات؟',
        'عندي محاضرة بكرة الساعة كام؟',
        'إزاي أجيب درجاتي؟',
        'مش عارف أدخل على السيستم.',
        'إزاي أغير الباسورد؟',
        'فين المحاضرات المسجلة؟',
    ]
    for q in samples:
        print(q, '->', get_response(q))
