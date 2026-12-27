// Sunum.pptx üretici (pptxgenjs). Çalıştırma: node results/sunum/sunum_olustur.js
// Rakamlar proje sonuç dosyalarından (results/...) alınır; 5. aşama ve kilitli test 4 slaytları results/v5'ten okunur.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(path.join(process.env.USERPROFILE,
  ".claude/skills/synced/80a5eacf-b97a-4b45-8d81-a9f0eccdd023_0d4710c2-b91e-4809-a18d-810a1e42a514/pptx/scripts/apply_theme.js"));

const ROOT = path.resolve(__dirname, "..", "..");
const J = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), "utf8"));
const OUT = path.join(__dirname, "Sunum.pptx");

const THEME = {
  name: "Deepfake Tespit",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2430", lt1: "FFFFFF", dk2: "3B4656", lt2: "EEF1F5",
    accent1: "2F855A",  // gerçek (yeşil)
    accent2: "C53030",  // yapay (kırmızı)
    accent3: "D69E2E",  // belirsiz / vurgu (amber)
    accent4: "2B6CB0",  // nötr seri (mavi)
    accent5: "718096",  // gri
    accent6: "553C9A",
    hlink: "2B6CB0", folHlink: "553C9A",
  },
};
const HEX = THEME.colors;
const virgul = (x, d = 1) => x.toFixed(d).replace(".", ",");

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Yapay zekâ üretimi görsel tespiti";
const C = pres.SchemeColor;

// ------------------------------------------------------------ yerleşimler
pres.defineSlideMaster({
  title: "KAPAK", background: { color: HEX.dk1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.5, w: 8.8, h: 1.4, fontSize: 36, bold: true,
      color: C.background1, valign: "bottom", fontFace: THEME.headFontFace }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 3.05, w: 8.8, h: 1.2, fontSize: 18,
      color: "CBD5E0", valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "ICERIK", background: { color: HEX.lt1 },
  margin: [0.4, 0.5, 0.4, 0.5],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.25, w: 9.0, h: 0.75, fontSize: 28, bold: true,
      color: C.text1, valign: "middle", fontFace: THEME.headFontFace }, text: "" } },
  ],
  slideNumber: { x: 9.2, y: 5.2, w: 0.5, h: 0.3, fontSize: 10, color: "718096" },
});

const notlar = [];
function slayt(master, bolum, baslik, notMetni) {
  const s = pres.addSlide({ masterName: master, sectionTitle: bolum });
  s.addText(baslik, { placeholder: "title" });
  s.addNotes(notMetni);
  return s;
}
const T = (s, text, o) => s.addText(text, { isTextBox: true, fontFace: THEME.bodyFontFace, color: HEX.dk1, margin: 0, ...o });
function kart(s, x, y, w, h, fill) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill || HEX.lt2 }, line: { color: fill || HEX.lt2 },
    rectRadius: 0.08 });
}
function stat(s, x, y, w, sayi, etiket, renk, fs = 40) {
  T(s, sayi, { x, y, w, h: 0.8, fontSize: fs, bold: true, color: renk, fit: "shrink", fontFace: THEME.headFontFace });
  T(s, etiket, { x, y: y + 0.82, w, h: 0.7, fontSize: 13, color: HEX.dk2, valign: "top" });
}
const grafikOrtak = {
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
  catAxisLabelColor: "3B4656", valAxisLabelColor: "718096", catAxisLabelFontSize: 11, valAxisLabelFontSize: 10,
  dataLabelFontSize: 11, dataLabelColor: "1B2430", valGridLine: { color: "E2E8F0", size: 0.5 }, catGridLine: { style: "none" },
  legendFontSize: 11, legendColor: "3B4656",
};

// ------------------------------------------------------------ 1. kapak
pres.addSection({ title: "Giriş" });
{
  const s = pres.addSlide({ masterName: "KAPAK", sectionTitle: "Giriş" });
  s.addText("Gerçek mi, yapay mı? Laboratuvardan telefona deepfake görsel tespiti", { placeholder: "title" });
  s.addText("Beş aşamada model geliştirme, kısayol öğrenme ve kilitli testlerle dürüst değerlendirme · Aralık 2026",
    { placeholder: "body" });
  [["gerçek", HEX.accent1], ["belirsiz", HEX.accent3], ["yapay", HEX.accent2]].forEach(([t, c], i) => {
    s.addShape(pres.shapes.OVAL, { x: 0.6 + i * 1.45, y: 4.55, w: 0.28, h: 0.28, fill: { color: c }, line: { color: c } });
    T(s, t, { x: 0.95 + i * 1.45, y: 4.53, w: 1.0, h: 0.32, fontSize: 13, color: "CBD5E0" });
  });
  s.addNotes("Açılış (30 sn). Projenin sorusu: bir görselin gerçek fotoğraf mı, yapay zekâ üretimi mi olduğunu " +
    "söyleyen bir model, laboratuvar testleri dışında, gerçek telefon fotoğraflarında ne kadar işe yarar? " +
    "Sunumda beş aşamayı, öğrendiğimiz kısayolları ve önceden kilitlenmiş testlerin dürüst sonuçlarını göstereceğiz. " +
    "[Ekip üyelerinin adlarını burada söyleyin.] Renk kodu sunum boyunca aynı: yeşil gerçek, sarı belirsiz, kırmızı yapay.");
}

// ------------------------------------------------------------ 2. problem
{
  const s = slayt("ICERIK", "Giriş", "Laboratuvarda %98, telefonda ters sonuç",
    "Problem (60 sn). İlk aşamada CIFAKE ile eğittiğimiz modeller kendi test setinde %97,4 ile %98,5 arasında doğruluk " +
    "verdi. Ama demoya kendi telefonumuzla çektiğimiz gerçek bir fotoğrafı yüklediğimizde model yaklaşık %99 puanla " +
    "'yapay' dedi. Yani yüksek test doğruluğu, modelin asıl işi öğrendiğini göstermiyordu. Projenin geri kalanı bu " +
    "farkı anlamak ve kapatmak üzerine kuruldu: hangi veriyle, hangi kısayollara karşı, hangi testle?");
  kart(s, 0.5, 1.3, 4.3, 3.6, "F0FFF4");
  stat(s, 0.8, 1.6, 3.8, "%97,4–98,5", "CIFAKE test doğruluğu (32×32 piksel, 1. aşama)", HEX.accent1);
  T(s, "Aynı kaynaktan gelen test: eğitimle aynı üretici, aynı boyut, aynı biçim", { x: 0.8, y: 3.4, w: 3.8, h: 1.0, fontSize: 14, color: HEX.dk2 });
  kart(s, 5.2, 1.3, 4.3, 3.6, "FFF5F5");
  stat(s, 5.5, 1.6, 3.8, "~%99 “yapay”", "ilk demonun gerçek bir telefon fotoğrafına verdiği puan", HEX.accent2);
  T(s, "Soru: model “yapay zekâ izini” mi, yoksa veri setinin bir kısayolunu mu öğreniyor?", { x: 5.5, y: 3.4, w: 3.8, h: 1.0, fontSize: 14, color: HEX.dk2 });
}

// ------------------------------------------------------------ 3. veri
pres.addSection({ title: "Veri ve yöntem" });
{
  const s = slayt("ICERIK", "Veri ve yöntem", "Veri: çok kaynaklı, cihaz bazında bölünmüş",
    "Veri (75 sn). 1. aşama yalnızca CIFAKE'ti. 2. aşamada OpenFake'e geçtik, GenImage'i farklı kaynaklı test olarak " +
    "kullandık. 3. ve 4. aşamada gerçek telefon fotoğrafları ekledik: HDR+, VISION (35 telefon), Wikimedia Commons'tan " +
    "lisanslı telefon fotoğrafları, kendi Galaxy A17 setimiz. Yapay tarafta OpenFake'in güncel üreticileri, Community " +
    "Forensics'in ticari alt kümesi ve 2026 tarihli MLLM seti (Nano Banana 2, GPT Image 2, FLUX.2, Qwen). Önemli kural: " +
    "telefonlar cihaz MODELİ bazında bölünür, kalibrasyondaki telefonlar eğitimde hiç görülmez; yapaylarda da " +
    "kalibrasyonda eğitimde görülmemiş üreticiler bulunur. Bütün yeni dosyalar kilitli setlere karşı SHA-256 ve " +
    "algısal özetle taranır.");
  const kol = [
    ["Gerçek", HEX.accent1, ["CIFAKE (1. aşama)", "OpenFake gerçekleri (web)", "HDR+ · VISION (35 telefon)", "Wikimedia: 2018+ ve günümüz telefonları", "Kendi telefon setlerimiz"]],
    ["Yapay", HEX.accent2, ["CIFAKE (SD 1.4)", "OpenFake: 80+ üretici", "Community Forensics (ticari)", "MLLM 2026: Nano Banana 2, GPT Image 2, FLUX.2, Qwen", "Kendi Gemini / ChatGPT görsellerimiz"]],
    ["Kurallar", HEX.accent4, ["Cihaz modeli bazında bölme", "Kalibrasyonda görülmemiş telefon ve üretici", "Kopya kontrolü: SHA-256 + dHash/pHash", "Lisans kaydı (CC BY / BY-SA / Apache / MIT)", "Kökeni belirsiz setler yalnızca ek değerlendirme"]],
  ];
  kol.forEach(([bas, renk, mad], i) => {
    const x = 0.5 + i * 3.05;
    kart(s, x, 1.25, 2.85, 3.85);
    s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: 1.42, w: 0.32, h: 0.32, fill: { color: renk }, line: { color: renk } });
    T(s, bas, { x: x + 0.65, y: 1.38, w: 2.0, h: 0.4, fontSize: 18, bold: true, fontFace: THEME.headFontFace });
    T(s, mad.map((m, k) => ({ text: m, options: { bullet: true, breakLine: k < mad.length - 1 } })),
      { x: x + 0.2, y: 1.95, w: 2.5, h: 3.0, fontSize: 13, color: HEX.dk2, valign: "top", paraSpaceAfter: 6 });
  });
}

// ------------------------------------------------------------ 4. kısayol
{
  const b = J("results/v4/boyut_dagilimi.json")["kaynak_kisa_kenar_ortanca"];
  const v = (k) => b[k][1];
  const s = slayt("ICERIK", "Veri ve yöntem", "Kısayol: model boyuta ve biçime bakabilir",
    "Kısayol öğrenme (75 sn). 2. aşamada bulduğumuz en önemli şey: gerçek ve yapay görseller boyut ve biçimde " +
    "sistematik olarak farklı. Telefon fotoğrafları 2.500–3.000 piksel, JPEG; yapaylar çoğunlukla 768–1.024 piksel ve " +
    "üçte biri PNG. Model 'büyük JPEG = gerçek' gibi bir kural öğrenirse testte iyi görünür ama gerçekte yanılır. " +
    "Grommelt ve arkadaşları (2024) GenImage'de aynı sorunu göstermişti. Önlemlerimiz iki sınıfa da AYNI uygulanır: " +
    "her görsel 768 piksele indirilir ve JPEG ile kaydedilir, eğitimde rastgele ölçek ve JPEG, küçük görseller iki " +
    "sınıftan da çıkarılır. Her aday ayrıca boyut kontrolünden geçer: aynı fotoğrafın küçültülmüş ve yeniden " +
    "sıkıştırılmış kopyalarında puan 0,05'ten fazla değişmemeli.");
  s.addChart(pres.charts.BAR, [{
    name: "Ortanca kısa kenar (piksel)",
    labels: ["Wikimedia telefon", "HDR+ (Google)", "VISION telefon", "OpenFake gerçek (web)", "Community Forensics", "MLLM 2026", "OpenFake yapay"],
    values: [v("train | gerçek | wikimedia"), v("train | gerçek | hdrplus"), v("train | gerçek | vision"), v("train | gerçek | openfake"),
      v("train | yapay | commfor"), v("train | yapay | mllm2026"), v("train | yapay | openfake")],
  }], { x: 0.4, y: 1.15, w: 5.6, h: 4.0, barDir: "bar", ...grafikOrtak, showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "#,##0", chartColors: [HEX.accent1, HEX.accent1, HEX.accent1, HEX.accent1, HEX.accent2, HEX.accent2, HEX.accent2],
    showTitle: true, title: "Eğitim verisi: ortanca kısa kenar (piksel)", titleFontSize: 13, titleColor: "3B4656", titleFontFace: "+mn-lt",
    showLegend: false, valAxisHidden: true, catAxisOrientation: "maxMin" });
  kart(s, 6.25, 1.2, 3.25, 3.9, "FFFAF0");
  T(s, "Sınıftan bağımsız önlemler", { x: 6.45, y: 1.35, w: 2.9, h: 0.4, fontSize: 16, bold: true, fontFace: THEME.headFontFace });
  const m = ["Herkes kısa kenar ≤ 768 + JPEG 97", "Eğitimde rastgele ölçek 336–512 ve JPEG 70–96", "Kısa kenarı < 512 olanlar iki sınıftan da çıkar",
    "Boyut kontrolü: küçültme / PNG / JPEG 75 / 2× büyütme kopyalarında puan farkı ≤ 0,05"];
  T(s, m.map((x, k) => ({ text: x, options: { bullet: true, breakLine: k < m.length - 1 } })),
    { x: 6.45, y: 1.85, w: 2.9, h: 3.1, fontSize: 13, color: HEX.dk2, valign: "top", paraSpaceAfter: 6 });
}

// ------------------------------------------------------------ 5. aşamalar
{
  const s = slayt("ICERIK", "Veri ve yöntem", "Beş aşama: her biri bir öncekinin hatasından",
    "Aşamalar (90 sn). 1: CIFAKE ile CNN'ler, kendi testinde %98 ama telefonda başarısız. 2: OpenFake ile ResNet-18, " +
    "boyut kısayolunu bulduk, sınıftan bağımsız ölçekleme ekledik; kilitli test 1'de Gemini'lerin hepsini yakaladı ama " +
    "51 gerçek telefon fotoğrafının yalnızca 9'unu doğru bildi. 3: CLIP ViT-L/14'ün son 4 bloğunu ince ayarladık, " +
    "telefon verisi ekledik; kilitli test 2'de sıralama çok iyiydi (AUC 0,937) ama eşik yeni telefona taşınmadı. " +
    "4: internet verisiyle yeniden eğittik, eşiği görülmemiş telefonlarda seçtik; kilitli test 3'te gerçeklerin %72,9'u. " +
    "5: günümüz telefonları ve güncel Gemini/ChatGPT görselleriyle yeniden eğitim; kalibrasyonda iki hedef geçildi, ama " +
    "kilitli test 4'te gerçeklerin %86,3'ü doğru, yapayların yalnızca %51,3'ü yakalandı.");
  const a = [
    ["1", "CIFAKE", "Basit CNN, ResNet-18, EfficientNet", "%98 test · telefonda ✗"],
    ["2", "OpenFake", "ResNet-18 + sınıftan bağımsız ölçek", "Kilitli 1: gerçek 9/51"],
    ["3", "CLIP L/14", "Son 4 blok ince ayar + telefon verisi", "Kilitli 2: gerçek 7/52"],
    ["4", "İnternet verisi", "VISION, Wikimedia, MLLM, Comm. Forensics", "Kilitli 3: gerçek %72,9"],
    ["5", "Günümüz telefonları", "8 blok, EMA, ağırlık, 336 giriş", "Kilitli 4: gerçek %86, yakalama %51"],
  ];
  a.forEach(([n, bas, ne, sonuc], i) => {
    const x = 0.45 + i * 1.86;
    const renk = i === 4 ? HEX.accent3 : HEX.accent4;
    s.addShape(pres.shapes.OVAL, { x: x + 0.62, y: 1.3, w: 0.5, h: 0.5, fill: { color: renk }, line: { color: renk } });
    T(s, n, { x: x + 0.62, y: 1.3, w: 0.5, h: 0.5, fontSize: 18, bold: true, color: HEX.lt1, align: "center", valign: "middle" });
    if (i < 4) s.addShape(pres.shapes.LINE, { x: x + 1.17, y: 1.55, w: 1.3, h: 0, line: { color: "A0AEC0", width: 1.5 } });
    kart(s, x, 2.05, 1.74, 2.95, i === 4 ? "FFFAF0" : HEX.lt2);
    T(s, bas, { x: x + 0.12, y: 2.18, w: 1.5, h: 0.6, fontSize: 15, bold: true, fontFace: THEME.headFontFace, valign: "top" });
    T(s, ne, { x: x + 0.12, y: 2.85, w: 1.5, h: 1.2, fontSize: 12, color: HEX.dk2, valign: "top" });
    T(s, sonuc, { x: x + 0.12, y: 4.15, w: 1.5, h: 0.7, fontSize: 12, bold: true, color: i === 4 ? HEX.accent3 : HEX.dk1, valign: "top" });
  });
}

// ------------------------------------------------------------ 6. kilitli test tasarımı
pres.addSection({ title: "Kilitli testler" });
{
  const s = slayt("ICERIK", "Kilitli testler", "Kilitli test: önce kural, sonra tek bir çalıştırma",
    "Kilitli test tasarımı (75 sn). Bir modelin gerçek başarısını ölçmek için, modelin ve eşiğin seçiminde hiç " +
    "kullanılmamış bir sete ihtiyaç var. Her kilitli testte şu sırayı izledik: önce analiz planı yazılıp SHA-256 ile " +
    "sabitlenir. Sonra dosyalar model çalıştırılmadan incelenir: EXIF, C2PA kayıtları (örneğin Gemini'nin girdi görseli " +
    "kullandığını gösteren inputTo kaydı), ekran görüntüsü ve kopya kontrolü. Dosyaların özetleri sabitlenir. Test bir " +
    "kez çalışır; başlarken bir işaret dosyası yazılır, ikinci kez çalıştırılamaz. Sonuç ne çıkarsa çıksın model ve eşik " +
    "değiştirilmez. Bu sayede kilitli test 3'te 26 'yeni' Gemini görselinin aslında kilitli test 2'nin kopyası olduğunu ve " +
    "40 gerçek fotoğrafın kilitli test 1'de bulunduğunu yakaladık.");
  const adim = [["Plan", "Analiz planı yazılır, SHA-256 ile sabitlenir"], ["Envanter", "EXIF, C2PA (inputTo), ekran görüntüsü, düzenleme izi"],
    ["Sızıntı", "SHA-256 + dHash/pHash: bütün eğitim verisi ve önceki kilitli setler"], ["Tek çalıştırma", "İşaret dosyası; ikinci çalıştırma engellenir"],
    ["Sonuç", "Model ve eşik değişmez; rakamlar olduğu gibi raporlanır"]];
  adim.forEach(([b, d], i) => {
    const y = 1.2 + i * 0.78;
    s.addShape(pres.shapes.OVAL, { x: 0.55, y: y + 0.08, w: 0.46, h: 0.46, fill: { color: HEX.accent4 }, line: { color: HEX.accent4 } });
    T(s, String(i + 1), { x: 0.55, y: y + 0.08, w: 0.46, h: 0.46, fontSize: 16, bold: true, color: HEX.lt1, align: "center", valign: "middle" });
    T(s, b, { x: 1.2, y: y + 0.03, w: 1.6, h: 0.55, fontSize: 15, bold: true, valign: "middle" });
    T(s, d, { x: 2.8, y: y + 0.03, w: 3.3, h: 0.55, fontSize: 13, color: HEX.dk2, valign: "middle" });
  });
  kart(s, 6.5, 1.2, 3.0, 3.85, "FFF5F5");
  T(s, "Yakalanan sızıntılar", { x: 6.7, y: 1.35, w: 2.7, h: 0.4, fontSize: 16, bold: true, fontFace: THEME.headFontFace });
  stat(s, 6.7, 1.85, 2.7, "26 / 26", "kilitli 3'teki “yeni” Gemini görseli aslında kilitli 2'nin kopyası", HEX.accent2);
  stat(s, 6.7, 3.4, 2.7, "40", "gerçek fotoğraf kilitli 1'de zaten vardı (Drive kopyaları)", HEX.accent2);
}

// ------------------------------------------------------------ 7. kilitli 1 ve 2
{
  const s = slayt("ICERIK", "Kilitli testler", "Kilitli test 1–2: yapay tamam, gerçek kaçtı",
    "Kilitli test 1 ve 2 (90 sn). Dürüst olmak gerekirse ilk iki kilitli test başarısızdı. Kilitli test 1'de 2. aşama " +
    "modeli 51 Gemini görselinin hepsini yakaladı ama 51 gerçek telefon fotoğrafının yalnızca 9'una gerçek dedi " +
    "(dengeli doğruluk %58,8, AUC 0,931). Kilitli test 2'de 3. aşama modeli yine 52 Gemini'nin hepsini yakaladı, ama 52 " +
    "gerçeğin yalnızca 7'sini doğru bildi (dengeli %56,7, AUC 0,937). AUC yüksek: model gerçekleri yapaylardan daha " +
    "düşük puanlıyor, yani sıralama doğru. Sorun eşikte: kalibrasyon telefonlarında seçilen eşik, yeni bir telefonun " +
    "görüntü işleme zincirine taşınmadı. Bu bulgu 4. ve 5. aşamaların tasarımını belirledi.");
  s.addChart(pres.charts.BAR, [
    { name: "Gerçek doğru", labels: ["Kilitli test 1 (2. aşama)", "Kilitli test 2 (3. aşama)"], values: [9 / 51 * 100, 7 / 52 * 100] },
    { name: "Yapay yakalama", labels: ["Kilitli test 1 (2. aşama)", "Kilitli test 2 (3. aşama)"], values: [100, 100] },
  ], { x: 0.4, y: 1.15, w: 5.7, h: 4.0, barDir: "col", barGapWidthPct: 60, ...grafikOrtak, showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "0\"%\"", chartColors: [HEX.accent1, HEX.accent2], valAxisMaxVal: 110, valAxisMinVal: 0, valAxisHidden: true,
    showLegend: true, legendPos: "b", showTitle: true, title: "Yüzde (n = 51 + 51 ve 52 + 52)", titleFontSize: 13,
    titleColor: "3B4656", titleFontFace: "+mn-lt" });
  kart(s, 6.35, 1.2, 3.15, 1.75);
  stat(s, 6.55, 1.3, 2.8, "AUC 0,937", "kilitli test 2: sıralama iyi", HEX.accent4);
  kart(s, 6.35, 3.15, 3.15, 1.9, "FFF5F5");
  stat(s, 6.55, 3.25, 2.8, "Eşik taşınmadı", "kalibrasyon telefonlarında seçilen eşik yeni telefona uymadı", HEX.accent2, 28);
}

// ------------------------------------------------------------ 8. kilitli 3
{
  const k = J("results/v4/kilitli3_sonuc.json");
  const s = slayt("ICERIK", "Kilitli testler", "Kilitli test 3: iPhone 17 en zayıf",
    "Kilitli test 3 (75 sn). 4. aşama modeli A, üç yeni telefonla çekilmiş 354 gerçek fotoğrafın 258'ine gerçek dedi: " +
    "%72,9 (güven aralığı %68–77). Bu, önceki modelin eski eşiğiyle aynı düzey; kilitli test 2'deki çöküş tekrarlanmadı " +
    "ama sorun sürüyor. En zayıf telefon iPhone 17: %69,5. Grafikteki 0,455 eşikli kural gerçeklerde %94 veriyor, ama bu " +
    "sette hiç yapay görsel yoktu; yüksek eşik gerçeklerde doğal olarak avantajlı ve kalibrasyonda Gemini/ChatGPT " +
    "ailesinin yalnızca yarısını yakalıyordu. Yani bu test yalnızca gerçek tarafını ölçtü. Yakalama oranı bağımsız " +
    "olarak ölçülmedi; kilitli test 4 bunu da ölçecek.");
  const tel = [["iPhone 17", [0.695, 0.691, 0.927, 0.760]], ["Redmi Note 13 Pro 5G", [0.785, 0.849, 0.978, 0.796]], ["Redmi Note 8", [0.933, 0.800, 0.933, 0.800]], ["Toplam (354)", [0.729, 0.737, 0.941, 0.771]]];
  const ad = ["A (4. aşama, eşik 0,081)", "Önceki model, 0,202", "Önceki model, 0,455", "B (betimleyici)"];
  s.addChart(pres.charts.BAR, ad.map((n, i) => ({ name: n, labels: tel.map((t) => t[0]), values: tel.map((t) => t[1][i] * 100) })),
    { x: 0.4, y: 1.1, w: 6.4, h: 4.1, barDir: "col", barGapWidthPct: 45, ...grafikOrtak, showValue: true, dataLabelPosition: "outEnd",
      dataLabelFormatCode: "0", dataLabelFontSize: 9, chartColors: [HEX.accent4, "A0AEC0", "718096", HEX.accent3], valAxisMinVal: 0,
      valAxisMaxVal: 105, valAxisHidden: true, showLegend: true, legendPos: "b", legendFontSize: 10, showTitle: true,
      title: "Gerçek doğruluğu (%), telefona göre", titleFontSize: 13, titleColor: "3B4656", titleFontFace: "+mn-lt" });
  kart(s, 7.0, 1.2, 2.5, 3.85);
  stat(s, 7.2, 1.35, 2.2, "%72,9", "A modeli: 258 / 354 gerçek (%95 aralık %68–77)", HEX.accent4);
  T(s, "Sette yapay görsel yoktu: yakalama bu testte ölçülemedi.", { x: 7.2, y: 3.4, w: 2.2, h: 1.4, fontSize: 13, color: HEX.accent2, bold: true, valign: "top" });
}

// ------------------------------------------------------------ 9. yayımlanmış dedektör
pres.addSection({ title: "Karşılaştırma ve demo" });
{
  const d = J("results/v5/univfd_dogrulama.json");
  const a = d.ayni_ornek, bg = d.resmi_centercrop224.genimage.BigGAN.auc;
  const yuz = (v) => Math.round(v * 100);
  const s = slayt("ICERIK", "Karşılaştırma ve demo", "Yayımlanmış dedektör: UnivFD (2023)",
    "Karşılaştırma (75 sn). UnivFD'yi (Ojha ve ark., CVPR 2023) yazarların yayımladığı ağırlıklarla ve resmî ön işlemiyle " +
    "(224 piksel merkez kırpma) çalıştırdık. Önce doğruladık: tasarlandığı türden bir GAN'da, GenImage BigGAN'da, AUC " +
    yuz(bg) + " çıkıyor; yani uygulama ve çıktı yönü doğru. Sonra 4. aşama kalibrasyon setimizden sabit tohumla seçilmiş " +
    "aynı 400 gerçek ve 400 yapay görselde iki modeli karşılaştırdık; kilitli setlerde çalıştırmadık. UnivFD'nin AUC'si " +
    yuz(a["univfd_resmi_centercrop224_0.5"].auc) +", yani yazı tura düzeyinde: " +
    "2025–2026 üreticilerini ayırt edemiyor. Bu karşılaştırma adil DEĞİL: bizim modelimiz bu sete benzer kaynaklardan gelen " +
    "verilerle eğitildi ve eşiği bu sette seçildi; UnivFD ise yalnızca 2017 tarihli ProGAN görselleriyle eğitildi ve varsayılan " +
    "0,5 eşiğiyle çalıştı. Mesaj: güncel üreticilerle eğitilmemiş genel bir dedektör yeni üreticileri kaçırıyor; bizim " +
    "üstünlüğümüz kısmen veri benzerliğinden geliyor. Not: ilk denemede kendi ön işlemimizi kullanmıştık ve AUC 24 çıkmıştı; " +
    "resmî ön işleme geçince 46 oldu, bu yüzden slaytta resmî ön işlem var.");
  const r = (x) => [x.dengeli * 100, x.auc * 100];
  s.addChart(pres.charts.BAR, [
    { name: "UnivFD (resmî ön işlem, eşik 0,5)", labels: ["Dengeli doğruluk", "AUC × 100"], values: r(a["univfd_resmi_centercrop224_0.5"]) },
    { name: "Bizim 4. aşama modeli (A)", labels: ["Dengeli doğruluk", "AUC × 100"], values: r(a["v4A_esik_0.0814"]) },
  ], { x: 0.4, y: 1.1, w: 5.8, h: 4.1, barDir: "col", barGapWidthPct: 60, ...grafikOrtak, showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "0", chartColors: ["A0AEC0", HEX.accent4], valAxisMinVal: 0, valAxisMaxVal: 105, valAxisHidden: true,
    showLegend: true, legendPos: "b", legendFontSize: 10, showTitle: true, title: "Aynı 400 gerçek + 400 yapay (4. aşama kalibrasyonu)",
    titleFontSize: 13, titleColor: "3B4656", titleFontFace: "+mn-lt" });
  kart(s, 6.45, 1.2, 3.05, 3.85, "FFFAF0");
  T(s, "Doğrulama ve adalet", { x: 6.65, y: 1.35, w: 2.7, h: 0.4, fontSize: 16, bold: true, fontFace: THEME.headFontFace });
  const m = ["BigGAN'da AUC " + yuz(bg) + ": uygulama doğru", "UnivFD yalnızca ProGAN (2017) ile eğitildi",
    "Bizim model benzer kaynaklarla eğitildi, eşiği bu sette seçildi", "Kilitli setlerde çalıştırılmadı"];
  T(s, m.map((x, k) => ({ text: x, options: { bullet: true, breakLine: k < m.length - 1 } })),
    { x: 6.65, y: 1.85, w: 2.7, h: 3.1, fontSize: 13, color: HEX.dk2, valign: "top", paraSpaceAfter: 6 });
}

// ------------------------------------------------------------ 10. demo
{
  const s = slayt("ICERIK", "Karşılaştırma ve demo", "Demo: üç bant, parça puanları ve açık uyarılar",
    "Demo (60 sn; canlı gösterim ayrıca). Kullanıcı bir görsel yükler; görsel testtekiyle aynı biçimde küçültülür, " +
    "3×3 = 9 parçaya ayrı puan verilir, ortalama puan üç banda düşer: gerçek, belirsiz, yapay. Puan bir olasılık değildir. " +
    "Demo artık 5. aşama modelini (336 giriş, eşik 0,18) kullanıyor. Üstündeki uyarı kilitli test 4'ün gerçek " +
    "rakamlarını yazar: 117 gerçekten 101'i doğru, 76 yapaydan yalnızca 39'u yakalandı; kalibrasyon rakamları ayrıca " +
    "kalibrasyon diye belirtilir. Ekrandaki örnek kilitli setlerden değil (GenImage). Çalıştırma: demo_baslat.bat; " +
    "adımlar Demo_Calistirma.md dosyasında.");
  const img = path.join(__dirname, "demo_ekran.png");
  if (fs.existsSync(img)) {
    { const h = 4.0, w = h * 1280 / 1470; s.addImage({ path: img, x: 0.5 + (5.9 - w) / 2, y: 1.12, w, h, altText: "Demo ekran görüntüsü: v5 modeli, yapay örnek, 9 parça puanı ve kilitli test 4 uyarısı" }); }
  } else {
    kart(s, 0.5, 1.15, 5.9, 3.95);
    T(s, "[demo ekran görüntüsü]", { x: 0.5, y: 2.9, w: 5.9, h: 0.5, fontSize: 14, color: "718096", align: "center" });
  }
  const b = [["Gerçek", HEX.accent1, "puan < alt bant"], ["Belirsiz", HEX.accent3, "iki bant arası"], ["Yapay", HEX.accent2, "puan ≥ üst bant"]];
  b.forEach(([t, c, d], i) => {
    const y = 1.3 + i * 0.85;
    s.addShape(pres.shapes.OVAL, { x: 6.75, y: y + 0.07, w: 0.38, h: 0.38, fill: { color: c }, line: { color: c } });
    T(s, t, { x: 7.3, y, w: 2.2, h: 0.32, fontSize: 15, bold: true });
    T(s, d, { x: 7.3, y: y + 0.32, w: 2.2, h: 0.3, fontSize: 12, color: HEX.dk2 });
  });
  T(s, "Uyarı metni kilitli test 4 rakamlarını yazar: yapayların 50/76'sı “gerçek” bandında kaldı.", { x: 6.75, y: 3.95, w: 2.75, h: 1.1, fontSize: 13, color: HEX.dk2, valign: "top" });
}

// ------------------------------------------------------------ 11. 5. aşama: adaylar ve seçim
pres.addSection({ title: "5. aşama ve kilitli test 4" });
{
  const sec = J("results/v5/secim_v5.json"), kur = J("results/v5/v5_kural.json");
  const t = sec.tablo, m = t[kur.model];
  const s = slayt("ICERIK", "5. aşama ve kilitli test 4", "5. aşama: kalibrasyonda iki hedef de geçildi",
    "5. aşama (75 sn). Hedefler kilitli test 4'ten önce yazıldı: günümüz telefonlarında gerçek doğruluğu en az %90, " +
    "yeni Gemini/ChatGPT görsellerinde yakalama en az %85. Yeni veri: Wikimedia'dan 2022 ve sonrası telefonlar, kullanılmış " +
    "kilitli 2 ve 3 gerçekleri, kilitli 2'nin Gemini görselleri (yalnızca kalibrasyonda), daha çok MLLM ve Community " +
    "Forensics görseli. Dokuz aday denedik; grafikte kalibrasyondaki ana ölçütleri var. Aynı tarifin üç tohumu 0,915 ile " +
    "0,927 arasında oynadı, yani küçük farklar anlamlı değil. Önceden yazılan kurala göre 336 girişli model seçildi: " +
    "ana ölçüt " + virgul(m.ana, 3) + ", kalibrasyonda günümüz telefonlarında gerçek doğruluğu %" + virgul(m.modern_gercek * 100) +
    ", Gemini/ChatGPT yakalaması %" + virgul(m.guncel_yakalama * 100) + ". Eşik " + virgul(kur.esik, 2) +
    ". Bu rakamlar kalibrasyon; model ve eşik bu veriyle seçildi, bağımsız test değil.");
  const sira = [["v5_base", "base"], ["v5_b8", "b8"], ["v5_b8_ema", "EMA"], ["v5_b8_ema_w", "ağırlık"], ["v5_b8_ema_w_s1", "tohum 1"],
    ["v5_b8_ema_w_s2", "tohum 2"], ["E3_v5_b8_ema_w", "E3"], ["v5_b8_ema_w_nolr", "ablasyon"], ["v5_b8_ema_w_r336", "336"]];
  s.addChart(pres.charts.BAR, [{ name: "Ana ölçüt", labels: sira.map((x) => x[1]), values: sira.map((x) => t[x[0]].ana * 100) }],
    { x: 0.4, y: 1.1, w: 5.9, h: 4.1, barDir: "col", barGapWidthPct: 40, ...grafikOrtak, showValue: true, dataLabelPosition: "outEnd",
      dataLabelFormatCode: "0.0", dataLabelFontSize: 9, chartColors: [HEX.accent4], valAxisMinVal: 85, valAxisMaxVal: 95,
      valAxisHidden: true, showLegend: false, showTitle: true, catAxisLabelFontSize: 10,
      title: "Kalibrasyon ana ölçütü (× 100), 9 aday", titleFontSize: 13, titleColor: "3B4656", titleFontFace: "+mn-lt" });
  kart(s, 6.55, 1.2, 2.95, 1.75);
  stat(s, 6.75, 1.3, 2.6, "%" + virgul(m.modern_gercek * 100), "kalibrasyon: günümüz telefonu gerçek doğruluğu (hedef ≥ %90)", HEX.accent1, 34);
  kart(s, 6.55, 3.15, 2.95, 1.9);
  stat(s, 6.75, 3.25, 2.6, "%" + virgul(m.guncel_yakalama * 100), "kalibrasyon: Gemini/ChatGPT yakalaması (hedef ≥ %85)", HEX.accent2, 34);
}

// ------------------------------------------------------------ 12. kilitli test 4: genel
{
  const k = J("results/v5/kilitli4_sonuc.json"), g5 = k.genel.v5, g4 = k.genel.v4A, e = k.eslesik;
  const y = (x) => x * 100;
  const s = slayt("ICERIK", "5. aşama ve kilitli test 4", "Kilitli test 4: kalibrasyondaki başarı taşınmadı",
    "Kilitli test 4 (90 sn). Set: dört telefonla çekilmiş 117 gerçek fotoğraf (Galaxy A15, S23 Ultra, S24+, iPhone 13) ve " +
    "bu fotoğraflara benzer sahneler için yazılmış isteklerle üretilmiş 76 yapay görsel (70 Gemini, 6 ChatGPT). Test bir " +
    "kez çalıştı; model ve eşik sonuçtan sonra değiştirilmedi. 5. aşama modeli gerçeklerin " + g5.gercek_dogru.k + "/117'sine " +
    "gerçek dedi (%" + virgul(y(g5.gercek_dogru.oran)) + "), ama yapayların yalnızca " + g5.yakalama.k + "/76'sını yakaladı (%" +
    virgul(y(g5.yakalama.oran)) + "). İki hedef de sağlanmadı. Önceki model A ile fark anlamlı değil: dengeli doğrulukta " +
    virgul(y(g5.dengeli)) + " ile " + virgul(y(g4.dengeli)) + ", McNemar p gerçeklerde " + virgul(e.gercek.mcnemar_kesin_p, 2) +
    ", yapaylarda " + virgul(e.yapay.mcnemar_kesin_p, 2) + ". AUC " + virgul(g5.auc, 2) + "; kalibrasyonda 0,99'du. Yani sorun " +
    "yalnızca eşik değil: yeni, telefonda üretilmiş, gündelik sahneli Gemini görsellerini model gerçeklerden iyi ayıramıyor.");
  const lab = ["Gerçek doğruluğu", "Yakalama", "Dengeli doğruluk"];
  s.addChart(pres.charts.BAR, [
    { name: "4. aşama (A)", labels: lab, values: [y(g4.gercek_dogru.oran), y(g4.yakalama.oran), y(g4.dengeli)] },
    { name: "5. aşama (v5)", labels: lab, values: [y(g5.gercek_dogru.oran), y(g5.yakalama.oran), y(g5.dengeli)] },
  ], { x: 0.4, y: 1.1, w: 5.8, h: 4.1, barDir: "col", barGapWidthPct: 50, ...grafikOrtak, showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "0.0", chartColors: ["A0AEC0", HEX.accent4], valAxisMinVal: 0, valAxisMaxVal: 105, valAxisHidden: true,
    showLegend: true, legendPos: "b", showTitle: true, title: "Kilitli test 4 (%; 117 gerçek + 76 yapay)", titleFontSize: 13,
    titleColor: "3B4656", titleFontFace: "+mn-lt" });
  kart(s, 6.45, 1.2, 3.05, 1.75, "FFF5F5");
  stat(s, 6.65, 1.3, 2.7, "%" + virgul(y(g5.yakalama.oran)), "yakalama (hedef ≥ %85; kalibrasyonda %86,4)", HEX.accent2, 34);
  kart(s, 6.45, 3.15, 3.05, 1.9);
  stat(s, 6.65, 3.25, 2.7, "%" + virgul(y(g5.gercek_dogru.oran)), "gerçek doğruluğu (hedef ≥ %90); A ile fark anlamlı değil", HEX.accent1, 34);
}

// ------------------------------------------------------------ 12b. kilitli test 4: telefon ve üretici
{
  const k = J("results/v5/kilitli4_sonuc.json"), T4 = k.telefon_uretici;
  const sira = [["Samsung Galaxy S24+", "S24+ (33)"], ["Samsung Galaxy A15", "A15 (39)"], ["Samsung Galaxy S23 Ultra", "S23 Ultra (38)"],
    ["Apple iPhone 13", "iPhone 13 (7)"], ["Gemini", "Gemini (70)"], ["ChatGPT", "ChatGPT (6)"]];
  const v = (g, m) => (T4[g][m].gercek_dogru || T4[g][m].yakalama).oran * 100;
  const s = slayt("ICERIK", "5. aşama ve kilitli test 4", "Kilitli test 4: telefon ve üretici bazında",
    "Telefon ve üretici (45 sn). İlk dört sütun gerçek doğruluğu, son iki sütun yakalama. 5. aşama modeli her telefonda A'dan " +
    "biraz daha iyi; en iyi S24+ (%" + virgul(v("Samsung Galaxy S24+", "v5")) + "), en zayıf iPhone 13 (%" +
    virgul(v("Apple iPhone 13", "v5")) + ", yalnızca 7 fotoğraf). Gemini'de ise A daha çok yakaladı (%" + virgul(v("Gemini", "v4A")) +
    " ile %" + virgul(v("Gemini", "v5")) + "). ChatGPT yalnızca 6 görsel; kota bittiği için üreticiler dengesiz kaldı, bu " +
    "yüzden ChatGPT sonucu yalnızca betimleyici. Telefon modeli eğitimde görülmüş A15 ile görülmemiş telefonlar arasında " +
    "belirgin fark yok.");
  s.addChart(pres.charts.BAR, [
    { name: "4. aşama (A)", labels: sira.map((x) => x[1]), values: sira.map((x) => v(x[0], "v4A")) },
    { name: "5. aşama (v5)", labels: sira.map((x) => x[1]), values: sira.map((x) => v(x[0], "v5")) },
  ], { x: 0.4, y: 1.1, w: 6.4, h: 4.1, barDir: "col", barGapWidthPct: 45, ...grafikOrtak, showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "0", dataLabelFontSize: 9, chartColors: ["A0AEC0", HEX.accent4], valAxisMinVal: 0, valAxisMaxVal: 105,
    valAxisHidden: true, showLegend: true, legendPos: "b", legendFontSize: 10, catAxisLabelFontSize: 10, showTitle: true,
    title: "Gerçek doğruluğu (telefonlar) ve yakalama (üreticiler), %", titleFontSize: 13, titleColor: "3B4656", titleFontFace: "+mn-lt" });
  kart(s, 7.0, 1.2, 2.5, 3.85);
  T(s, "Okurken", { x: 7.2, y: 1.35, w: 2.1, h: 0.4, fontSize: 16, bold: true, fontFace: THEME.headFontFace });
  const m = ["Telefonlarda v5 biraz daha iyi", "Gemini'de A daha çok yakaladı", "ChatGPT: 6 görsel, betimleyici", "iPhone 13: 7 fotoğraf"];
  T(s, m.map((x, i) => ({ text: x, options: { bullet: true, breakLine: i < m.length - 1 } })),
    { x: 7.2, y: 1.85, w: 2.15, h: 3.1, fontSize: 13, color: HEX.dk2, valign: "top", paraSpaceAfter: 6 });
}

// ------------------------------------------------------------ 13. sınırlamalar
pres.addSection({ title: "Kapanış" });
{
  const s = slayt("ICERIK", "Kapanış", "Sınırlamalar",
    "Sınırlamalar (60 sn). Kilitli setler küçük ve 2–3 kişiden geliyor; fotoğraflar bağımsız değil, güven aralıkları " +
    "belirsizliği olduğundan az gösterebilir. Kilitli test 1–3 artık kullanıldı; 5. aşamada kilitli 2 ve 3'ün gerçekleri " +
    "eğitim ve kalibrasyon verisine katıldı, bu yüzden o sonuçlar yeniden bağımsız test sayılamaz. Model kısmi " +
    "düzenlemeler (ör. telefonun yapay zekâ silgisi) için eğitilmedi. İnternetten indirilmiş küçük gerçek görsellerde " +
    "yanlış 'yapay' oranı yüksek. Puan bir olasılık değil. Kilitli test 4'te ChatGPT kotası bittiği için yapayların 70'i Gemini, " +
    "6'sı ChatGPT; ayrıca gerçekler yapaylardan daha çok küçültülüyor, bu farkın etkisi ayrıca sınanmadı.");
  const m = [["Küçük, dengesiz kilitli setler", "2–3 kişi, 3–4 telefon; kilitli 4'te 70 Gemini, 6 ChatGPT"],
    ["Kullanılmış testler", "Kilitli 1–3 artık bağımsız değil; 2 ve 3'ün gerçekleri 5. aşamada eğitimde"],
    ["Eşik taşınması", "Yeni telefon zincirinde puanlar kayabilir"], ["Kapsam dışı", "Kısmi düzenleme, küçük web görselleri, video"]];
  m.forEach(([b, d], i) => {
    const x = 0.5 + (i % 2) * 4.6, y = 1.25 + Math.floor(i / 2) * 1.95;
    kart(s, x, y, 4.4, 1.75);
    s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: y + 0.22, w: 0.3, h: 0.3, fill: { color: HEX.accent3 }, line: { color: HEX.accent3 } });
    T(s, b, { x: x + 0.65, y: y + 0.15, w: 3.6, h: 0.45, fontSize: 16, bold: true, fontFace: THEME.headFontFace });
    T(s, d, { x: x + 0.65, y: y + 0.7, w: 3.6, h: 0.9, fontSize: 13, color: HEX.dk2, valign: "top" });
  });
}

// ------------------------------------------------------------ 14. sonuç
{
  const s = pres.addSlide({ masterName: "KAPAK", sectionTitle: "Kapanış" });
  s.addText("Sonuç: kalibrasyondaki başarı gerçek dünyaya taşınmadı", { placeholder: "title" });
  s.addText("Yüksek test doğruluğu ≠ gerçek dünya · Kısayollar sınıftan bağımsız önlemlerle ve kontrollerle ele alınmalı · " +
    "Asıl ölçüt, önceden sabitlenmiş, bir kez çalışan kilitli test · Kilitli test 4: gerçek %86,3, yakalama %51,3; hedefler sağlanmadı", { placeholder: "body" });
  s.addNotes("Sonuç (45 sn). Üç ders: Birincisi, kendi test setinde %98 doğruluk gerçek dünyada bir şey ifade etmeyebilir. " +
    "İkincisi, boyut ve biçim gibi kısayollar sınıftan bağımsız önlemlerle ve ayrı kontrollerle ele alınmalı. Üçüncüsü, " +
    "kalibrasyonda iki hedefi de geçen 5. aşama modeli, kilitli test 4'te gerçeklerin %86,3'ünü doğru bildi ama yeni Gemini " +
    "görsellerinin yalnızca yarısını yakaladı; hedefler sağlanmadı ve önceki modelden anlamlı bir fark yok. Kalibrasyon, " +
    "telefonda üretilmiş gündelik sahneli yapayları temsil etmiyordu. Sonraki adım, kalibrasyonu bu tür görsellerle " +
    "güçlendirmek ve yeni bir kilitli testi farklı kişilerden toplamak. Teşekkürler.");
}

// ------------------------------------------------------------ 15. YZ beyanı
{
  const s = slayt("ICERIK", "Kapanış", "Yapay zekâ kullanım beyanı",
    "Yapay zekâ beyanı (30 sn). Kod geliştirme, deney ve kontrol betikleri, rapor ve bu sunumun taslağı Claude (Anthropic) " +
    "yardımıyla hazırlandı ve çalıştırıldı. Projenin yönü, telefon fotoğraflarının ve Gemini/ChatGPT görsellerinin " +
    "toplanması, kilitli testlerin onayı ve çalıştırılma kararları bize ait. Yorumları gözden geçirdik; sorumluluk bize ait. " +
    "Gemini ve ChatGPT ayrıca test için yapay görsel üretmede kullanıldı.");
  const m = [["Claude (Anthropic)", "Kod, deney ve kontrol betikleri, rapor ve sunum taslağı, istatistik planının ayrıntıları"],
    ["Gemini · ChatGPT", "Kilitli testler için yapay görsellerin üretimi (istekler önizlemelere bakılarak yazıldı)"],
    ["Ekip", "Proje yönü, veri toplama, kilitli test onayı ve çalıştırma kararları, son yorumlar ve sorumluluk"]];
  m.forEach(([b, d], i) => {
    const y = 1.25 + i * 1.3;
    kart(s, 0.5, y, 9.0, 1.1);
    s.addShape(pres.shapes.OVAL, { x: 0.75, y: y + 0.33, w: 0.42, h: 0.42, fill: { color: [HEX.accent4, HEX.accent3, HEX.accent1][i] },
      line: { color: [HEX.accent4, HEX.accent3, HEX.accent1][i] } });
    T(s, b, { x: 1.4, y: y + 0.15, w: 2.6, h: 0.8, fontSize: 16, bold: true, fontFace: THEME.headFontFace, valign: "middle" });
    T(s, d, { x: 4.0, y: y + 0.15, w: 5.3, h: 0.8, fontSize: 14, color: HEX.dk2, valign: "middle" });
  });
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("yazıldı:", OUT);
})();
