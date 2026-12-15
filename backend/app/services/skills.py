"""Bilingual (Turkish / English) skill taxonomy and skill extraction.

Each skill has a canonical id, display names in both languages, a category, and aliases.
Aliases are written in folded form (see text_utils.fold). An alias ending in '*' may be
followed by Turkish suffixes, e.g. 'veritabani*' also matches 'veritabanlari'.
"""
import re
from dataclasses import dataclass, field

from .text_utils import fold


@dataclass(frozen=True)
class Skill:
    id: str
    en: str
    tr: str
    category: str
    aliases: tuple[str, ...]
    resource_en: str = ""
    resource_tr: str = ""
    related: tuple[str, ...] = field(default_factory=tuple)

    def name(self, lang: str) -> str:
        return self.tr if lang == "tr" else self.en

    def resource(self, lang: str) -> str:
        return self.resource_tr if lang == "tr" else self.resource_en


CATEGORY_NAMES = {
    "language": {"en": "Programming languages", "tr": "Programlama dilleri"},
    "web": {"en": "Web & frontend", "tr": "Web & frontend"},
    "backend": {"en": "Backend & APIs", "tr": "Backend & API"},
    "data": {"en": "Data & AI", "tr": "Veri & yapay zekâ"},
    "database": {"en": "Databases", "tr": "Veritabanları"},
    "devops": {"en": "DevOps & cloud", "tr": "DevOps & bulut"},
    "mobile": {"en": "Mobile", "tr": "Mobil"},
    "tools": {"en": "Tools & practices", "tr": "Araçlar & pratikler"},
    "cs": {"en": "CS fundamentals", "tr": "Bilgisayar bilimi temelleri"},
    "soft": {"en": "Soft skills", "tr": "Kişisel beceriler"},
    "lang": {"en": "Spoken languages", "tr": "Yabancı diller"},
}


def _s(id, en, tr, cat, aliases, res_en="", res_tr="", related=()):
    return Skill(id, en, tr, cat, tuple(aliases), res_en, res_tr, tuple(related))


SKILLS: list[Skill] = [
    # Programming languages
    _s("python", "Python", "Python", "language", ["python"],
       "Python official tutorial + small automation/data projects", "Python resmi dokümantasyonu + küçük otomasyon/veri projeleri"),
    _s("java", "Java", "Java", "language", ["java"],
       "Java fundamentals (OOP, collections) and a Spring Boot mini project", "Java temelleri (OOP, koleksiyonlar) ve Spring Boot mini projesi"),
    _s("javascript", "JavaScript", "JavaScript", "language", ["javascript", "js", "es6", "ecmascript"],
       "javascript.info and building a small interactive web app", "javascript.info ve küçük etkileşimli bir web uygulaması"),
    _s("typescript", "TypeScript", "TypeScript", "language", ["typescript", "ts"],
       "TypeScript Handbook; migrate a JS project to TS", "TypeScript Handbook; bir JS projesini TS'e taşıyın", ("javascript",)),
    _s("csharp", "C#", "C#", "language", ["c#", "csharp", "c sharp"],
       "Microsoft Learn C# path", "Microsoft Learn C# öğrenme yolu"),
    _s("cpp", "C++", "C++", "language", ["c++", "cpp", "c/c++"],
       "learncpp.com and algorithm practice in C++", "learncpp.com ve C++ ile algoritma pratiği"),
    _s("c", "C", "C", "language", ["c programming", "c dili", "c/c++", "ansi c"],
       "K&R 'The C Programming Language' exercises", "K&R 'The C Programming Language' alıştırmaları"),
    _s("go", "Go", "Go", "language", ["go", "golang", "go language", "go dili"],
       "A Tour of Go and a small REST service", "A Tour of Go ve küçük bir REST servisi"),
    _s("kotlin", "Kotlin", "Kotlin", "language", ["kotlin"],
       "Kotlin docs + an Android sample app", "Kotlin dokümantasyonu + örnek Android uygulaması"),
    _s("swift", "Swift", "Swift", "language", ["swift", "swiftui"],
       "Apple's Swift tutorials", "Apple Swift eğitimleri"),
    _s("php", "PHP", "PHP", "language", ["php"],
       "PHP The Right Way + a Laravel tutorial", "PHP The Right Way + Laravel eğitimi"),
    _s("rust", "Rust", "Rust", "language", ["rust"], "The Rust Book", "The Rust Book"),
    _s("r", "R", "R", "language", ["r", "r programming", "r dili", "rstudio"], "R for Data Science (free online)", "R for Data Science (ücretsiz çevrimiçi)"),
    _s("matlab", "MATLAB", "MATLAB", "language", ["matlab"], "MATLAB Onramp", "MATLAB Onramp"),
    _s("dart", "Dart", "Dart", "language", ["dart"], "dart.dev tour", "dart.dev turu"),

    # Web / frontend
    _s("html_css", "HTML & CSS", "HTML & CSS", "web", ["html", "html5", "css", "css3"],
       "MDN Learn Web Development", "MDN Learn Web Development"),
    _s("react", "React", "React", "web", ["react", "react.js", "reactjs"],
       "react.dev 'Learn' section; build a dashboard SPA", "react.dev 'Learn' bölümü; bir dashboard SPA geliştirin", ("javascript",)),
    _s("angular", "Angular", "Angular", "web", ["angular", "angularjs"], "angular.dev tutorials", "angular.dev eğitimleri"),
    _s("vue", "Vue.js", "Vue.js", "web", ["vue", "vue.js", "vuejs", "nuxt"], "vuejs.org guide", "vuejs.org rehberi"),
    _s("nextjs", "Next.js", "Next.js", "web", ["next.js", "nextjs"], "Next.js Learn course", "Next.js Learn kursu", ("react",)),
    _s("tailwind", "Tailwind CSS", "Tailwind CSS", "web", ["tailwind", "tailwindcss"], "Tailwind docs", "Tailwind dokümantasyonu"),
    _s("ui_ux", "UI/UX design", "UI/UX tasarımı", "web", ["ui/ux", "ux", "ui design", "user experience", "kullanici deneyimi", "figma"],
       "Google UX Design certificate; Figma prototypes", "Google UX Design sertifikası; Figma prototipleri"),

    # Backend
    _s("nodejs", "Node.js", "Node.js", "backend", ["node.js", "nodejs", "node", "express", "express.js", "nestjs"],
       "Node.js docs + an Express REST API", "Node.js dokümantasyonu + Express ile REST API", ("javascript",)),
    _s("django", "Django", "Django", "backend", ["django"], "Django official tutorial", "Django resmi eğitimi", ("python",)),
    _s("flask", "Flask", "Flask", "backend", ["flask"], "Flask tutorial", "Flask eğitimi", ("python",)),
    _s("fastapi", "FastAPI", "FastAPI", "backend", ["fastapi"], "FastAPI tutorial", "FastAPI eğitimi", ("python",)),
    _s("spring", "Spring Boot", "Spring Boot", "backend", ["spring", "spring boot", "springboot"],
       "spring.io guides", "spring.io rehberleri", ("java",)),
    _s("dotnet", ".NET", ".NET", "backend", [".net", "dotnet", "asp.net", ".net core"], "Microsoft Learn .NET", "Microsoft Learn .NET", ("csharp",)),
    _s("rest_api", "REST APIs", "REST API", "backend", ["rest", "restful", "rest api", "web api", "web servis*", "api tasarim*", "api development"],
       "Design and document a REST API with OpenAPI", "OpenAPI ile bir REST API tasarlayıp dokümante edin"),
    _s("graphql", "GraphQL", "GraphQL", "backend", ["graphql"], "graphql.org/learn", "graphql.org/learn"),
    _s("microservices", "Microservices", "Mikroservisler", "backend", ["microservice*", "mikroservis*"],
       "Split a monolith demo into two services with Docker Compose", "Bir monolit demoyu Docker Compose ile iki servise ayırın"),

    # Data & AI
    _s("machine_learning", "Machine learning", "Makine öğrenmesi", "data",
       ["machine learning", "ml", "makine ogrenme*", "makine ogrenim*"],
       "Andrew Ng's Machine Learning Specialization + a Kaggle project", "Andrew Ng Machine Learning Specialization + bir Kaggle projesi", ("python",)),
    _s("deep_learning", "Deep learning", "Derin öğrenme", "data", ["deep learning", "derin ogrenme*", "neural network*", "yapay sinir ag*", "cnn", "rnn", "transformer*"],
       "fast.ai Practical Deep Learning", "fast.ai Practical Deep Learning", ("machine_learning",)),
    _s("nlp", "Natural language processing", "Doğal dil işleme", "data", ["nlp", "natural language processing", "dogal dil isleme"],
       "Hugging Face NLP course", "Hugging Face NLP kursu", ("machine_learning",)),
    _s("computer_vision", "Computer vision", "Bilgisayarlı görü", "data", ["computer vision", "bilgisayarli goru", "goruntu isleme", "image processing", "opencv"],
       "OpenCV tutorials + an image classification project", "OpenCV eğitimleri + bir görüntü sınıflandırma projesi"),
    _s("llm", "LLMs & generative AI", "LLM & üretken yapay zekâ", "data", ["llm*", "large language model*", "generative ai", "uretken yapay zeka", "prompt engineering", "rag", "langchain"],
       "Build a small RAG app using an LLM API", "Bir LLM API'si ile küçük bir RAG uygulaması geliştirin"),
    _s("tensorflow", "TensorFlow / Keras", "TensorFlow / Keras", "data", ["tensorflow", "keras"], "TensorFlow tutorials", "TensorFlow eğitimleri", ("deep_learning",)),
    _s("pytorch", "PyTorch", "PyTorch", "data", ["pytorch", "torch"], "PyTorch 'Learn the Basics'", "PyTorch 'Learn the Basics'", ("deep_learning",)),
    _s("scikit_learn", "scikit-learn", "scikit-learn", "data", ["scikit-learn", "sklearn", "scikit learn"], "scikit-learn user guide", "scikit-learn kullanım kılavuzu", ("machine_learning",)),
    _s("pandas", "pandas / NumPy", "pandas / NumPy", "data", ["pandas", "numpy"], "Kaggle Pandas micro-course", "Kaggle Pandas mini kursu", ("python",)),
    _s("data_analysis", "Data analysis", "Veri analizi", "data", ["data analysis", "data analytics", "veri analiz*", "veri bilim*", "data science", "istatistik*", "statistics"],
       "Analyse a public dataset and publish a notebook", "Açık bir veri setini analiz edip notebook olarak yayınlayın"),
    _s("data_viz", "Data visualization", "Veri görselleştirme", "data", ["data visualization", "veri gorsellestirme", "power bi", "tableau", "matplotlib", "seaborn"],
       "Build a Power BI / Tableau dashboard", "Power BI / Tableau ile bir dashboard hazırlayın"),
    _s("big_data", "Big data", "Büyük veri", "data", ["big data", "buyuk veri", "spark", "pyspark", "hadoop", "kafka"],
       "Databricks Community Edition + Spark basics", "Databricks Community Edition + Spark temelleri"),

    # Databases
    _s("sql", "SQL", "SQL", "database", ["sql", "t-sql", "pl/sql", "iliskisel veritabani*", "relational database*"],
       "SQLBolt / Mode SQL tutorial", "SQLBolt / Mode SQL eğitimi"),
    _s("postgresql", "PostgreSQL", "PostgreSQL", "database", ["postgresql", "postgres"], "PostgreSQL tutorial", "PostgreSQL eğitimi", ("sql",)),
    _s("mysql", "MySQL", "MySQL", "database", ["mysql", "mariadb"], "MySQL tutorial", "MySQL eğitimi", ("sql",)),
    _s("mssql", "SQL Server", "SQL Server", "database", ["sql server", "mssql", "ms sql"], "Microsoft Learn SQL Server", "Microsoft Learn SQL Server", ("sql",)),
    _s("mongodb", "MongoDB", "MongoDB", "database", ["mongodb", "mongo", "nosql"], "MongoDB University basics", "MongoDB University temel kurs"),
    _s("redis", "Redis", "Redis", "database", ["redis"], "Redis University", "Redis University"),
    _s("database_design", "Database design", "Veritabanı tasarımı", "database", ["database design", "veritabani tasarim*", "data modeling", "veri modelleme", "normalization", "er diagram*", "veritabani*", "database*"],
       "Model a real system with an ER diagram and normalise it", "Gerçek bir sistemi ER diyagramı ile modelleyip normalize edin"),

    # DevOps & cloud
    _s("git", "Git & GitHub", "Git & GitHub", "devops", ["git", "github", "gitlab", "bitbucket", "version control", "versiyon kontrol*", "surum kontrol*"],
       "Pro Git book; keep all projects on GitHub with clear READMEs", "Pro Git kitabı; tüm projeleri açıklayıcı README ile GitHub'da tutun"),
    _s("docker", "Docker", "Docker", "devops", ["docker", "container*", "konteyner*", "docker compose"], "Docker Getting Started", "Docker Getting Started"),
    _s("kubernetes", "Kubernetes", "Kubernetes", "devops", ["kubernetes", "k8s", "helm"], "Kubernetes basics interactive tutorial", "Kubernetes temel etkileşimli eğitimi", ("docker",)),
    _s("ci_cd", "CI/CD", "CI/CD", "devops", ["ci/cd", "ci cd", "continuous integration", "github actions", "jenkins", "gitlab ci", "surekli entegrasyon"],
       "Add a GitHub Actions test pipeline to a project", "Bir projeye GitHub Actions test pipeline'ı ekleyin", ("git",)),
    _s("aws", "AWS", "AWS", "devops", ["aws", "amazon web services", "ec2", "s3", "lambda"], "AWS Cloud Practitioner Essentials", "AWS Cloud Practitioner Essentials"),
    _s("azure", "Azure", "Azure", "devops", ["azure"], "Microsoft AZ-900 learning path", "Microsoft AZ-900 öğrenme yolu"),
    _s("gcp", "Google Cloud", "Google Cloud", "devops", ["gcp", "google cloud", "firebase"], "Google Cloud Skills Boost", "Google Cloud Skills Boost"),
    _s("linux", "Linux", "Linux", "devops", ["linux", "ubuntu", "bash", "shell script*", "unix"], "Linux Journey", "Linux Journey"),
    _s("cloud", "Cloud computing", "Bulut bilişim", "devops", ["cloud", "bulut*", "cloud computing"], "A cloud fundamentals certificate (AWS/Azure/GCP)", "Bir bulut temelleri sertifikası (AWS/Azure/GCP)"),

    # Mobile
    _s("android", "Android development", "Android geliştirme", "mobile", ["android"], "Android Basics with Compose", "Android Basics with Compose"),
    _s("ios", "iOS development", "iOS geliştirme", "mobile", ["ios", "xcode"], "Apple Develop in Swift", "Apple Develop in Swift"),
    _s("flutter", "Flutter", "Flutter", "mobile", ["flutter"], "Flutter codelabs", "Flutter codelab'leri", ("dart",)),
    _s("react_native", "React Native", "React Native", "mobile", ["react native", "react-native", "expo"], "React Native docs", "React Native dokümantasyonu", ("react",)),

    # Tools & practices
    _s("testing", "Software testing", "Yazılım testi", "tools", ["unit test*", "birim test*", "testing", "test automation", "test otomasyon*", "pytest", "junit", "jest", "selenium", "tdd", "yazilim test*"],
       "Write unit tests for an existing project (pytest/JUnit/Jest)", "Mevcut bir projeye birim testleri yazın (pytest/JUnit/Jest)"),
    _s("agile", "Agile / Scrum", "Agile / Scrum", "tools", ["agile", "scrum", "kanban", "cevik", "jira", "sprint*"],
       "Scrum Guide + run a personal project in sprints on Jira/Trello", "Scrum Guide + kişisel projeyi Jira/Trello'da sprintlerle yönetin"),
    _s("oop", "Object-oriented programming", "Nesne yönelimli programlama", "cs", ["oop", "object oriented", "object-oriented", "nesne yonelimli", "nesneye dayali"],
       "Refactor a project using SOLID principles", "Bir projeyi SOLID prensipleriyle yeniden düzenleyin"),
    _s("design_patterns", "Design patterns", "Tasarım desenleri", "cs", ["design pattern*", "tasarim desen*", "tasarim kalip*", "solid principles", "solid prensip*", "clean code", "temiz kod"],
       "refactoring.guru design patterns", "refactoring.guru tasarım desenleri", ("oop",)),
    _s("algorithms", "Data structures & algorithms", "Veri yapıları & algoritmalar", "cs", ["algorithm*", "algoritma*", "data structure*", "veri yapi*", "leetcode", "hackerrank"],
       "NeetCode 150 / LeetCode practice", "NeetCode 150 / LeetCode pratiği"),
    _s("networking", "Computer networks", "Bilgisayar ağları", "cs", ["networking", "computer network*", "bilgisayar ag*", "tcp/ip", "network*"],
       "Cisco Networking Basics", "Cisco Networking Basics"),
    _s("security", "Cybersecurity", "Siber güvenlik", "cs", ["cyber security", "cybersecurity", "siber guvenlik", "information security", "bilgi guvenligi", "owasp", "penetration test*", "sizma test*"],
       "TryHackMe beginner path + OWASP Top 10", "TryHackMe başlangıç yolu + OWASP Top 10"),
    _s("embedded", "Embedded systems", "Gömülü sistemler", "cs", ["embedded", "gomulu sistem*", "arduino", "raspberry pi", "stm32", "microcontroller*", "mikrodenetleyici*", "iot"],
       "Arduino/ESP32 sensor project", "Arduino/ESP32 sensör projesi"),

    # Soft skills
    _s("communication", "Communication", "İletişim", "soft", ["communication", "iletisim*", "presentation", "sunum"],
       "Present a project at a club/meetup; write clear READMEs", "Bir kulüp/etkinlikte proje sunumu yapın; açık README'ler yazın"),
    _s("teamwork", "Teamwork", "Takım çalışması", "soft", ["teamwork", "team player", "takim calisma*", "ekip calisma*", "collaboration", "is birligi"],
       "Join a team hackathon or open-source project", "Bir takım hackathonuna veya açık kaynak projeye katılın"),
    _s("problem_solving", "Problem solving", "Problem çözme", "soft", ["problem solving", "problem-solving", "problem cozme", "analytical thinking", "analitik dusun*"],
       "Regular algorithm/case practice", "Düzenli algoritma/vaka pratiği"),
    _s("leadership", "Leadership", "Liderlik", "soft", ["leadership", "liderlik", "team lead*", "takim lider*"],
       "Take a lead role in a student club or project", "Bir öğrenci kulübünde veya projede liderlik rolü üstlenin"),
    _s("english", "English", "İngilizce", "lang", ["english", "ingilizce", "toefl", "ielts", "yds", "yokdil"],
       "Daily technical reading + a speaking club; consider TOEFL/IELTS", "Günlük teknik okuma + konuşma kulübü; TOEFL/IELTS düşünün"),
    _s("german", "German", "Almanca", "lang", ["german", "almanca", "deutsch"], "Goethe-Institut courses", "Goethe-Institut kursları"),
]

SKILL_BY_ID = {s.id: s for s in SKILLS}

# Aliases that are common English/Turkish words and need extra context to count.
_AMBIGUOUS = {"go", "r", "node", "rest", "cloud", "bulut*", "ml", "ts", "js", "rag", "swift", "rust", "network*",
              "sprint*", "database*", "veritabani*", "container*", "testing", "ux", "lambda", "s3"}


def _alias_pattern(alias: str) -> str:
    stem = alias.rstrip("*")
    body = re.escape(stem).replace(r"\ ", r"[\s\-]+")
    if alias.endswith("*"):
        tail = r"[a-z]{0,6}"
    elif len(stem) >= 3 and stem[-1].isalpha():
        tail = "s?"  # English plural: "REST APIs", "microservices"
    else:
        tail = ""
    # Treat letters, digits, '+' and '#' as word characters so 'c++' and 'java' stay distinct
    # from 'c' and 'javascript'. An apostrophe ends a word, so "Python'da" still matches.
    return rf"(?<![a-z0-9+#]){body}{tail}(?![a-z0-9+#])"


_PATTERNS: list[tuple[Skill, re.Pattern]] = []
for _skill in SKILLS:
    strong = [a for a in _skill.aliases if a not in _AMBIGUOUS]
    if strong:
        _PATTERNS.append((_skill, re.compile("|".join(_alias_pattern(a) for a in strong))))

# Ambiguous aliases only count when they appear next to a list separator, e.g. "Python, Go, Rust".
_AMBIGUOUS_PATTERNS: list[tuple[Skill, re.Pattern]] = []
for _skill in SKILLS:
    weak = [a for a in _skill.aliases if a in _AMBIGUOUS]
    if weak:
        alt = "|".join(_alias_pattern(a) for a in weak)
        _AMBIGUOUS_PATTERNS.append((_skill, re.compile(rf"(?:^|[,;/|:(]\s*)(?:{alt})\s*(?=$|[,;/|)])")))


# Links and e-mail addresses are not skill claims: "github.com/ayse" must not count as Git.
_LINK_RE = re.compile(r"https?://\S+|www\.\S+|[\w.+-]+@[\w-]+\.[\w.-]+|\b[\w-]+(?:\.[\w-]+)+/\S*")


def find_skills(text: str) -> dict[str, int]:
    """Return {skill_id: occurrence_count} for the skills mentioned in ``text``."""
    folded = _LINK_RE.sub(" ", fold(text))
    found: dict[str, int] = {}
    for skill, pattern in _PATTERNS:
        n = len(pattern.findall(folded))
        if n:
            found[skill.id] = found.get(skill.id, 0) + n
    for line in folded.split("\n"):
        for skill, pattern in _AMBIGUOUS_PATTERNS:
            n = len(pattern.findall(line))
            if n:
                found[skill.id] = found.get(skill.id, 0) + n
    return found


def skill_dict(skill_id: str, lang: str) -> dict:
    s = SKILL_BY_ID[skill_id]
    return {
        "id": s.id,
        "name": s.name(lang),
        "category": s.category,
        "category_name": CATEGORY_NAMES[s.category][lang],
    }
