import { createContext, useCallback, useContext, useEffect, useState } from "react";

const dict = {
  tr: {
    tagline: "Üniversite öğrencileri için yapay zekâ destekli kariyer gelişim platformu",
    heroTitle: "CV'niz hedef pozisyona ne kadar uygun?",
    heroText:
      "CV'nizi yükleyin, ilanı yapıştırın. KariyerLens becerilerinizi çıkarır, ilanla karşılaştırır, açıklanabilir bir uyum puanı verir ve size özel bir gelişim yol haritası hazırlar.",
    feat1: "CV analizi", feat1d: "Eğitim, deneyim, proje ve teknik becerileri otomatik çıkarır.",
    feat2: "Açıklanabilir puan", feat2d: "Puanın her bileşenini ve nedenini görürsünüz.",
    feat3: "Beceri açığı", feat3d: "Eksik ve yeterince kanıtlanmamış becerileri belirler.",
    feat4: "Yol haritası", feat4d: "Hafta hafta uygulanabilir bir gelişim planı sunar.",
    login: "Giriş yap", register: "Kayıt ol", logout: "Çıkış",
    email: "E-posta", password: "Şifre", fullName: "Ad soyad",
    noAccount: "Hesabınız yok mu?", haveAccount: "Zaten hesabınız var mı?",
    passwordHint: "En az 8 karakter",
    dashboard: "Panel", newAnalysis: "Yeni analiz", library: "CV & ilanlar",
    welcome: "Merhaba, {name}",
    statAnalyses: "Analiz", statAvg: "Ortalama puan", statBest: "En iyi eşleşme", statCvs: "CV",
    recentAnalyses: "Son analizler", noAnalyses: "Henüz analiz yok. İlk analizinizi başlatın!",
    startFirst: "Analize başla",
    myCvs: "CV'lerim", myJobs: "Kayıtlı ilanlar", noCvs: "Henüz CV yüklenmedi.", noJobs: "Henüz ilan eklenmedi.",
    delete: "Sil", confirmDelete: "Silmek istediğinize emin misiniz? Bağlı analizler de silinir.",
    step1: "CV", step2: "İş ilanı", step3: "Analiz",
    chooseCv: "Kayıtlı bir CV seçin veya yeni yükleyin",
    uploadCv: "CV yükle", dropHere: "PDF, DOCX veya TXT dosyanızı buraya sürükleyin ya da tıklayın",
    uploading: "Yükleniyor…", maxSize: "En fazla 5 MB",
    chooseJob: "Kayıtlı bir ilan seçin veya yenisini ekleyin",
    newJob: "Yeni ilan", jobTitle: "Pozisyon adı", company: "Şirket (isteğe bağlı)",
    jobText: "İlan metni", jobTextPh: "İlanın tamamını buraya yapıştırın (gereksinimler, tercih sebepleri…)",
    saveJob: "İlanı kaydet", saving: "Kaydediliyor…",
    outputLanguage: "Sonuç dili", useLlm: "Yapay zekâ ile kişiselleştirilmiş öneriler (yapılandırıldıysa)",
    runAnalysis: "Analizi başlat", analyzing: "Analiz ediliyor…", back: "Geri", next: "İleri",
    selected: "Seçildi", detected: "Algılanan dil", skillsFound: "{n} beceri",
    score: "Uyum puanı", scoreDisclaimer:
      "Bu puan CV'nizin ilandaki gereksinimlerle uyumunu gösterir; işe alınma olasılığı değildir.",
    level_strong: "Güçlü uyum", level_good: "İyi uyum", level_partial: "Kısmi uyum", level_low: "Düşük uyum",
    breakdown: "Puan dağılımı", points: "puan",
    skillsTitle: "Beceri karşılaştırması",
    matched: "Eşleşen", weak: "Kanıtı zayıf", missing: "Eksik", extra: "İlanda olmayan diğer becerileriniz",
    required: "zorunlu", preferred: "tercih",
    ev_demonstrated: "proje/deneyimde", ev_supported: "destekleyici kanıt", ev_listed: "sadece listede",
    ev_mentioned: "bahsedilmiş", ev_related: "ilgili beceriden",
    recommendations: "Öneriler", roadmap: "Gelişim yol haritası", summary: "Genel değerlendirme",
    prio_high: "Yüksek", prio_medium: "Orta", prio_low: "Düşük",
    type_skill: "Beceri", type_cv: "CV",
    source_llm: "Yapay zekâ ile kişiselleştirildi", source_rules: "Kural tabanlı öneriler",
    cvProfile: "CV profili", experience: "Deneyim", months: "{n} ay", education: "Eğitim", sections: "Bölümler",
    print: "Yazdır / PDF", reanalyze: "Yeni analiz",
    deg_bachelor: "Lisans", deg_master: "Yüksek lisans", deg_phd: "Doktora", deg_associate: "Ön lisans",
    error: "Bir hata oluştu", email_taken: "Bu e-posta zaten kayıtlı.", invalid_credentials: "E-posta veya şifre hatalı.",
    file_too_large: "Dosya 5 MB'tan büyük.",
    langTr: "Türkçe", langEn: "English",
    viewDetails: "Görüntüle",
    sec_summary: "Özet", sec_education: "Eğitim", sec_experience: "Deneyim", sec_projects: "Projeler",
    sec_skills: "Beceriler", sec_certificates: "Sertifikalar", sec_languages: "Diller", sec_activities: "Aktiviteler",
    sec_references: "Referanslar",
    footer: "KariyerLens — Üsküdar Üniversitesi Yazılım Mühendisliği, Startup Projects in Engineering 2026–2027",
  },
  en: {
    tagline: "An AI-powered career development platform for university students",
    heroTitle: "How well does your CV fit the role you want?",
    heroText:
      "Upload your CV and paste a job posting. KariyerLens extracts your skills, compares them with the requirements, gives you an explainable compatibility score and builds a personal development roadmap.",
    feat1: "CV analysis", feat1d: "Extracts education, experience, projects and technical skills.",
    feat2: "Explainable score", feat2d: "See every component of the score and why.",
    feat3: "Skill gaps", feat3d: "Finds missing and insufficiently demonstrated skills.",
    feat4: "Roadmap", feat4d: "A practical week-by-week development plan.",
    login: "Log in", register: "Sign up", logout: "Log out",
    email: "Email", password: "Password", fullName: "Full name",
    noAccount: "No account yet?", haveAccount: "Already have an account?",
    passwordHint: "At least 8 characters",
    dashboard: "Dashboard", newAnalysis: "New analysis", library: "CVs & postings",
    welcome: "Hi, {name}",
    statAnalyses: "Analyses", statAvg: "Average score", statBest: "Best match", statCvs: "CVs",
    recentAnalyses: "Recent analyses", noAnalyses: "No analyses yet. Start your first one!",
    startFirst: "Start analysing",
    myCvs: "My CVs", myJobs: "Saved postings", noCvs: "No CVs uploaded yet.", noJobs: "No postings saved yet.",
    delete: "Delete", confirmDelete: "Are you sure? Related analyses will be deleted too.",
    step1: "CV", step2: "Job posting", step3: "Analyse",
    chooseCv: "Pick a saved CV or upload a new one",
    uploadCv: "Upload CV", dropHere: "Drag your PDF, DOCX or TXT file here, or click to browse",
    uploading: "Uploading…", maxSize: "Max 5 MB",
    chooseJob: "Pick a saved posting or add a new one",
    newJob: "New posting", jobTitle: "Position title", company: "Company (optional)",
    jobText: "Posting text", jobTextPh: "Paste the full posting here (requirements, nice-to-haves…)",
    saveJob: "Save posting", saving: "Saving…",
    outputLanguage: "Result language", useLlm: "AI-personalised recommendations (when configured)",
    runAnalysis: "Run analysis", analyzing: "Analysing…", back: "Back", next: "Next",
    selected: "Selected", detected: "Detected language", skillsFound: "{n} skills",
    score: "Compatibility score", scoreDisclaimer:
      "This score shows how well your CV aligns with the stated requirements; it is not a probability of being hired.",
    level_strong: "Strong fit", level_good: "Good fit", level_partial: "Partial fit", level_low: "Low fit",
    breakdown: "Score breakdown", points: "pts",
    skillsTitle: "Skill comparison",
    matched: "Matched", weak: "Weak evidence", missing: "Missing", extra: "Your other skills not in the posting",
    required: "required", preferred: "preferred",
    ev_demonstrated: "in projects/experience", ev_supported: "supporting evidence", ev_listed: "listed only",
    ev_mentioned: "mentioned", ev_related: "via related skill",
    recommendations: "Recommendations", roadmap: "Development roadmap", summary: "Overall assessment",
    prio_high: "High", prio_medium: "Medium", prio_low: "Low",
    type_skill: "Skill", type_cv: "CV",
    source_llm: "Personalised with AI", source_rules: "Rule-based recommendations",
    cvProfile: "CV profile", experience: "Experience", months: "{n} months", education: "Education", sections: "Sections",
    print: "Print / PDF", reanalyze: "New analysis",
    deg_bachelor: "Bachelor's", deg_master: "Master's", deg_phd: "PhD", deg_associate: "Associate",
    error: "Something went wrong", email_taken: "This email is already registered.", invalid_credentials: "Wrong email or password.",
    file_too_large: "File is larger than 5 MB.",
    langTr: "Türkçe", langEn: "English",
    viewDetails: "View",
    sec_summary: "Summary", sec_education: "Education", sec_experience: "Experience", sec_projects: "Projects",
    sec_skills: "Skills", sec_certificates: "Certificates", sec_languages: "Languages", sec_activities: "Activities",
    sec_references: "References",
    footer: "KariyerLens — Üsküdar University Software Engineering, Startup Projects in Engineering 2026–2027",
  },
};

const I18nContext = createContext(null);

function initialLang() {
  try {
    const saved = localStorage.getItem("kl_lang");
    if (saved === "tr" || saved === "en") return saved;
  } catch {}
  return navigator.language?.startsWith("tr") ? "tr" : "en";
}

export function I18nProvider({ children }) {
  const [lang, setLangState] = useState(initialLang);

  useEffect(() => {
    document.documentElement.lang = lang;
    try { localStorage.setItem("kl_lang", lang); } catch {}
  }, [lang]);

  const t = useCallback(
    (key, vars) => {
      let s = dict[lang][key] ?? dict.en[key] ?? key;
      if (vars) for (const [k, v] of Object.entries(vars)) s = s.replace(`{${k}}`, v);
      return s;
    },
    [lang]
  );

  return <I18nContext.Provider value={{ lang, setLang: setLangState, t }}>{children}</I18nContext.Provider>;
}

export const useI18n = () => useContext(I18nContext);
