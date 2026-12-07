import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'isaa.db')

APP = 'LUM student app screens (Fall 2026)'
STU = 'Information from LUM students (verify with Student Affairs)'
DAY = '2026-12-07'


def build_database(db_path=DB_PATH, verbose=True):
    """Create and populate the ISAA SQLite knowledge base with English & Arabic FAQs."""
    db_dir = os.path.dirname(os.path.abspath(db_path))
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except PermissionError:
            pass

    conn = sqlite3.connect(db_path)
    conn.execute('PRAGMA foreign_keys = OFF')
    for tbl in ('faq_translations', 'question_variants', 'faqs', 'contacts', 'locations', 'courses'):
        conn.execute(f'DROP TABLE IF EXISTS {tbl}')
    conn.commit()
    conn.execute('PRAGMA foreign_keys = ON')

    conn.execute('''
    CREATE TABLE courses (
        course_id     INTEGER PRIMARY KEY,
        code          TEXT NOT NULL UNIQUE,
        title         TEXT NOT NULL,
        credit_hours  INTEGER,
        description   TEXT,
        prerequisites TEXT,
        source_ref    TEXT,
        last_verified TEXT
    )''')

    conn.execute('''
    CREATE TABLE locations (
        location_id   INTEGER PRIMARY KEY,
        name          TEXT NOT NULL,
        building      TEXT,
        floor         INTEGER,
        room          TEXT,
        source_ref    TEXT,
        last_verified TEXT
    )''')

    conn.execute('''
    CREATE TABLE contacts (
        contact_id    INTEGER PRIMARY KEY,
        role          TEXT NOT NULL,
        name          TEXT,
        email         TEXT,
        office_hours  TEXT,
        source_ref    TEXT,
        last_verified TEXT
    )''')

    conn.execute('''
    CREATE TABLE faqs (
        faq_id             INTEGER PRIMARY KEY,
        category           TEXT NOT NULL,
        canonical_question TEXT NOT NULL,
        answer_text        TEXT NOT NULL,
        course_id          INTEGER REFERENCES courses(course_id),
        location_id        INTEGER REFERENCES locations(location_id),
        contact_id         INTEGER REFERENCES contacts(contact_id),
        source_ref         TEXT,
        last_verified      TEXT
    )''')

    conn.execute('''
    CREATE TABLE question_variants (
        variant_id   INTEGER PRIMARY KEY,
        faq_id       INTEGER NOT NULL REFERENCES faqs(faq_id) ON DELETE CASCADE,
        variant_text TEXT NOT NULL
    )''')

    conn.execute('''
    CREATE TABLE faq_translations (
        translation_id INTEGER PRIMARY KEY,
        faq_id         INTEGER NOT NULL REFERENCES faqs(faq_id) ON DELETE CASCADE,
        lang           TEXT NOT NULL,
        question_text  TEXT NOT NULL,
        answer_text    TEXT NOT NULL,
        UNIQUE (faq_id, lang)
    )''')

    conn.commit()
    if verbose:
        print('Tables created')

    courses = [
        (1, 'DAI313', 'Artificial Intelligence',      None, None, None, APP, DAY),
        (2, 'MAT311', 'Advanced Statistical Methods', None, None, None, APP, DAY),
        (3, 'CSC312', 'Advanced Operating Systems',   None, None, None, APP, DAY),
        (4, 'SWE311', 'Automata and Language Theory', None, None, None, APP, DAY),
        (5, 'SCT101', 'Scientific Thinking',          None, None, None, APP, DAY),
        (6, 'TWR101', 'Technical Report Writing',     None, None, None, APP, DAY),
    ]
    conn.executemany('INSERT INTO courses VALUES (?, ?, ?, ?, ?, ?, ?, ?)', courses)

    locations = [
        (1, 'College building',            'First building facing Gate 3',               None, None,          STU, DAY),
        (2, 'Student Affairs office',      'Computers and Dentistry building',           2,    None,          STU, DAY),
        (3, 'Computer labs',               None,                                         1,    '0-5 to 0-40', STU, DAY),
        (4, 'Secretariat',                 None,                                         3,    None,          STU, DAY),
        (5, 'Cafeteria',                   None,                                         2,    None,          STU, DAY),
        (6, 'Hall DS312',                  'Pharmacy and Health Sciences building',      None, 'DS312',       APP, DAY),
        (7, 'Hall DD321',                  'Faculty of Oral and Dental Medicine building', None, 'DD321',     APP, DAY),
        (8, "University president's office", None,                                       3,    None,          STU, DAY),
    ]
    conn.executemany('INSERT INTO locations VALUES (?, ?, ?, ?, ?, ?, ?)', locations)

    contacts = [
        (1, 'Academic advisor',            None, None, None, 'Microsoft Teams (per student)', DAY),
        (2, 'Student Affairs',             None, None, None, STU, DAY),
        (3, 'Technical support (SIS/LMS)', None, None, None, STU, DAY),
        (4, 'Department secretary',        None, None, None, STU, DAY),
    ]
    conn.executemany('INSERT INTO contacts VALUES (?, ?, ?, ?, ?, ?, ?)', contacts)

    conn.commit()
    if verbose:
        print('Courses, locations and contacts inserted')

    next_id = [1]

    def add_faq(
        category,
        question,
        answer,
        variants,
        ar_question,
        ar_answer,
        ar_variants,
        course_id=None,
        location_id=None,
        contact_id=None,
        source=STU,
    ):
        faq_id = next_id[0]
        next_id[0] += 1
        conn.execute(
            'INSERT INTO faqs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
            (faq_id, category, question, answer, course_id, location_id, contact_id, source, DAY),
        )
        all_variants = list(variants) + [ar_question] + list(ar_variants)
        conn.executemany(
            'INSERT INTO question_variants (faq_id, variant_text) VALUES (?, ?)',
            [(faq_id, v) for v in all_variants],
        )
        conn.execute(
            'INSERT INTO faq_translations (faq_id, lang, question_text, answer_text) VALUES (?, ?, ?, ?)',
            (faq_id, 'ar', ar_question, ar_answer),
        )

    # ------------------------------------------------------------------ COURSES (10)
    add_faq(
        'courses',
        'Who teaches DAI313?',
        'DAI313 (Artificial Intelligence) lectures are taught by Dr. Mohamed Ahmed Said Moursi.',
        ['Which doctor gives the DAI313 lectures?', 'Name of the DAI313 lecturer', 'DAI313 instructor'],
        'من يدرس مادة DAI313؟',
        'محاضرات مادة DAI313 (الذكاء الاصطناعي - Artificial Intelligence) بيدرسها د. محمد أحمد سعيد مرسي (Dr. Mohamed Ahmed Said Moursi).',
        [
            'مين بيدرس مادة DAI313؟',
            'مين دكتور ماده الذكاء الاصطناعي DAI313؟',
            'اسم دكتور DAI313 ايه؟',
            'مين بيشرح DAI313؟',
        ],
        course_id=1,
        source=APP,
    )
    add_faq(
        'courses',
        'Which hall are the DAI313 lectures in?',
        'DAI313 lectures are in hall DD321, in the Faculty of Oral and Dental Medicine building.',
        ['Where do we attend DAI313 lectures?', 'DAI313 lecture room', 'In which room is the DAI313 class held?'],
        'في أي قاعة تقام محاضرات DAI313؟',
        'محاضرات مادة DAI313 بتكون في قاعة DD321، في مبنى كلية طب وجراحة الفم والأسنان.',
        [
            'محاضرة DAI313 في قاعة ايه؟',
            'فين محاضرات DAI313؟',
            'مدرج DAI313 فين؟',
            'قاعة مادة الذكاء الاصطناعي DAI313',
        ],
        course_id=1,
        source=APP,
    )
    add_faq(
        'courses',
        'Who teaches SCT101?',
        'SCT101 (Scientific Thinking, shown as SCT_101 in the app) lectures are taught by Dr. Ahmed Mohamed Maher Mahmoud Abdelnasser.',
        ['Which doctor gives the SCT101 lectures?', 'Name of the SCT101 lecturer', 'SCT101 instructor'],
        'من يدرس مادة SCT101؟',
        'محاضرات مادة SCT101 (التفكير العلمي - Scientific Thinking، وبتظهر في التطبيق باسم SCT_101) بيدرسها د. أحمد محمد ماهر محمود عبد الناصر.',
        [
            'مين بيدرس مادة SCT101؟',
            'مين دكتور التفكير العلمي SCT101؟',
            'اسم دكتور SCT101 ايه؟',
            'مين بيشرح SCT101؟',
        ],
        course_id=5,
        source=APP,
    )
    add_faq(
        'courses',
        'Which hall are the SCT101 lectures in?',
        'SCT101 lectures are in hall DS312, in the Pharmacy and Health Sciences building.',
        ['Where do we attend SCT101 lectures?', 'SCT101 lecture room', 'In which room is the SCT101 class held?'],
        'في أي قاعة تقام محاضرات SCT101؟',
        'محاضرات مادة SCT101 بتكون في قاعة DS312، في مبنى الصيدلة والعلوم الصحية.',
        [
            'محاضرة SCT101 في قاعة ايه؟',
            'فين محاضرات SCT101؟',
            'قاعة مادة التفكير العلمي SCT101',
            'مدرج SCT101 فين؟',
        ],
        course_id=5,
        source=APP,
    )
    add_faq(
        'courses',
        'Who teaches MAT311?',
        'MAT311 (Advanced Statistical Methods) tutorial sessions are taught by Dr. Mohamed Mohamed Mousa Mahmoud.',
        ['Which doctor gives the MAT311 tutorials?', 'Name of the MAT311 lecturer', 'MAT311 instructor'],
        'من يدرس سكاشن مادة MAT311؟',
        'سكاشن مادة MAT311 (الطرق الإحصائية المتقدمة - Advanced Statistical Methods) بيدرسها د. محمد محمد موسى محمود.',
        [
            'مين بيدرس مادة MAT311؟',
            'مين دكتور الاحصاء MAT311؟',
            'اسم دكتور MAT311 ايه؟',
            'مين بيدي توتوريال MAT311؟',
        ],
        course_id=2,
        source=APP,
    )
    add_faq(
        'courses',
        'Which hall are the MAT311 tutorials in?',
        'MAT311 tutorial sessions are in hall DD321, in the Faculty of Oral and Dental Medicine building.',
        ['Where do we attend MAT311 tutorials?', 'MAT311 tutorial room', 'In which room is the MAT311 class held?'],
        'في أي قاعة تقام سكاشن MAT311؟',
        'سكاشن مادة MAT311 بتكون في قاعة DD321، في مبنى كلية طب وجراحة الفم والأسنان.',
        [
            'سكشن MAT311 في قاعة ايه؟',
            'فين توتوريال MAT311؟',
            'محاضرات MAT311 في أنهي قاعة؟',
            'قاعة مادة الاحصاء MAT311',
        ],
        course_id=2,
        source=APP,
    )
    add_faq(
        'courses',
        'Who teaches SWE311?',
        'SWE311 (Automata and Language Theory) lectures are taught by Dr. Alaa Mohamed Zaki.',
        ['Which doctor gives the SWE311 lectures?', 'Name of the SWE311 lecturer', 'SWE311 instructor'],
        'من يدرس مادة SWE311؟',
        'محاضرات مادة SWE311 (نظرية اللغات والأوتوماتا - Automata and Language Theory) بيدرسها د. علاء محمد زكي.',
        [
            'مين بيدرس مادة SWE311؟',
            'مين دكتور الاوتوماتا SWE311؟',
            'اسم دكتور SWE311 ايه؟',
            'مين بيشرح SWE311؟',
        ],
        course_id=4,
        source=APP,
    )
    add_faq(
        'courses',
        'What is the course name of SWE311?',
        'SWE311 is Automata and Language Theory.',
        ['What is SWE311 called?', 'Title of the subject with code SWE311', 'SWE311 subject name'],
        'ما اسم مادة SWE311؟',
        'مادة SWE311 هي مادة نظرية اللغات والأوتوماتا (Automata and Language Theory).',
        [
            'مادة SWE311 اسمها ايه؟',
            'كود SWE311 بتاع ماده ايه؟',
            'ايه هي مادة SWE311؟',
        ],
        course_id=4,
        source=APP,
    )
    add_faq(
        'courses',
        'What is the course name of CSC312?',
        'CSC312 is Advanced Operating Systems.',
        ['What is CSC312 called?', 'Title of the subject with code CSC312', 'CSC312 subject name'],
        'ما اسم مادة CSC312؟',
        'مادة CSC312 هي مادة نظم التشغيل المتقدمة (Advanced Operating Systems).',
        [
            'مادة CSC312 اسمها ايه؟',
            'كود CSC312 بتاع ماده ايه؟',
            'ايه هي مادة CSC312؟',
        ],
        course_id=3,
        source=APP,
    )
    add_faq(
        'courses',
        'What is the course name of TWR101?',
        'TWR101 is Technical Report Writing.',
        ['What is TWR101 called?', 'Title of the subject with code TWR101', 'TWR101 subject name'],
        'ما اسم مادة TWR101؟',
        'مادة TWR101 هي مادة كتابة التقارير الفنية (Technical Report Writing).',
        [
            'مادة TWR101 اسمها ايه؟',
            'كود TWR101 بتاع ماده ايه؟',
            'ايه هي مادة TWR101؟',
        ],
        course_id=6,
        source=APP,
    )

    # ---------------------------------------------------------------- LOCATIONS (8)
    add_faq(
        'locations',
        'Where is the college building?',
        'The college is the first building facing Gate 3.',
        ['How do I find the college from Gate 3?', 'Location of the faculty campus', 'Which building is our faculty in?'],
        'أين يقع مبنى الكلية؟',
        'مبنى الكلية هو أول مبنى في مواجهة بوابة 3 (Gate 3).',
        [
            'مبنى الكلية فين؟',
            'بوابة 3 فين ومبنى الكلية؟',
            'اوصل للكلية من بوابة 3 ازاي؟',
            'مكان مبنى الكلية فين؟',
        ],
        location_id=1,
    )
    add_faq(
        'locations',
        'Where is the Student Affairs office?',
        'Student Affairs is on the second floor, opposite the cafeteria and to the right of the reception.',
        ['How do I get to student affairs?', 'Which floor is student affairs on?', 'Student affairs office location'],
        'أين يوجد مكتب شؤون الطلاب؟',
        'مكتب شؤون الطلاب موجود في الدور الثاني، قدام الكافتيريا وعلى يمين الاستقبال.',
        [
            'فين شؤون الطلبة؟',
            'شئون الطلاب في الدور الكام؟',
            'مكتب شؤون الطلاب فين؟',
            'اوصل لشؤون الطلبة ازاي؟',
        ],
        location_id=2,
    )
    add_faq(
        'locations',
        'Where are the computer labs?',
        'The computer labs are on the first floor, rooms 0-5 to 0-40.',
        ['Which floor has the computer laboratories?', 'Where can I find a computer lab room?', 'Computer lab room numbers'],
        'أين توجد معامل الكمبيوتر؟',
        'معامل الكمبيوتر موجودة في الدور الأول، من قاعة 0-5 إلى قاعة 0-40.',
        [
            'معامل الكمبيوتر فين؟',
            'معمل الحاسب في الدور الكام؟',
            'فين اللابات؟',
            'ارقام معامل الكمبيوتر ايه؟',
        ],
        location_id=3,
    )
    add_faq(
        'locations',
        'Where is the secretariat office?',
        "The secretariat is on the third floor, next to the university president's office.",
        ["How do I find the secretary's office?", 'Which floor is the secretariat on?', 'Secretariat location'],
        'أين يوجد مكتب السكرتارية؟',
        'مكتب السكرتارية موجود في الدور الثالث، جنب مكتب رئيس الجامعة.',
        [
            'فين السكرتارية؟',
            'مكتب السكرتير فين؟',
            'السكرتارية في الدور الكام؟',
            'اوصل للسكرتارية ازاي؟',
        ],
        location_id=4,
    )
    add_faq(
        'locations',
        'Where is the cafeteria?',
        'The cafeteria is on the second floor, opposite the Student Affairs office.',
        ['Where can I buy food or drinks at the college?', 'Which floor is the cafeteria on?', 'Cafeteria location'],
        'أين توجد الكافتيريا؟',
        'الكافتيريا موجودة في الدور الثاني، قدام مكتب شؤون الطلاب.',
        [
            'فين الكافتيريا؟',
            'الكافتيريا في الدور الكام؟',
            'اشتري اكل او مشروبات منين في الكلية؟',
            'مكان الكافتيريا فين؟',
        ],
        location_id=5,
    )
    add_faq(
        'locations',
        'Where is hall DS312?',
        'Hall DS312 is in the Pharmacy and Health Sciences building.',
        ['How do I find lecture room DS312?', 'Which building has DS312?', 'DS312 hall location'],
        'أين توجد قاعة DS312؟',
        'قاعة DS312 موجودة في مبنى الصيدلة والعلوم الصحية.',
        [
            'فين قاعة DS312؟',
            'مدرج DS312 في أنهي مبنى؟',
            'اوصل لقاعة DS312 ازاي؟',
        ],
        location_id=6,
        source=APP,
    )
    add_faq(
        'locations',
        'Where is hall DD321?',
        'Hall DD321 is in the Faculty of Oral and Dental Medicine building.',
        ['How do I find lecture room DD321?', 'Which building has DD321?', 'DD321 hall location'],
        'أين توجد قاعة DD321؟',
        'قاعة DD321 موجودة في مبنى كلية طب وجراحة الفم والأسنان.',
        [
            'فين قاعة DD321؟',
            'مدرج DD321 في أنهي مبنى؟',
            'اوصل لقاعة DD321 ازاي؟',
        ],
        location_id=7,
        source=APP,
    )
    add_faq(
        'locations',
        "Where is the university president's office?",
        "The university president's office is on the third floor, next to the secretariat.",
        ['Which floor is the president office on?', "How do I find the university head's office?", 'University president office location'],
        'أين يوجد مكتب رئيس الجامعة؟',
        'مكتب رئيس الجامعة موجود في الدور الثالث، جنب السكرتارية.',
        [
            'فين مكتب رئيس الجامعة؟',
            'مكتب رئيس الجامعة في الدور الكام؟',
            'اوصل لمكتب رئيس الجامعة ازاي؟',
        ],
        location_id=8,
    )

    # ---------------------------------------------------------------- CONTACTS (8)
    add_faq(
        'contacts',
        'How can I contact my academic advisor?',
        'Contact your academic advisor through Microsoft Teams.',
        ['How do I message my advisor?', 'Where can I talk to my academic supervisor?', 'Contact the academic mentor'],
        'كيف أتواصل مع المرشد الأكاديمي؟',
        'تقدر تتواصل مع المرشد الأكاديمي بتاعك من خلال برنامج Microsoft Teams.',
        [
            'اتواصل مع المرشد الاكاديمي ازاي؟',
            'اكلم المرشد الاكاديمي فين؟',
            'ازاي ابعت للمرشد الاكاديمي بتاعي؟',
        ],
        contact_id=1,
    )
    add_faq(
        'contacts',
        'How do I know who my academic advisor is?',
        'Open the app and tap the blue arrow button in the middle of the bottom bar. The top card shows your academic advisor.',
        ['Who is my academic advisor?', "Where can I find my advisor's name?", 'How do I find the name of my academic mentor?'],
        'كيف أعرف من هو المرشد الأكاديمي الخاص بي؟',
        'افتح تطبيق الطالب واضغط على زرار السهم الأزرق الموجود في نص الشريط السفلي، وهتلاقي اسم المرشد الأكاديمي بتاعك ظاهر في أول كارت فوق.',
        [
            'اعرف مين المرشد الاكاديمي بتاعي ازاي؟',
            'مين هو المرشد الاكاديمي بتاعي؟',
            'فين اسم المرشد الاكاديمي في التطبيق؟',
        ],
        contact_id=1,
    )
    add_faq(
        'contacts',
        'How can I contact Student Affairs?',
        'Visit Student Affairs in person when you come to the college. It is on the second floor.',
        ['How do I reach the student affairs staff?', 'Can I talk to student affairs?', 'Student affairs contact'],
        'كيف أتواصل مع شؤون الطلاب؟',
        'للتواصل مع شؤون الطلاب، تقدر تتوجه للمكتب بنفسك لما تيجي الكلية؛ المكتب موجود في الدور الثاني.',
        [
            'اتواصل مع شؤون الطلبة ازاي؟',
            'اكلم شئون الطلاب ازاي؟',
            'في رقم او طريقة اتواصل بيها مع شؤون الطلاب؟',
        ],
        contact_id=2,
    )
    add_faq(
        'contacts',
        'Who do I contact if the SIS is not working?',
        "Post the problem in your faculty's WhatsApp or Telegram group. The dean of your faculty passes it to the technical support team.",
        ['SIS technical problem, who can help?', 'The student information system gives an error', 'How do I report a problem with the SIS website?'],
        'من أتواصل معه إذا كان نظام SIS لا يعمل؟',
        'لو نظام الـ SIS فيه مشكلة أو مش شغال، ابعت المشكلة في جروب الواتساب أو التليجرام الخاص بكليتك، وعميد الكلية بيوصلها لفريق الدعم الفني.',
        [
            'لو موقع SIS مش شغال اكلم مين؟',
            'الـ SIS بيطلع ايرور اعمل ايه؟',
            'عندي مشكلة تقنية في نظام SIS',
            'ابلغ عن عطل في SIS ازاي؟',
        ],
        contact_id=3,
    )
    add_faq(
        'contacts',
        'Who do I contact if the LMS is not working?',
        "Post the problem in your faculty's WhatsApp or Telegram group. The dean of your faculty passes it to the technical support team.",
        ['LMS technical problem, who can help?', 'The learning platform does not open for me', 'How do I report a problem on the LMS?'],
        'من أتواصل معه إذا كانت منصة LMS لا تعمل؟',
        'لو منصة الـ LMS فيها مشكلة أو مش بتفتح معاك، ابعت المشكلة في جروب الواتساب أو التليجرام الخاص بكليتك، وعميد الكلية بيوصلها لفريق الدعم الفني.',
        [
            'لو منصة LMS مش شغالة اكلم مين؟',
            'الـ LMS مش بيفتح معايا اعمل ايه؟',
            'عندي مشكلة في نظام LMS',
            'ابلغ عن عطل في LMS ازاي؟',
        ],
        contact_id=3,
    )
    add_faq(
        'contacts',
        'How can I reach the dean of my faculty?',
        "Through your faculty's WhatsApp or Telegram group.",
        ['How do I talk to the faculty dean?', 'Contact the dean', 'Who can I ask to reach the dean?'],
        'كيف أتواصل مع عميد الكلية؟',
        'تقدر توصل لعميد كليتك من خلال جروب الواتساب أو التليجرام الخاص بالكلية.',
        [
            'اوصل لعميد الكلية ازاي؟',
            'اتواصل مع العميد ازاي؟',
            'ازاي اكلم عميد الكلية؟',
        ],
        contact_id=3,
    )
    add_faq(
        'contacts',
        'Which group do I join for college announcements?',
        "Join your faculty's Telegram group and WhatsApp group. Announcements are posted there, including payment steps and appeal dates.",
        ['Where does the college post news?', 'How do I get the latest notices from the faculty?', 'College Telegram group'],
        'ما هي الجروبات الرسمية لمتابعة إعلانات الكلية؟',
        'انضم لجروب التليجرام وجروب الواتساب الخاصين بكليتك؛ كل الإعلانات والأخبار المهمة بتتنشر هناك، زي خطوات دفع المصروفات ومواعيد التظلمات.',
        [
            'فين بتنزل اعلانات واخبار الكلية؟',
            'جروب التليجرام والواتساب بتاع الكلية',
            'اعرف اخبار الكلية منين؟',
        ],
    )
    add_faq(
        'contacts',
        'Which doctors teach my courses?',
        'Tap the blue arrow button in the middle of the bottom bar. The page lists each doctor and the course they teach.',
        ['How can I see the names of my lecturers?', 'Where do I find my course doctors?', 'List of my teachers in the app'],
        'كيف أعرف أسماء الدكاترة الذين يدرسون موادي؟',
        'افتح تطبيق الطالب واضغط على زرار السهم الأزرق الموجود في نص الشريط السفلي، وهتلاقي صفحة فيها قائمة بكل دكتور والمادة اللي بيدرسها.',
        [
            'اعرف دكاترة موادي منين؟',
            'فين اسماء الدكاترة في التطبيق؟',
            'ازاي اعرف مين الدكاترة اللي بتدرسلي؟',
        ],
    )

    # ------------------------------------------------------------- PROCEDURES (10)
    add_faq(
        'procedures',
        'How do I log in to the student app?',
        'Sign in with your Microsoft university account: your student code followed by @lum.edu.eg (for example 12345678@lum.edu.eg), then your password.',
        [
            'What email do I use to sign in?',
            'What is my university email address?',
            'How do I sign in to the SIS and LMS?',
            'How do I log in to the LMS platform?',
            'How do I open or access LMS?',
        ],
        'كيف أسجل الدخول إلى تطبيق الطالب أو نظام LMS وSIS؟',
        'لتسجيل الدخول في تطبيق الطالب أو نظام LMS وSIS، استخدم حساب مايكروسوفت الجامعي الخاص بيك: كود الطالب وبعده @lum.edu.eg (مثال: 12345678@lum.edu.eg)، وبعدين اكتب كلمة المرور. (ولو واجهتك مشكلة تقنية في الدخول، تقدر تبلغ عنها في جروب الواتساب أو التليجرام الخاص بالكلية.)',
        [
            'إزاي أدخل على نظام LMS؟',
            'ازاي ادخل على السيستم؟',
            'مش عارف ادخل على السيستم',
            'اسجل دخول في تطبيق الطالب ازاي؟',
            'ايه الايميل الجامعي اللي بدخل بيه؟',
            'ازاي افتح نظام SIS و LMS؟',
        ],
    )
    add_faq(
        'procedures',
        'How do I change my password?',
        'Open the Personal Data tab in the app and use the Change Password section.',
        ['Where can I change my account password?', 'I want a new password for my account', 'Change password option location'],
        'كيف أغير كلمة المرور الخاصة بي؟',
        'افتح تبويب البيانات الشخصية (Personal Data) في تطبيق الطالب، واستخدم قسم تغيير كلمة المرور (Change Password).',
        [
            'إزاي أغير كلمة المرور؟',
            'إزاي أغير الباسورد؟',
            'عايز اغير الباسورد بتاع الحساب',
            'فين مكان تغيير كلمة السر في التطبيق؟',
        ],
    )
    add_faq(
        'procedures',
        'How do I register my courses?',
        'Register your courses on the SIS: Academic Affairs, then Register/Add/Drop Course.',
        [
            'Where do I add or drop a course?',
            'Steps to enroll in subjects this semester',
            'Course registration on the SIS',
            'How do I drop a subject?',
        ],
        'كيف أسجل المواد الدراسية؟',
        'تقدر تسجل أو تضيف أو تحذف المواد من على نظام الـ SIS: ادخل على Academic Affairs، وبعدها اختار Register/Add/Drop Course.',
        [
            'ازاي اسجل المواد؟',
            'عايز اضيف او احذف مادة',
            'تسجيل المواد على السيستم ازاي؟',
            'اسحب مادة او اسجل كورسات منين؟',
        ],
    )
    add_faq(
        'procedures',
        'Where can I see my grades?',
        'Your marks and results are on the SIS: Academic Affairs, then Semester Activity Results.',
        ['How do I check my exam results?', 'Where are my midterm marks?', 'See my semester activity marks'],
        'أين يمكنني رؤية درجاتي؟',
        'تقدر تشوف درجاتك ونتايج أعمال السنة على نظام الـ SIS: ادخل على Academic Affairs، وبعدها اختار Semester Activity Results.',
        [
            'إزاي أشوف درجاتي؟',
            'إزاي أجيب درجاتي؟',
            'فين النتيجة والدرجات؟',
            'اشوف درجات الميدترم واعمال السنة منين؟',
        ],
    )
    add_faq(
        'procedures',
        'How do I get my tuition payment receipt?',
        "The payment receipt is handled through the SIS. The steps are posted in your faculty's Telegram group.",
        ['Where can I get the fees receipt?', 'How do I pay the tuition fees and submit the receipt?', 'Tuition payment receipt steps'],
        'كيف أحصل على إيصال دفع المصروفات؟',
        'إيصال دفع المصروفات بيتم التعامل معاه من خلال نظام الـ SIS، والخطوات التفصيلية بتتنشر في جروب التليجرام الخاص بكليتك.',
        [
            'اجيب وصل دفع المصاريف منين؟',
            'ازاي ادفع المصروفات وارفع الايصال؟',
            'خطوات ايصال المصاريف ايه؟',
        ],
    )
    add_faq(
        'procedures',
        'How do I submit an appeal for my exam grade?',
        "Submit it on the SIS: Academic Affairs, then Appeals Request for Final or Appeals for mid-term. The dates are announced in your faculty's Telegram group.",
        ['Where do I register a grievance about my mark?', 'How can I request a re-check of my final exam?', 'Appeal request for the midterm'],
        'كيف أقدم تظلم على درجة الامتحان؟',
        'تقدر تقدم التظلم من خلال نظام الـ SIS: ادخل على Academic Affairs، وبعدها اختار Appeals Request for Final أو Appeals for mid-term. ومواعيد التقديم بتتعلن في جروب التليجرام الخاص بكليتك.',
        [
            'ازاي اعمل تظلم على الدرجات؟',
            'اقدم التماس على نتيجة الامتحان فين؟',
            'عايز اراجع درجة الفاينال او الميدترم',
        ],
    )
    add_faq(
        'procedures',
        'Where do I take my quizzes and midterm exams?',
        'Quizzes and midterm exams are taken on the LMS. Open My courses, choose the course, then open the quiz.',
        ['How do I enter an online quiz?', 'Where do I find my quiz on the LMS?', 'Midterm exam on the LMS'],
        'أين أؤدي الكويزات وامتحانات الميدترم؟',
        'الكويزات وامتحانات الميدترم بتتعمل على منصة الـ LMS: افتح My courses، اختار المادة، وبعدين افتح الكويز.',
        [
            'الكويزات والميدترم بتكون فين؟',
            'ادخل الكويز على LMS ازاي؟',
            'فين امتحانات الميدترم الاونلاين؟',
        ],
    )
    add_faq(
        'procedures',
        'Where can I find the course books and lectures?',
        'Books and lecture material are on the LMS, inside each course page under My courses.',
        [
            'Where do I download lecture slides?',
            'How do I open my course materials?',
            'Study materials location',
            'Where can I find recorded lectures and slides?',
        ],
        'أين أجد كتب المواد والمحاضرات؟',
        'الكتب ومحتوى المحاضرات بتلاقيها على منصة الـ LMS جوا صفحة كل مادة تحت My courses. (ولو بتدور على محاضرات مسجلة ومش ظاهرة جوا صفحة المادة، راجع دكتور المادة أو جروب الكلية.)',
        [
            'فين المحاضرات المسجلة؟',
            'فين الكتب والسلايدز بتاعة المواد؟',
            'انزل المحاضرات والماتيريال منين؟',
            'محتوى الكورسات والملفات على LMS فين؟',
        ],
    )
    add_faq(
        'procedures',
        'How do I see my class schedule?',
        "Open the Schedule tab in the app's bottom bar and pick a day. It shows each lecture's time, hall, building and doctor.",
        ['Where can I find my timetable?', "How do I check today's lectures?", 'Which lectures do I have on a given day?'],
        'كيف أعرف جدول المحاضرات؟',
        'افتح تبويب الجدول (Schedule) في الشريط السفلي لتطبيق الطالب واختار اليوم، وهيظهرلك معاد كل محاضرة والقاعة والمبنى واسم الدكتور. (تنبيه: المساعد مش مرتبط بحسابك الشخصي، فالمواعيد الدقيقة بتشوفها من التطبيق نفسه.)',
        [
            'إزاي أعرف جدول المحاضرات؟',
            'عندي محاضرة بكرة الساعة كام؟',
            'جدول المحاضرات فين في التطبيق؟',
            'اعرف مواعيد محاضراتي النهاردة ازاي؟',
        ],
    )
    add_faq(
        'procedures',
        'Where can I find my exam schedule?',
        'On the app home screen, tap the Exam Schedule tile.',
        ['When are my exams?', 'How do I see the exam timetable?', 'Exam dates location in the app'],
        'أين أجد جدول الامتحانات؟',
        'من الشاشة الرئيسية لتطبيق الطالب، اضغط على خانة جدول الامتحانات (Exam Schedule).',
        [
            'فين جدول الامتحانات؟',
            'امتحاناتي امتى؟',
            'اعرف مواعيد الامتحانات منين؟',
        ],
    )

    conn.commit()
    if verbose:
        print('FAQs, Arabic translations, and variants inserted')

        summary_min = {
            'courses': 6,
            'locations': 8,
            'contacts': 4,
            'faqs': 36,
            'question_variants': 108,
            'faq_translations': 36,
        }
        for table, expected_min in summary_min.items():
            count = conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
            status = 'OK' if count >= expected_min else f'MISSING {expected_min - count}'
            print(f'{table:18} {count:4} / {expected_min:3}   {status}')

        print('\nFAQs per category:')
        for category, n in conn.execute('SELECT category, COUNT(*) FROM faqs GROUP BY category').fetchall():
            print(f'  {category:12} {n:3}')

        thin = conn.execute('''
            SELECT f.faq_id, f.canonical_question, COUNT(v.variant_id)
            FROM faqs f LEFT JOIN question_variants v ON v.faq_id = f.faq_id
            GROUP BY f.faq_id HAVING COUNT(v.variant_id) < 3
        ''').fetchall()
        print('\nFAQs with fewer than 3 variants:', thin if thin else 'none')

    conn.close()
    return db_path


if __name__ == '__main__':
    build_database()
