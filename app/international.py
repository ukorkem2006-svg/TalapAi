"""Bilingual admissions guide for applicants studying in Kazakhstan."""
from flask import Blueprint, render_template, request

bp = Blueprint("international", __name__)

DESTINATIONS = (
    {
        "place": {"kk": "Ұлыбритания", "ru": "Великобритания"},
        "title": "University of Oxford",
        "note": {
            "kk": "Oxford Қазақстанның жалпы орта білім аттестатын бакалавриатқа түсу біліктілігі ретінде қабылдамайды. IB немесе A-level секілді баламаны және таңдаған бағдарламаңыздың пән талаптарын тексеріңіз. Өтінім UCAS арқылы беріледі.",
            "ru": "Oxford не принимает казахстанский аттестат о среднем образовании как квалификацию для поступления на бакалавриат. Проверьте подходящий вариант, например IB или A-level, и предметные требования курса. Заявку подают через UCAS.",
        },
        "sources": (
            ("Oxford · International qualifications", "https://www.ox.ac.uk/admissions/undergraduate/courses/admissions-requirements/international-qualifications"),
            ("UCAS · International applications", "https://www.ucas.com/international/international-students/support-for-international-students/tips-for-international-applications"),
        ),
    },
    {
        "place": {"kk": "Германия", "ru": "Германия"},
        "title": "uni-assist / DAAD",
        "note": {
            "kk": "Алдымен DAAD базасынан аттестатыңызға және бұрынғы оқуыңызға сәйкес түсу жолын тексеріңіз. Университет өтінімді тікелей, uni-assist арқылы немесе VPD алдын ала бағалауын қоса қабылдауы мүмкін. uni-assist-тің Қазақстанға арналған аударма талабын қараңыз.",
            "ru": "Сначала проверьте в базе DAAD маршрут для вашего аттестата и предыдущего образования. Университет может принимать заявки напрямую, через uni-assist или с предварительной оценкой VPD. Сверьте требования uni-assist к переводам из Казахстана.",
        },
        "sources": (
            ("uni-assist · Kazakhstan", "https://www.uni-assist.de/en/tools/info-country-by-country/details-country/country/kz/"),
            ("DAAD · Admission database", "https://www.daad.de/en/studying-in-germany/requirements/admission-database/"),
            ("uni-assist · VPD", "https://www.uni-assist.de/en/how-to-apply/plan-your-application/vpd/"),
        ),
    },
    {
        "place": {"kk": "АҚШ", "ru": "США"},
        "title": "MIT / Common App",
        "note": {
            "kk": "Көптеген ЖОО Common App арқылы қабылдайды, ал MIT-тің өз қабылдау порталы бар. Әр ЖОО бойынша мектеп жіберетін құжаттарды, тест саясатын, қосымша эсселер мен қаржылай көмекке өтінімді бөлек тексеріңіз.",
            "ru": "Многие вузы принимают заявки через Common App, у MIT свой портал. Для каждого вуза отдельно проверьте, что отправляет школа, какие тесты и эссе нужны и как подать заявку на финансовую помощь.",
        },
        "sources": (
            ("MIT · International applicants", "https://mitadmissions.org/apply/firstyear/international/"),
            ("MIT · Application portal", "https://apply.mitadmissions.org/portal/apply"),
            ("Common App · First-year applicants", "https://www.commonapp.org/apply/first-year-students/"),
        ),
    },
    {
        "place": {"kk": "Канада", "ru": "Канада"},
        "title": "University of British Columbia",
        "note": {
            "kk": "UBC талаптар бетінен мектеп бағдарламасына және таңдаған дәрежеңізге сәйкес пәндерді, ағылшын тілі талабын және кампусты тексеріңіз. International Scholars бетінде стипендияның өз шарттары берілген.",
            "ru": "На странице UBC проверьте требования к вашей школьной программе, профильным предметам, языку и выбранному кампусу. У программы International Scholars отдельные условия.",
        },
        "sources": (
            ("UBC · International high schools", "https://you.ubc.ca/applying-ubc/requirements/international-high-schools/"),
            ("UBC · International Scholars", "https://you.ubc.ca/financial-planning/scholarships-awards-international-students/international-scholars/"),
        ),
    },
    {
        "place": {"kk": "Жапония", "ru": "Япония"},
        "title": "Ritsumeikan Asia Pacific University",
        "note": {
            "kk": "APU-де бакалавриатқа өтінім берерде біліміңіздің сәйкестігін және оқыту тілінің талабын тексеріңіз. Егер біліміңіз бойынша күмән болса, APU-дің Education History Confirmation Request нысаны арқылы нақтылауға болады.",
            "ru": "Перед подачей в APU уточните, соответствует ли ваше образование квалификационным требованиям и чем подтвердить язык обучения. Если по аттестату есть сомнения, воспользуйтесь формой APU для проверки образовательной истории.",
        },
        "sources": (
            ("APU · Application eligibility", "https://apu-admissions.jp/en/#ug-eligibility"),
            ("APU · Undergraduate costs and scholarships", "https://apu-admissions.jp/en/costs/#undergraduate"),
        ),
    },
)

FUNDING = (
    {
        "title": "Türkiye Scholarships",
        "note": {
            "kk": "Бакалавриатқа да ұсынылады. Қамтылатын шығындарды, тілдік дайындықты және әр бағдарламаның құжат талабын тексеріңіз.",
            "ru": "Доступна и для бакалавриата. Сверьте покрываемые расходы, условия языковой подготовки и документы по конкретной программе.",
        },
        "source": ("Türkiye Scholarships · Full-time programs", "https://www.turkiyeburslari.gov.tr/fulltimeprograms"),
    },
    {
        "title": "Stipendium Hungaricum",
        "note": {
            "kk": "Қазақстанда бакалавриат пен басқа деңгейлер бойынша бағыттар бар. Венгрия порталына қоса, қазақстандық жіберуші тараптың талаптары мен мерзімін тексеріңіз.",
            "ru": "Для Казахстана доступны варианты бакалавриата и других уровней. Сверьте требования и сроки венгерского портала и казахстанской направляющей стороны.",
        },
        "source": ("Stipendium Hungaricum · Sending partners", "https://stipendiumhungaricum.hu/partners/"),
    },
    {
        "title": "MEXT",
        "note": {
            "kk": "Бакалавриат үшін елшілік ұсынымы бағытын қараңыз. Азаматтығыңызға сәйкес Жапония елшілігінен конкурс, құжаттар және іріктеу туралы ақпарат алыңыз.",
            "ru": "Для бакалавриата изучите путь через рекомендацию посольства. О конкурсе, документах и отборе узнавайте в посольстве Японии в стране гражданства.",
        },
        "source": ("Study in Japan · MEXT scholarships", "https://www.studyinjapan.go.jp/en/planning/scholarships/mext-scholarships/"),
    },
    {
        "title": "Erasmus Mundus Joint Masters",
        "note": {
            "kk": "Бакалавр дипломы бар немесе бағдарламаның шартына сай оны оқу басталарға дейін алатын үміткерлерге арналған бірлескен магистратура. Өтінімді таңдалған бағдарламаның ұйымдастырушыларына беріңіз.",
            "ru": "Совместные магистратуры для выпускников бакалавриата и тех, кто получит диплом до начала занятий согласно условиям программы. Заявку подают организаторам выбранной магистратуры.",
        },
        "source": ("Erasmus+ · Joint Masters", "https://erasmus-plus.ec.europa.eu/opportunities/individuals/students/erasmus-mundus-joint-masters"),
    },
    {
        "title": "«Болашақ»",
        "note": {
            "kk": "Бакалавриатқа арнайы конкурс бекітілген тізімдегі халықаралық пән олимпиадалары мен ғылыми жоба конкурстарының жеңімпаздары мен жүлдегерлеріне арналған. Магистратура, докторантура, резидентура және тағылымдаманың шарттары бөлек.",
            "ru": "Для бакалавриата действует специальный конкурс для победителей и призёров международных предметных олимпиад и конкурсов научных проектов из утверждённого перечня. Для магистратуры, докторантуры, резидентуры и стажировок действуют отдельные условия.",
        },
        "source": ("gov.kz · «Болашақ»", "https://www.gov.kz/situations/8/39"),
    },
)


@bp.get("/guides/study-abroad")
def guide():
    language = "ru" if request.args.get("lang") == "ru" else "kk"
    return render_template(
        "international.html", language=language, destinations=DESTINATIONS, funding=FUNDING,
    )
