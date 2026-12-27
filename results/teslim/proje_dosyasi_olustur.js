// Proje_Dosyasi.docx üretici (docx-js). Çalıştırma: NODE_PATH=<docx modülü> node results/teslim/proje_dosyasi_olustur.js
// Rakamlar sonuç dosyalarından alınır (kaynak dosyalar yorumlarda). İçindekiler sayfa numaraları ikinci geçişte
// results/teslim/toc_sayfalar.json dosyasından okunur (PDF'ten hesaplanır).
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, Footer, AlignmentType, PageNumber,
  WidthType, ShadingType, BorderStyle, LevelFormat, TabStopType, PageBreak, HeadingLevel, VerticalAlign,
} = require("docx");

const ROOT = path.resolve(__dirname, "..", "..");
const J = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), "utf8"));
const OUT = path.join(__dirname, "Proje_Dosyasi.docx");
const TOC = fs.existsSync(path.join(__dirname, "toc_sayfalar.json")) ? J("results/teslim/toc_sayfalar.json") : {};

const K4 = J("results/v5/kilitli4_sonuc.json");          // kilitli test 4 (tek seferlik)
const KUR = J("results/v5/v5_kural.json");               // seçilen model ve eşik
const SEC = J("results/v5/secim_v5.json");               // kalibrasyon seçim tablosu
const UNI = J("results/v5/univfd_dogrulama.json");       // UnivFD doğrulama ve karşılaştırma
const KAL = J("results/teslim/kalibrasyon_grup_oranlari.json");

const v = (x, d = 1) => x.toFixed(d).replace(".", ",");
const yz = (x, d = 1) => "%" + v(x * 100, d);
const FONT = "Times New Roman";

// ------------------------------------------------------------------ kaynaklar (hepsi Crossref/arXiv ile doğrulandı)
const KAYNAK = {
  ojha: 'U. Ojha, Y. Li ve Y. J. Lee, "Towards universal fake image detectors that generalize across generative models," IEEE/CVF CVPR, ss. 24480–24489, 2023. DOI: 10.1109/CVPR52729.2023.02345',
  wang: 'S.-Y. Wang, O. Wang, R. Zhang, A. Owens ve A. A. Efros, "CNN-generated images are surprisingly easy to spot... for now," IEEE/CVF CVPR, ss. 8692–8701, 2020. DOI: 10.1109/CVPR42600.2020.00872',
  genimage: 'M. Zhu ve ark., "GenImage: A million-scale benchmark for detecting AI-generated image," NeurIPS 2023, Datasets and Benchmarks Track. arXiv:2306.08571',
  commfor: 'J. Park ve A. Owens, "Community Forensics: Using thousands of generators to train fake image detectors," IEEE/CVF CVPR, ss. 8245–8257, 2025. DOI: 10.1109/CVPR52734.2025.00772',
  vision: 'D. Shullani, M. Fontani, M. Iuliani, O. Al Shaya ve A. Piva, "VISION: a video and image dataset for source identification," EURASIP Journal on Information Security, c. 2017, makale no. 15, 2017. DOI: 10.1186/s13635-017-0067-2',
  mllm: 'Z. Zhang, Y. Yu, D. Guan, C. Tian, D. Zhang ve Q. Zhu, "A benchmark dataset for MLLM-generated image detection: GPT Image2 & Nano Banana2," arXiv:2608.01258, 2026.',
  ren: 'S. Ren, Y. Zhou, X. Shen, K. Zewde, T. Duong ve ark., "How well are open sourced AI-generated image detection models out-of-the-box: A comprehensive benchmark study," arXiv:2602.07814, 2026.',
  openfake: 'V. Livernoche ve ark., "OpenFake: An open dataset and platform toward real-world deepfake detection," arXiv:2509.09495, 2025.',
  jpeg: 'P. Grommelt, L. Weiss, F.-J. Pfreundt ve J. Keuper, "Fake or JPEG? Revealing common biases in generated image detection datasets," arXiv:2403.17608, 2024.',
  geirhos: 'R. Geirhos, J.-H. Jacobsen, C. Michaelis, R. Zemel, W. Brendel, M. Bethge ve F. A. Wichmann, "Shortcut learning in deep neural networks," Nature Machine Intelligence, c. 2, s. 11, ss. 665–673, 2020. DOI: 10.1038/s42256-020-00257-z',
  delbracio: 'M. Delbracio, D. Kelly, M. S. Brown ve P. Milanfar, "Mobile computational photography: A tour," Annual Review of Vision Science, c. 7, s. 1, ss. 571–604, 2021. DOI: 10.1146/annurev-vision-093019-115521',
  cifake: 'J. J. Bird ve A. Lotfi, "CIFAKE: Image classification and explainable identification of AI-generated synthetic images," IEEE Access, c. 12, ss. 15642–15650, 2024. DOI: 10.1109/ACCESS.2024.3356122',
  clip: 'A. Radford, J. W. Kim ve ark., "Learning transferable visual models from natural language supervision," ICML, PMLR 139, ss. 8748–8763, 2021.',
  synthid: 'S. Gowal ve ark., "SynthID-Image: Image watermarking at internet scale," arXiv:2510.09263, 2025.',
  c2pa: 'C2PA, "C2PA implementation guidance" (ingredient ilişkileri: parentOf, componentOf, inputTo), sürüm 2.2, spec.c2pa.org/specifications (erişim: Aralık 2026).',
  hdrplus: 'S. W. Hasinoff, D. Sharlet, R. Geiss, A. Adams, J. T. Barron, F. Kainz, J. Chen ve M. Levoy, "Burst photography for high dynamic range and low-light imaging on mobile cameras," ACM Transactions on Graphics, c. 35, s. 6, ss. 1–12, 2016. DOI: 10.1145/2980179.2980254',
  beit: 'H. Bao, L. Dong, S. Piao ve F. Wei, "BEiT: BERT pre-training of image transformers," ICLR 2022. arXiv:2106.08254',
  polyak: 'B. T. Polyak ve A. B. Juditsky, "Acceleration of stochastic approximation by averaging," SIAM Journal on Control and Optimization, c. 30, s. 4, ss. 838–855, 1992. DOI: 10.1137/0330046',
  wiki: 'Wikimedia Commons, "Taken with …" telefon kategorileri, commons.wikimedia.org (dosya başına lisans ve yazar bilgisi projede kayıtlı; erişim: Aralık 2026).',
};
const SIRA = [];
function atif(metin) {
  return metin.replace(/\{([a-z0-9,]+)\}/g, (_, ks) => "[" + ks.split(",").map((k) => {
    if (!KAYNAK[k]) throw new Error("kaynak yok: " + k);
    if (!SIRA.includes(k)) SIRA.push(k);
    return SIRA.indexOf(k) + 1;
  }).join(", ") + "]");
}

// ------------------------------------------------------------------ biçim yardımcıları
function runs(metin, o = {}) {
  // **kalın** ve ~italik~ işaretleri (alt çizgi model adlarında kullanıldığı için italik işareti ~)
  const out = [];
  atif(metin).split(/(\*\*[^*]+\*\*|~[^~]+~)/).forEach((par) => {
    if (!par) return;
    if (par.startsWith("**")) out.push(new TextRun({ text: par.slice(2, -2), bold: true, font: FONT, size: o.size || 24 }));
    else if (par.startsWith("~") && par.endsWith("~") && par.length > 2) out.push(new TextRun({ text: par.slice(1, -1), italics: true, font: FONT, size: o.size || 24 }));
    else out.push(new TextRun({ text: par, font: FONT, size: o.size || 24, bold: o.bold, italics: o.italics }));
  });
  return out;
}
const P = (m, o = {}) => new Paragraph({ children: runs(m, o), alignment: o.align || AlignmentType.JUSTIFIED,
  spacing: { after: o.after ?? 120, line: 300 }, indent: o.indent, keepNext: o.keepNext });
const MADDE = (m) => new Paragraph({ children: runs(m), numbering: { reference: "madde", level: 0 },
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 300 } });
const NUMARA = (m, ref) => new Paragraph({ children: runs(m), numbering: { reference: ref, level: 0 },
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 300 } });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t })], pageBreakBefore: true });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: t })] });
const YAZI = (t) => new Paragraph({ children: runs(t, { size: 20 }), alignment: AlignmentType.CENTER, spacing: { before: 60, after: 200 } });
const TYAZI = (t) => new Paragraph({ children: runs(t, { size: 20 }), alignment: AlignmentType.LEFT, spacing: { before: 120, after: 60 }, keepNext: true });

const KENAR = { style: BorderStyle.SINGLE, size: 4, color: "999999" };
const KENARLAR = { top: KENAR, bottom: KENAR, left: KENAR, right: KENAR };
function tablo(basliklar, satirlar, gen) {
  const W = gen.reduce((a, b) => a + b, 0);
  const hucre = (t, i, bas) => new TableCell({
    width: { size: gen[i], type: WidthType.DXA }, borders: KENARLAR, verticalAlign: VerticalAlign.CENTER,
    shading: bas ? { fill: "E7ECF2", type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 50, bottom: 50, left: 90, right: 90 },
    children: [new Paragraph({ children: runs(String(t), { size: 19, bold: bas }), alignment: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER })],
  });
  return new Table({
    width: { size: W, type: WidthType.DXA }, columnWidths: gen,
    rows: [new TableRow({ tableHeader: true, children: basliklar.map((t, i) => hucre(t, i, true)) }),
      ...satirlar.map((s) => new TableRow({ cantSplit: true, children: s.map((t, i) => hucre(t, i, false)) }))],
  });
}
function sekil(dosya, genCm) {
  const yol = path.join(ROOT, dosya);
  const b = fs.readFileSync(yol);
  const w = b.readUInt32BE(16), h = b.readUInt32BE(20); // PNG başlığı
  const px = genCm / 2.54 * 96;
  return new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120 },
    children: [new ImageRun({ type: "png", data: b, transformation: { width: Math.round(px), height: Math.round(px * h / w) },
      altText: { title: path.basename(dosya), description: path.basename(dosya), name: path.basename(dosya) } })] });
}

// ------------------------------------------------------------------ içerik
const g5 = K4.genel.v5, g4 = K4.genel.v4A, es = K4.eslesik;
const sec = SEC.tablo, m336 = sec[KUR.model];
const uni = UNI.ayni_ornek, uniR = uni["univfd_resmi_centercrop224_0.5"], v4u = uni["v4A_esik_0.0814"];
const bigganAuc = UNI.resmi_centercrop224.genimage.BigGAN.auc;
const gr = KAL.gruplar;

const kapak = [
  new Paragraph({ spacing: { before: 2200 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "PROJE DOSYASI", font: FONT, size: 28, bold: true, color: "4A5568" })] }),
  new Paragraph({ spacing: { before: 400, after: 200 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Deepfake Görüntü Tespiti – GenAI", font: FONT, size: 48, bold: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 1400 }, children: [new TextRun({ text: "Yapay zekâ ile üretilmiş görsellerin gerçek fotoğraflardan ayırt edilmesi ve ön kayıtlı kilitli testlerle dürüst değerlendirme", font: FONT, size: 26, italics: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: [new TextRun({ text: "Hazırlayanlar", font: FONT, size: 24, bold: true })] }),
  ...["İkra Aydoğan", "Zeynep Aksu", "Zafer Büyükyavuz"].map((n) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 }, children: [new TextRun({ text: n, font: FONT, size: 26 })] })),
  new Paragraph({ spacing: { before: 1200, after: 100 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Ders: ", font: FONT, size: 24, bold: true }), new TextRun({ text: "Çoklu Ortam", font: FONT, size: 24 })] }),
  new Paragraph({ spacing: { after: 100 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Öğretim üyesi: ", font: FONT, size: 24, bold: true }), new TextRun({ text: "Türker Tuncer", font: FONT, size: 24 })] }),
  new Paragraph({ spacing: { after: 100 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Tarih: ", font: FONT, size: 24, bold: true }), new TextRun({ text: "16 Aralık 2026", font: FONT, size: 24 })] }),
];

const TOC_GIR = [
  ["1. Giriş", 0], ["1.1. Problem ve önemi", 1], ["1.2. Kapsam", 1], ["1.3. Katkıların özeti", 1],
  ["2. Literatür Taraması", 0], ["2.1. Genelleme için tasarlanmış dedektörler", 1], ["2.2. Veri setleri ve kıyaslama çalışmaları", 1],
  ["2.3. En yeni üreticilerde yayımlanmış sonuçlar", 1], ["2.4. Kısayollar, telefon görüntü işleme ve köken bilgisi", 1],
  ["3. Literatür Boşluğu", 0], ["4. Özgün Değer", 0],
  ["5. Yöntem", 0], ["5.1. Veri ve lisanslar", 1], ["5.2. Cihaz ve üretici bazlı bölme", 1], ["5.3. Model ve eğitim", 1],
  ["5.4. Ön işleme, 9 parça ortalaması ve kısayol önlemleri", 1], ["5.5. Kalibrasyon ve eşik seçimi", 1], ["5.6. Kilitli test tasarımı", 1],
  ["5.7. Demo uygulaması", 1],
  ["6. Sonuç", 0], ["6.1. Kilitli test sonuçları", 1], ["6.2. Kilitli test 4 ayrıntıları", 1], ["6.3. Yayımlanmış dedektörlerle karşılaştırma", 1],
  ["6.4. Değerlendirme", 1], ["6.5. Sınırlılıklar", 1], ["6.6. Gelecek çalışmalar", 1],
  ["Kaynakça", 0], ["Ek: Yapay Zekâ Kullanım Beyanı", 0],
];
const icindekiler = [
  new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: [new TextRun("İçindekiler")], outlineLevel: undefined }),
  ...TOC_GIR.map(([t, l]) => new Paragraph({
    tabStops: [{ type: TabStopType.RIGHT, position: 9070, leader: "dot" }], indent: { left: l ? 400 : 0 }, spacing: { after: l ? 40 : 80, before: l ? 0 : 80 },
    children: [new TextRun({ text: t, font: FONT, size: l ? 22 : 24, bold: !l }), new TextRun({ text: "\t" + (TOC[t] ?? "…"), font: FONT, size: l ? 22 : 24, bold: !l })],
  })),
];

// ---- 1. Giriş
const giris = [
  H1("1. Giriş"),
  H2("1.1. Problem ve önemi"),
  P("Metinden görsel üreten modeller ve çok kipli büyük dil modelleri (Gemini, ChatGPT/GPT Image, Midjourney, FLUX vb.) bugün sıradan bir kullanıcının telefonundan birkaç saniyede fotoğraf gerçekliğinde görüntü üretmesini mümkün kılmaktadır. Bu görseller sahte haber, dolandırıcılık ve itibar zedeleme amaçlı içeriklerde kullanılabildiği için, bir görselin gerçek bir kamerayla mı çekildiğini yoksa yapay zekâ ile mi üretildiğini kestiren otomatik dedektörlere ihtiyaç vardır. Ancak literatürde yüksek doğruluk bildiren dedektörlerin, eğitimde görmedikleri yeni üreticilerde ve gerçek dünya koşullarında belirgin biçimde zayıfladığı tekrar tekrar gösterilmiştir {ren,mllm}."),
  P("Bu çalışmanın çıkış noktası da böyle bir gözlemdir: projenin ilk aşamasında CIFAKE {cifake} veri setinde eğitilen modeller kendi test setlerinde %97,4–98,5 doğruluğa ulaşmış, fakat tarafımızca bir telefonla çekilen gerçek bir fotoğrafa yaklaşık %99 puanla “yapay” demiştir. Aynı kaynaktan gelen test verisindeki başarının gerçek dünyaya ne ölçüde aktarıldığı sorusu, projenin bütün sonraki aşamalarını belirlemiştir."),
  H2("1.2. Kapsam"),
  P("Çalışma, tek bir görselin bütününün gerçek bir fotoğraf mı yoksa tamamen yapay zekâ ile üretilmiş bir görsel mi olduğunu ayırt etmeye odaklanır. Kısmi düzenlemeler (nesne silme, yüz değiştirme, üretken doldurma), videolar ve yüz odaklı deepfake'ler kapsam dışıdır. Hedef kullanım senaryosu, günümüz telefonlarıyla çekilmiş fotoğraflar ile telefonda Gemini/ChatGPT gibi uygulamalarla üretilip kaydedilmiş görsellerin ayrılmasıdır. Proje beş aşamada yürütülmüştür; bu belgede ağırlıklı olarak son model (5. aşama, CLIP ViT-L/14, 336 piksel giriş) ve dört kilitli testin sonuçları anlatılmaktadır."),
  H2("1.3. Katkıların özeti"),
  MADDE("**Ön kayıtlı değerlendirme:** Her aşamada model seçimi, eşik ve analiz planı test verisi görülmeden yazılmış, SHA-256 özetleriyle dondurulmuş ve test setleri yalnızca bir kez çalıştırılmıştır (dört kilitli test)."),
  MADDE("**Kısayol ve sızıntı denetimi:** Görsel boyutu ve JPEG sıkıştırması gibi sınıfla ilişkili kısayollar ölçülmüş ve sınıftan bağımsız işlemlerle bastırılmış; test setleri SHA-256, algısal özet ve C2PA köken kayıtlarıyla eğitim verisine karşı denetlenmiştir."),
  MADDE("**Gerçek dünya testi:** Son model, dört telefonla çekilmiş 117 gerçek fotoğraf ve aynı sahneler için tarafımızca üretilmiş 76 yeni Gemini/ChatGPT görselinden oluşan kilitli test 4'te bir kez ölçülmüştür. Model gerçeklerin " + yz(g5.gercek_dogru.oran) + "'ünü doğru bilmiş, yapayların ise " + yz(g5.yakalama.oran) + "'ünü yakalayabilmiştir."),
  MADDE("**Dürüst raporlama:** Önceden konan hedefler sağlanmamış ve bu durum gizlenmeden raporlanmıştır. Sonuç, en yeni üreticilerde yayımlanmış dedektör sonuçlarıyla birlikte yorumlanmıştır."),
  MADDE("**Çalışır demo:** Sonuçları ve sınırlılıkları açıkça gösteren, internet bağlantısı gerektirmeyen bir Gradio arayüzü geliştirilmiştir."),
];

// ---- 2. Literatür
const literatur = [
  H1("2. Literatür Taraması"),
  P("Bu bölümde yapay zekâ üretimi görsel tespiti üzerine dedektörler, veri setleri ve kıyaslama (benchmark) çalışmaları özetlenmiştir. Akademik kaynakların tamamı Crossref ya da arXiv kayıtlarıyla doğrulanmıştır (C2PA belirtimi ve Wikimedia Commons web kaynağıdır); doğrulanamayan kaynaklar ve rakamlar (örneğin ticari dedektörlere ait, hakemli bir kaynağı bulunamayan oranlar) belgeye alınmamıştır."),
  H2("2.1. Genelleme için tasarlanmış dedektörler"),
  P("Wang ve ark. {wang}, yalnızca tek bir GAN (ProGAN) görselleriyle eğitilen bir ResNet sınıflandırıcısının, bulanıklaştırma ve JPEG artırımıyla birlikte başka GAN mimarilerine de şaşırtıcı ölçüde genelleşebildiğini göstermiş; ancak başlıktaki “şimdilik” (for now) vurgusuyla bu durumun yeni üretici aileleriyle değişebileceği uyarısını yapmıştır. Ojha ve ark. {ojha} (UnivFD), eğitilmiş bir sınıflandırıcı yerine büyük ölçekli görsel-dil modeli CLIP'in {clip} donmuş özellik uzayında basit bir doğrusal sınıflandırıcı kullanmanın, eğitimde görülmeyen difüzyon modellerine genellemeyi belirgin biçimde artırdığını raporlamıştır. Bu bulgu, bu projede de CLIP tabanlı bir omurga seçilmesinin temel gerekçesidir."),
  P("Park ve Owens {commfor} (Community Forensics), az sayıda üretici yerine topluluk tarafından paylaşılmış binlerce farklı üretici modelin görselleriyle eğitimin, görülmemiş üreticilere genellemeyi iyileştirdiğini göstermiştir. Bu çalışmanın ticari üreticilerden oluşan alt kümesi projenin 4. ve 5. aşamalarında eğitim verisi olarak kullanılmıştır."),
  H2("2.2. Veri setleri ve kıyaslama çalışmaları"),
  P("GenImage {genimage}, ImageNet sınıfları üzerinde sekiz farklı üreticiden (Midjourney, Stable Diffusion, ADM, BigGAN vb.) yaklaşık bir milyon görselden oluşan büyük ölçekli bir kıyaslama setidir ve üreticiler arası genellemenin ölçülmesinde yaygın biçimde kullanılmaktadır. CIFAKE {cifake}, CIFAR-10 gerçek görselleri ile Stable Diffusion v1.4 ile üretilmiş 32×32 piksellik görsellerden oluşur; düşük çözünürlüğü nedeniyle günümüz fotoğraflarını temsil etmez. OpenFake {openfake}, siyasi ve toplumsal açıdan hassas içerikler için gerçek fotoğrafları ticari ve açık kaynaklı çok sayıda güncel üreticinin çıktılarıyla eşleştiren ve “doğada” dolaşan görselleri de içeren güncel bir veri setidir."),
  P("Gerçek fotoğraf tarafında VISION {vision}, 35 farklı akıllı telefon ve tabletten alınmış görsel ve videolardan oluşan, kaynak cihaz tanıma için hazırlanmış bir veri setidir ve aynı görsellerin WhatsApp ve Facebook üzerinden paylaşılmış sürümlerini de içerir. Google'ın HDR+ seti {hdrplus}, telefonlarda kullanılan çoklu kare (burst) fotoğrafçılık hattının çıktılarını sağlar."),
  H2("2.3. En yeni üreticilerde yayımlanmış sonuçlar"),
  P("Ren ve ark. {ren}, açık kaynaklı 16 tespit yönteminin 23 hazır eğitilmiş sürümünü, 291 üreticiyi kapsayan 12 veri setinde (yaklaşık 2,6 milyon görsel) hiçbir ek eğitim yapmadan karşılaştırmıştır. Çalışmaya göre en iyi dedektör (Community-Forensics) veri setleri genelinde ortalama %75,0, en kötüsü %37,5 doğruluğa ulaşmış; **Flux Dev, Firefly v4 ve Midjourney v7 gibi güncel ticari üreticilerde bütün yöntemlerin ortalama tespit doğruluğu yalnızca %18–30** olmuştur. Aynı çalışmada en zor veri setlerinden biri Nano-banana (Gemini'nin görsel üreticisi) olmuş, bu sette dedektörlerin ortalama doğruluğu %44,6'da kalmıştır; en iyi dedektör de en yeni ticari üreticilerde %35–42 düzeyine inmiştir. Yazarlar, yayımlanmış kıyaslama başarısının gerçek dünya senaryolarına nadiren aktarıldığı sonucuna varmıştır."),
  P("Zhang ve ark. {mllm}, GPT Image 2 ve Nano Banana 2 ile üretilmiş görsellerden (her biri 726 gerçek ve 726 yapay) bir kıyaslama seti oluşturmuştur. Dört güncel dedektör (LTD, PGC, GAPL, IAPL) geleneksel UFD ve GenImage setlerinde %90,6–98,3 doğruluğa ulaşırken bu yeni sette GPT Image 2'de %57,21–82,52, Nano Banana 2'de %72,25–81,14 doğrulukta kalmıştır. Yazarlar, dedektörlerin hem gerçek görsellerde yanlış pozitif hem de üretilmiş görsellerde yanlış negatif hatalarının arttığını (örneğin bir yöntemde GPT Image 2 doku görsellerinde %61,1 yanlış negatif oranı) bildirmiştir. Proje kapsamında aynı setin yapay görselleri eğitim ve kalibrasyonda kullanılmıştır."),
  H2("2.4. Kısayollar, telefon görüntü işleme ve köken bilgisi"),
  P("Geirhos ve ark. {geirhos}, derin ağların görevle ilgisiz ama eğitim verisinde etiketle ilişkili ipuçlarını (kısayolları) öğrenme eğilimini tanımlamıştır. Grommelt ve ark. {jpeg}, yaygın yapay görsel tespit veri setlerinde gerçek ve yapay görsellerin JPEG sıkıştırması ve görsel boyutu bakımından sistematik olarak farklı olduğunu, dedektörlerin bu farkları öğrenebildiğini göstermiştir. Telefon kameraları ise çoklu kare birleştirme, gürültü giderme ve keskinleştirme gibi yoğun hesaplamalı işlemler uygular {delbracio,hdrplus}; bu da “temiz ve keskin görüntü = yapay” türünden kısayolların günümüz telefon fotoğraflarında yanlış alarmlara yol açabileceği anlamına gelir."),
  P("Köken bilgisi tarafında C2PA standardı {c2pa}, bir dosyanın üretim ve düzenleme geçmişini imzalı manifestlerle kaydeder; Google ise Gemini görsellerine görünmez SynthID filigranı ekler {synthid}. Bu meta veriler kolayca silinebildiğinden piksel tabanlı tespitin yerini tutmaz, ancak bu projede test setlerinin kökenini denetlemek için kullanılmıştır."),
];

// ---- 3. Boşluk
const bosluk = [
  H1("3. Literatür Boşluğu"),
  P("Tarafımızca incelenen çalışmalar üç noktada açık bir boşluk bırakmaktadır:"),
  NUMARA("**En yeni üreticilere genelleme çözülmemiştir.** Yayımlanmış dedektörler, eğitildikleri ya da benzer kaynaklardan gelen kıyaslama setlerinde %90'ın üzerinde doğruluk bildirmekte; ancak en yeni ticari üreticilerde ortalama doğruluk %18–30'a {ren}, Gemini'nin Nano-banana setinde %44,6'ya {ren}, GPT Image 2'de %57–83 aralığına {mllm} düşmektedir. Üreticiler aylar içinde yenilendiğinden, sabit bir eğitim setiyle elde edilen başarı hızla eskimektedir.", "bosluk"),
  NUMARA("**Telefonda üretilen ve kaydedilen görseller temsil edilmemektedir.** Kıyaslama setlerindeki yapay görseller çoğunlukla üreticinin web arayüzünden ya da API'sinden doğrudan alınan PNG/JPEG dosyalarıdır. Oysa gerçek kullanımda görseller telefonda üretilir, uygulamanın yeniden boyutlandırma ve sıkıştırma zincirinden geçer, gerçek fotoğraflar da telefonun hesaplamalı fotoğrafçılık hattından gelir {delbracio}. Bu koşulda iki sınıf arasındaki biçim farkları azalır ve dedektörün dayandığı ipuçları değişir; boyut ve sıkıştırma kısayolları {jpeg} ise sonuçları ayrıca şişirebilir.", "bosluk"),
  NUMARA("**Kalibrasyon başarısının görülmemiş veriye taşınıp taşınmadığı nadiren dürüstçe sınanmaktadır.** Pek çok çalışmada model ve eşik, sonuçların raporlandığı test verisine bakılarak seçilmekte; test seti birden çok kez kullanılmakta ya da eğitim verisiyle kopya/sızıntı denetimi raporlanmamaktadır. Ren ve ark. {ren} de yayımlanmış başarının gerçek dünyaya nadiren aktarıldığını vurgulamıştır. Önceden kaydedilmiş bir plana göre, dondurulmuş bir modelin, yeni telefonlar ve yeni üreticilerle tek seferlik sınanması tarafımızca incelenen çalışmalarda yaygın değildir.", "bosluk"),
  P("Bu proje, söz konusu boşluğu kapatacak bir dedektör iddiasında bulunmamaktadır. Amaç, sınırlı kaynaklarla eğitilmiş güncel bir CLIP tabanlı dedektörün kalibrasyondaki başarısının, telefonla çekilmiş gerçek fotoğraflara ve telefonda üretilmiş en yeni Gemini/ChatGPT görsellerine ne ölçüde taşındığını titiz ve tekrarlanabilir bir protokolle ölçmektir."),
];

// ---- 4. Özgün değer
const ozgun = [
  H1("4. Özgün Değer"),
  P("Projenin asıl katkısı yeni bir mimari değil, **değerlendirmenin titizliğidir**. Tipik bir öğrenci ya da uygulama projesinde veri rastgele eğitim/test olarak bölünür, en iyi model ve eşik test sonuçlarına bakılarak seçilir ve aynı test setinde yüksek bir doğruluk raporlanır. Bu çalışmanın ilk aşaması da böyle başlamış ve %98 doğruluk elde etmiş, ancak gerçek bir telefon fotoğrafında başarısız olmuştur. Sonraki aşamalarda aşağıdaki önlemler uygulanmıştır:"),
  MADDE("**Ön kayıt ve SHA-256 dondurma:** Her aşamanın protokolü (veri, bölme, aday modeller, seçim kuralı, hedefler ve kilitli testin analiz planı) eğitimden ya da testten önce yazılmış, metin dosyasının SHA-256 özeti kaydedilmiştir. Seçilen modelin ağırlık dosyası, kural dosyası (eşik 0,18) ve test setindeki 193 dosyanın her biri de testten önce SHA-256 ile sabitlenmiş; test betiği çalışmadan önce bu özetleri yeniden doğrulamıştır. Plandaki her sapma, testten önce yazılan ve yine özetlenen eklerle kayda geçirilmiştir."),
  MADDE("**Tek seferlik kilitli testler:** Dört kilitli test setinin hiçbiri eğitim, eşik ya da model seçiminde kullanılmamış; her biri yalnızca bir kez çalıştırılmış ve çalıştırıldığı bir kayıt dosyasıyla işaretlenmiştir. Test sonucuna göre model, eşik ya da bant değiştirilmemiştir. Kullanılmış bir test seti sonraki aşamada eğitim verisine katıldığında artık bağımsız test sayılmamış ve yeni bir kilitli set toplanmıştır."),
  MADDE("**Kopya ve sızıntı kontrolleri:** Test dosyaları SHA-256 ve algısal özetlerle (dHash/pHash) bütün eğitim ve kalibrasyon verisine karşı denetlenmiştir. Kilitli test 4'te ayrıca yapay görsellerin testteki gerçek fotoğraflardan türetilip türetilmediği kırpma ve aynalamaya dayanıklı özetlerle ve korelasyonla sınanmış, C2PA kayıtlarında girdi görseli kullanımına işaret eden “inputTo” ilişkisi aranmıştır."),
  MADDE("**Kısayol kontrolleri:** Görselin içeriğine hiç bakmadan yalnızca boyut bilgisiyle OpenFake'te %99,4 dengeli doğruluk elde edilebildiği gösterilmiş; bu nedenle bütün görsellere sınıftan bağımsız küçültme ve JPEG sıkıştırma uygulanmıştır. Seçilen modelin puanlarının görselin yeniden sıkıştırılması, küçültülmesi, PNG'ye çevrilmesi ya da büyütülmesiyle değişmediği ayrı bir boyut kontrolüyle doğrulanmıştır (ortalama mutlak fark en çok 0,014)."),
  MADDE("**Cihaz bazlı bölme ve görülmemiş telefonlar:** Gerçek fotoğraflar rastgele değil telefon modeline göre bölünmüştür; eğitim ve kalibrasyonda ortak cihaz yoktur ve kilitli testlerdeki telefonlar mümkün olduğunca hiçbir aşamada görülmemiştir."),
  MADDE("**Belirsizliğin raporlanması ve karşılaştırma:** Oranlar Wilson, dengeli doğruluk ve AUC bootstrap güven aralıklarıyla verilmiş; yeni model önceki modelle aynı sette eşli McNemar testiyle karşılaştırılmıştır."),
  P("Bu önlemlerin bedeli, sonuçların “daha kötü” görünmesidir: kilitli test 4'te önceden konan iki hedef de sağlanmamıştır. Ancak bu sonuç, kontrolsüz bir test setinde raporlanacak %98'lik bir doğruluktan çok daha bilgilendiricidir ve Bölüm 6.3'te görüldüğü gibi en yeni üreticilerde yayımlanmış bağımsız sonuçlarla uyumludur. Projenin özgün değeri, zayıf bir sonucu güvenilir ve tekrarlanabilir bir bulguya dönüştüren bu değerlendirme düzeneğidir."),
];

// ---- 5. Yöntem
const veriSatir = [
  ["OpenFake {openfake} (Kaggle 20K alt kümesi ve Hugging Face sürümü)", "CC BY-NC 4.0 (HF kartı)", "Gerçek ve yapay; eğitim ve kalibrasyon"],
  ["VISION {vision}: 35 cihaz", "CC BY-SA 4.0", "Gerçek; cihaz bazlı bölme, WhatsApp/Facebook sürümleri yalnızca kalibrasyonda"],
  ["HDR+ {hdrplus}", "veri setinin kendi koşulları", "Gerçek; Nexus 5/5X kalibrasyonda"],
  ["Wikimedia Commons {wiki}: “Taken with …” telefon kategorileri", "dosya başına CC BY-SA 4.0 / CC BY 4.0 / CC0", "Gerçek; 2022 ve sonrası telefonlar (eğitim 594, kalibrasyon 263)"],
  ["Community Forensics {commfor}, ticari alt küme (11 üretici)", "CC BY 4.0", "Yapay; yalnızca eğitim (6.563)"],
  ["MLLM görsel tespiti seti {mllm}: Nano Banana 2, GPT Image 2, Qwen Image 2.1, FLUX.2", "Apache-2.0", "Yalnızca yapaylar (eğitim 2.873, kalibrasyon 1.458)"],
  ["Proje içi telefon seti (Galaxy A17; Gemini, DALL·E 3, ChatGPT)", "proje içi", "Yalnızca kalibrasyon"],
  ["Kilitli test 2 ve 3'ün gerçekleri; kilitli test 2'nin 52 Gemini görseli", "proje içi", "Testten sonra eğitim/kalibrasyon (Gemini'ler yalnızca kalibrasyon)"],
];
const yontem = [
  H1("5. Yöntem"),
  H2("5.1. Veri ve lisanslar"),
  P("Son modelin verisi, aşamalar boyunca biriktirilmiş ve kopya kontrolünden sonra 38.053 satırlık bir manifestte toplanmıştır: 30.717 eğitim, 7.336 kalibrasyon görseli. Kullanılan kaynaklar ve lisansları Tablo 1'de verilmiştir. Kimin hazırladığı belli olmayan küçük Hugging Face setleri eğitime, eşik ve model seçimine alınmamış; yalnızca ek değerlendirme amacıyla raporlanmıştır. MLLM setinin gerçek görselleri yapaylardan çok daha küçük JPEG dosyaları olduğundan, sınıfla ilişkili bir boyut kısayolu yaratmamak için bu setten yalnızca yapaylar alınmıştır."),
  TYAZI("**Tablo 1.** Son modelde kullanılan veri kaynakları ve lisansları"),
  tablo(["Kaynak", "Lisans", "Kullanım"], veriSatir, [3900, 2172, 3000]),
  P("", { after: 60 }),
  H2("5.2. Cihaz ve üretici bazlı bölme"),
  P("Gerçek fotoğraflar telefon modeline göre bölünmüştür: 267 cihaz modelinin 182'si eğitimde, 85'i kalibrasyondadır ve iki taraf arasında ortak cihaz yoktur. Çıkış yılı 2022 ve sonrası olan modeller “günümüz telefonu” sayılmıştır (eğitimde 50 model ve 580 fotoğraf, kalibrasyonda 35 model ve 454 fotoğraf). Yapay tarafta kalibrasyon, eğitimde görülmemiş üreticileri (OpenFake'in Hugging Face üreticileri, Qwen Image 2.1, FLUX.2), güncel Gemini/ChatGPT ailesini ve OpenFake doğrulama yapaylarını ayrı gruplar olarak içerir. Böylece eşik, eğitimde görülmemiş telefon ve üreticiler üzerinde seçilir."),
  H2("5.3. Model ve eğitim"),
  P("Omurga, CLIP {clip} ön eğitimli ViT-L/14 modelinin 336 piksel girişli sürümüdür (timm: ~" + KUR.arch + "~). Modelin son 8 transformer bloğu ve sınıflandırma başlığı ince ayarlanmış, diğer katmanlar dondurulmuştur. Eğitimde katman bazlı öğrenme oranı düşüşü (0,85) {beit}, 1,5·10⁻⁵ öğrenme oranı, 8 epoch, ağırlıkların üstel hareketli ortalaması (EMA, 0,999) {polyak} ve 0,1 ağırlık sönümü kullanılmıştır. Günümüz telefon gerçekleri ×3, güncel üretici yapayları ×2 ağırlıkla örneklenmiştir. Sınıflar dengelenmiş, kısa kenarı 512 pikselden küçük görseller iki sınıftan da çıkarılmıştır. Ayrıca iki sınıfa da eşit olasılıkla uygulanan bir “düşük çözünürlük zinciri” artırması (%30 olasılıkla 0,4–0,8 oranında küçültme, JPEG 75–95 ile kaydetme ve eski boyuta büyütme) eklenmiştir; amaç telefonda kaydedilmiş görsellerin biçimini iki sınıfta da göstermektir."),
  P("Dokuz aday model önceden sıralanmış ve hepsi eğitilmiştir: son 4 blok (base), son 8 blok, EMA'lı sürüm, ağırlıklandırmalı sürüm, iki ek tohum, üç tohumun puan ortalaması (topluluk), düşük çözünürlük artırması kapalı ablasyon ve 336 giriş. Tablo 2'de adayların kalibrasyon ana ölçütü verilmiştir. Önceden yazılan seçim kuralına göre ana ölçütü en yüksek aday olan 336 girişli model (" + v(m336.ana, 3) + ") seçilmiştir. Aynı tarifin üç tohumu arasında ana ölçüt 0,915–0,927 aralığında oynamıştır; adaylar arasındaki farkların çoğu bu oynamadan küçüktür."),
  TYAZI("**Tablo 2.** Aday modellerin kalibrasyon sonuçları (model ve eşik bu veriyle seçildiğinden değerler iyimserdir)"),
  tablo(["Aday", "Ana ölçüt", "Günümüz gerçek", "Gemini/ChatGPT yakalama", "AUC"],
    [["base (son 4 blok)", "v5_base"], ["b8 (son 8 blok)", "v5_b8"], ["b8 + EMA", "v5_b8_ema"], ["b8 + EMA + ağırlık", "v5_b8_ema_w"],
      ["tohum 1", "v5_b8_ema_w_s1"], ["tohum 2", "v5_b8_ema_w_s2"], ["E3 topluluğu", "E3_v5_b8_ema_w"], ["ablasyon (artırma kapalı)", "v5_b8_ema_w_nolr"],
      ["**336 giriş (seçilen)**", "v5_b8_ema_w_r336"]].map(([ad, k]) => [ad, v(sec[k].ana, 3), v(sec[k].modern_gercek, 3), v(sec[k].guncel_yakalama, 3), v(sec[k].auc, 3)]),
    [3072, 1500, 1500, 1700, 1300]),
  P("", { after: 60 }),
  H2("5.4. Ön işleme, 9 parça ortalaması ve kısayol önlemleri"),
  P("Değerlendirmede her görsel, sınıfından bağımsız olarak aynı zincirden geçer: EXIF yönü düzeltilir, kısa kenar 768 piksele indirilip JPEG 97 ile kaydedilir, ardından kısa kenar 672 piksele indirilip JPEG 90 ile yeniden sıkıştırılır. Bu işlem PNG/JPEG/HEIF biçim farkını ve görsel boyutunu büyük ölçüde siler. Görselden 3×3 düzeninde dokuz adet 336×336 parça alınır; model her parçaya ayrı bir yapay puanı (sigmoid çıktısı) verir ve görselin puanı dokuz parçanın ortalamasıdır. Bu sayede model görselin tamamını küçültmek yerine özgün çözünürlüğe yakın ayrıntılara bakar ve tek bir parçadaki hatanın etkisi azalır."),
  P("Projenin 2. aşamasında, görselin içeriği hiç kullanılmadan yalnızca piksel boyutu ve dosya bilgisiyle OpenFake doğrulama setinde %99,4 dengeli doğruluk elde edilebildiği gösterilmişti. Bu bulgu üzerine eğitimde de sınıftan bağımsız rastgele küçültme ve JPEG sıkıştırma uygulanmış, her aday modelin puanlarının görselin yeniden sıkıştırılmış, küçültülmüş, PNG'ye çevrilmiş ve 2 kat büyütülmüş kopyalarında değişmediği denetlenmiştir. Seçilen modelde ortalama mutlak puan farkı en çok 0,014'tür."),
  H2("5.5. Kalibrasyon ve eşik seçimi"),
  P("İki hedef, kilitli test 4'ten önce yazılmıştır: **H1:** günümüz telefonlarıyla çekilmiş gerçek fotoğraflarda gerçek doğruluğu ≥ 0,90; **H2:** yeni Gemini/ChatGPT görsellerinde yakalama ≥ 0,85. Eşik t*, kalibrasyonda iki hedefin aynı anda en iyi sağlandığı nokta olarak seçilmiştir: min(R_M(t) − 0,90; C_GC(t) − 0,85) en büyük yapılır. Burada R_M günümüz telefonlarının cihaz başına eşit ağırlıklı gerçek doğruluğu, C_GC Gemini/ChatGPT ailesindeki alt grupların ortalama yakalamasıdır. Seçilen modelde t* = " + v(KUR.esik, 2) + " bulunmuş; kalibrasyonda günümüz gerçek doğruluğu " + v(m336.modern_gercek, 3) + ", Gemini/ChatGPT yakalaması " + v(m336.guncel_yakalama, 3) + " ve AUC " + v(m336.auc, 3) + " olmuştur. Bu değerler model ve eşik aynı veriyle seçildiği için iyimserdir. Nitekim telefonda kaydedilmiş alt gruplarda yakalama belirgin biçimde düşüktü: proje telefon setindeki 24 Gemini/ChatGPT görselinde 0,542, kilitli test 2'nin 52 Gemini görselinde 0,750."),
  H2("5.6. Kilitli test tasarımı"),
  P("Projede dört kilitli test yapılmıştır. Her biri bir önceki aşamanın modelini, o aşamada hiç kullanılmamış yeni bir setle bir kez ölçer:"),
  MADDE("**Kilitli test 1 (2. aşama, ResNet-18):** 51 gerçek telefon fotoğrafı ve bunlarla eşleştirilmiş 51 Gemini görseli."),
  MADDE("**Kilitli test 2 (3. aşama, CLIP ViT-L/14 son 4 blok):** eğitimde hiç bulunmayan iki Xiaomi telefondan 52 gerçek fotoğraf ve 52 Gemini görseli. C2PA kaydında girdi görseli kullanıldığını gösteren 5 Gemini görseli testten önce yeniden ürettirilmiştir."),
  MADDE("**Kilitli test 3 (4. aşama):** üç yeni telefondan (iPhone 17, Redmi Note 13 Pro 5G, Redmi Note 8) 354 gerçek fotoğraf. Sette yapay görsel bulunmadığından yalnızca gerçek tarafı ölçmüştür."),
  MADDE("**Kilitli test 4 (5. aşama):** dört telefondan (Galaxy A15 39, Galaxy S23 Ultra 38, Galaxy S24+ 33, iPhone 13 7) 117 gerçek fotoğraf ve bu fotoğrafların önizlemelerine bakılarak yazılmış isteklerle, girdi görseli yüklenmeden tarafımızca üretilmiş 76 yapay görsel (70 Gemini, 6 ChatGPT). Birincil ölçüt dengeli doğruluktur; gerçek doğruluğu, yakalama, AUC, telefon ve üretici tabloları ve önceki model (v4 A) ile eşli karşılaştırma planda önceden tanımlanmıştır."),
  P("Kilitli test 4'te model çalıştırılmadan önce şu kontroller yapılmıştır: iki Drive klasöründen inen 122 gerçek fotoğraftan 5'i dışlanmıştır (WhatsApp adı taşıyan 2 dosya, Samsung'un yapay zekâ düzenleme kaydını taşıyan 1 fotoğraf ve 2 algısal kopya). Kalan 117 fotoğraf ve 76 yapay görsel, kilitli test 1–3'ün, telefon setlerinin ve son modelin bütün eğitim ve kalibrasyon dosyalarının 38.921 özetiyle karşılaştırılmış, çakışma bulunmamıştır. Yapay görsellerin testteki gerçeklerden türetilip türetilmediği ayrıca denetlenmiş; gevşek eşiği aşan 3 çift gözle incelenmiş ve yalnızca tema benzerliği olduğu görülmüştür. C2PA kayıtlarında 70 Gemini görselinde bulunan “parentOf” bileşen kayıtlarının Gemini'nin kendi üretim zincirine ait olduğu (dış bağlantı yok, girdi görseli işareti olan “inputTo” yok) belirlenmiş ve bu karar testten önce protokol ekine yazılmıştır. ChatGPT kotası dolduğu için üreticiler dengesiz kalmış; bu nedenle analiz “yapay” sınıfı üzerinden yapılmış, üretici yalnızca betimleyici alt grup olarak raporlanmıştır."),
  H2("5.7. Demo uygulaması"),
  P("Model, Gradio ile yazılmış bir web arayüzünde sunulmaktadır (Şekil 1). Kullanıcı bir görsel yükler; görsel testteki zincirle küçültülür, 9 parçaya ayrı puan verilir ve ortalama puan resmi eşikle (0,18) karşılaştırılır. Sonuç büyük, renkli bir kartta gösterilir: yeşil “Gerçek fotoğraf”, kırmızı “Yapay zekâ üretimi”; eşiğin hemen çevresinde (0,16–0,20) gri “Belirsiz”. Bu şerit yalnızca gösterim içindir ve hiçbir ölçüte girmez. Sayfada kilitli test 4'ün gerçek rakamları ve “en yeni Gemini görsellerinde sınırlı” uyarısı yer alır. Uygulama internet bağlantısı olmadan çalışır; bozuk, desteklenmeyen ya da çok büyük dosyalarda çökmeden Türkçe hata mesajı verir. Örnek görseller kilitli setlerden değil, kalibrasyon verisinden seçilmiştir; bunlardan biri modelin kaçırdığı bir Gemini görselidir ve sınırı göstermek için bilerek eklenmiştir."),
  sekil("results/teslim/demo_ekran.png", 11.5),
  YAZI("**Şekil 1.** Demo arayüzü: GPT Image 1.5 ile üretilmiş bir görsel “Yapay zekâ üretimi” (94,0/100) olarak sınıflandırılmış; alt kısımda 9 parçanın puanları ve kilitli test 4 uyarısı görülmektedir."),
];

// ---- 6. Sonuç
const tel = K4.telefon_uretici;
const telSatir = [["Samsung Galaxy S24+", "33"], ["Samsung Galaxy A15", "39"], ["Samsung Galaxy S23 Ultra", "38"], ["Apple iPhone 13", "7"]]
  .map(([t, n]) => [t, n, "gerçek doğruluğu", v(tel[t].v5.gercek_dogru.oran, 3), v(tel[t].v4A.gercek_dogru.oran, 3)]);
const uretSatir = [["Gemini", "70"], ["ChatGPT", "6"]].map(([t, n]) => [t + (t === "ChatGPT" ? " (betimleyici)" : ""), n, "yakalama", v(tel[t].v5.yakalama.oran, 3), v(tel[t].v4A.yakalama.oran, 3)]);
const ci = (a) => "[" + v(a[0], 3) + "; " + v(a[1], 3) + "]";
const sonuc = [
  H1("6. Sonuç"),
  H2("6.1. Kilitli test sonuçları"),
  P("Tablo 3, dört kilitli testin özetini verir. Rakamlar her testin tek seferlik sonuç dosyalarından alınmıştır. İlk iki testte modeller Gemini görsellerinin tamamını yakalamış, fakat gerçek telefon fotoğraflarının büyük çoğunluğuna da “yapay” demiştir; AUC'nin yüksek olması, modellerin iki sınıfı sıralayabildiğini ama kalibrasyonda seçilen eşiğin yeni telefonlara taşınmadığını göstermiştir. 4. aşamada gerçek doğruluğu %72,9'a çıkmış, 5. aşamada ise gerçek tarafı %86,3'e yükselirken yeni yapay görsellerde yakalama %51,3'e düşmüştür."),
  TYAZI("**Tablo 3.** Kilitli testlerin özeti (her test bir kez çalıştırılmıştır)"),
  tablo(["Test (model)", "Gerçek doğruluğu", "Yakalama", "Dengeli doğruluk", "AUC"], [
    ["Kilitli test 1 (2. aşama, ResNet-18)", "9/51", "51/51", "%58,8", "0,931"],
    ["Kilitli test 2 (3. aşama, CLIP L/14 son 4 blok)", "7/52", "52/52", "%56,7", "0,937"],
    ["Kilitli test 3 (4. aşama, v4 A; yalnızca gerçek)", "258/354 = %72,9", "ölçülmedi", "–", "–"],
    ["**Kilitli test 4 (5. aşama, v5)**", g5.gercek_dogru.k + "/117 = " + yz(g5.gercek_dogru.oran), g5.yakalama.k + "/76 = " + yz(g5.yakalama.oran), yz(g5.dengeli), v(g5.auc, 3)],
  ], [3472, 1700, 1300, 1400, 1200]),
  P("", { after: 60 }),
  H2("6.2. Kilitli test 4 ayrıntıları"),
  P("Tablo 4'te kilitli test 4'ün genel sonuçları, önceki aşamanın modeliyle (v4 A) birlikte verilmiştir. Son model gerçek fotoğrafların " + g5.gercek_dogru.k + "'ine (" + yz(g5.gercek_dogru.oran) + ") “gerçek” demiş, yapay görsellerin ise yalnızca " + g5.yakalama.k + "'unu (" + yz(g5.yakalama.oran) + ") yakalamıştır. Önceden konan iki hedef de (H1 ≥ 0,90, H2 ≥ 0,85) sağlanmamıştır. Eşli karşılaştırmada son model gerçeklerde " + es.gercek.v5_dogru_v4A_yanlis + " fotoğrafı daha doğru, " + es.gercek.v5_yanlis_v4A_dogru + " fotoğrafı daha yanlış (McNemar kesin p = " + v(es.gercek.mcnemar_kesin_p, 3) + "), yapaylarda " + es.yapay.v5_dogru_v4A_yanlis + " görseli daha doğru, " + es.yapay.v5_yanlis_v4A_dogru + " görseli daha yanlış (p = " + v(es.yapay.mcnemar_kesin_p, 3) + ") sınıflandırmıştır; iki model arasında anlamlı bir fark yoktur."),
  TYAZI("**Tablo 4.** Kilitli test 4: genel sonuçlar (köşeli parantezde %95 aralık: oranlar için Wilson, dengeli doğruluk ve AUC için bootstrap)"),
  tablo(["Model ve eşik", "Gerçek doğruluğu (H1 ≥ 0,90)", "Yakalama (H2 ≥ 0,85)", "Dengeli doğruluk", "AUC"], [
    ["v5 (" + KUR.model + "), eşik 0,18", g5.gercek_dogru.k + "/117 = " + v(g5.gercek_dogru.oran, 3) + " " + ci(g5.gercek_dogru.wilson), g5.yakalama.k + "/76 = " + v(g5.yakalama.oran, 3) + " " + ci(g5.yakalama.wilson), v(g5.dengeli, 3) + " " + ci(g5.dengeli_bootstrap_95), v(g5.auc, 3) + " " + ci(g5.auc_bootstrap_95)],
    ["v4 A (v4_l14_l4), eşik 0,081", g4.gercek_dogru.k + "/117 = " + v(g4.gercek_dogru.oran, 3) + " " + ci(g4.gercek_dogru.wilson), g4.yakalama.k + "/76 = " + v(g4.yakalama.oran, 3) + " " + ci(g4.yakalama.wilson), v(g4.dengeli, 3) + " " + ci(g4.dengeli_bootstrap_95), v(g4.auc, 3) + " " + ci(g4.auc_bootstrap_95)],
  ], [2272, 1900, 1800, 1600, 1500]),
  P("", { after: 60 }),
  TYAZI("**Tablo 5.** Kilitli test 4: telefon ve üretici bazında sonuçlar"),
  tablo(["Telefon / üretici", "n", "Ölçü", "v5", "v4 A"], [...telSatir, ...uretSatir], [3172, 800, 2100, 1500, 1500]),
  P("", { after: 60 }),
  P("Son model her telefonda önceki modelden biraz daha iyi gerçek doğruluğu vermiştir; telefon modeli eğitimde görülmüş (Galaxy A15) ve görülmemiş telefonlar arasında belirgin bir fark yoktur. Gemini görsellerinde ise önceki model daha çok yakalamıştır. Şekil 2'deki puan dağılımı, yapay görsellerin önemli bir kısmının gerçek fotoğraflarla aynı düşük puan bölgesinde kaldığını göstermektedir. AUC'nin kalibrasyondaki " + v(m336.auc, 3) + " değerinden " + v(g5.auc, 3) + " düzeyine inmesi, sorunun yalnızca eşikte değil modelin bu yeni görselleri gerçeklerden ayırma gücünde olduğunu gösterir; test sonrasında yapılan ve kararlara girmeyen açıklayıcı bir eşik taramasında iki hedefi birlikte sağlayan bir eşik bulunmamıştır."),
  sekil("results/v5/sekil13_kilitli4_puan_dagilimi.png", 14),
  YAZI("**Şekil 2.** Kilitli test 4: gerçek ve yapay görsellerin puan dağılımı (logit ekseni). Dikey çizgiler eşikleri, gri alanlar belirsiz bantları gösterir."),
  H2("6.3. Yayımlanmış dedektörlerle karşılaştırma"),
  P("Kilitli test 4'teki yakalama oranı, en yeni üreticilerde bağımsız olarak ölçülmüş yayımlanmış sonuçlarla birlikte okunmalıdır (Tablo 6). Veri setleri, ölçütler ve görsellerin elde edilme biçimi farklı olduğundan bu doğrudan bir sıralama değildir; ancak sonucumuzun alanın bugünkü durumuyla uyumlu olduğunu göstermektedir. Ayrıca UnivFD {ojha} yazarların yayımladığı ağırlıklar ve resmî ön işlemiyle tarafımızca çalıştırılmıştır: tasarlandığı türden bir GAN'da (GenImage BigGAN) AUC " + v(bigganAuc, 3) + " verirken, 4. aşama kalibrasyon setinden sabit tohumla seçilen aynı 400 gerçek ve 400 yapay görselde AUC " + v(uniR.auc, 3) + " ve dengeli doğruluk " + v(uniR.dengeli, 3) + " vermiştir; aynı örneklerde bizim 4. aşama modelimiz " + v(v4u.dengeli, 3) + " dengeli doğruluğa ulaşmıştır. Bu karşılaştırma bizim modelimiz lehine adil değildir, çünkü modelimiz benzer kaynaklarla eğitilmiş ve eşiği bu sette seçilmiştir; yine de güncel üreticilerle eğitilmemiş genel amaçlı bir dedektörün yeni üreticileri ayırt edemediğini göstermektedir."),
  TYAZI("**Tablo 6.** En yeni üreticilerde yayımlanmış sonuçlar ve bu proje"),
  tablo(["Çalışma ve ayar", "Görsel türü", "Sonuç"], [
    ["Ren ve ark. {ren}: 16 yöntem, ek eğitim yok", "Flux Dev, Firefly v4, Midjourney v7", "Ortalama tespit doğruluğu %18–30"],
    ["Ren ve ark. {ren}", "Nano-banana (Gemini)", "Dedektörlerin ortalama doğruluğu %44,6"],
    ["Ren ve ark. {ren}: en iyi dedektör (Community-Forensics)", "En yeni ticari üreticiler", "%35–42 (tüm setlerde ortalama %75,0)"],
    ["Zhang ve ark. {mllm}: 4 güncel dedektör", "GPT Image 2 / Nano Banana 2 (gerçek + yapay)", "Doğruluk %57,2–82,5 / %72,3–81,1 (UFD ve GenImage'de %90,6–98,3)"],
    ["UnivFD {ojha}, tarafımızca, resmî ağırlıklar", "4. aşama kalibrasyonundan 400 + 400 görsel", "AUC " + v(uniR.auc, 3) + ", dengeli doğruluk " + v(uniR.dengeli, 3)],
    ["**Bu proje (v5), kilitli test 4**", "Telefonda üretilmiş 70 Gemini + 6 ChatGPT; 117 gerçek", "Yakalama " + yz(g5.yakalama.oran) + " (Gemini " + yz(tel.Gemini.v5.yakalama.oran) + "); gerçek doğruluğu " + yz(g5.gercek_dogru.oran) + "; dengeli " + yz(g5.dengeli)],
  ], [3272, 2700, 3100]),
  P("", { after: 60 }),
  H2("6.4. Değerlendirme"),
  P("Proje sonunda elde edilen model, kalibrasyonda iki hedefi de geçmiş, ancak önceden kaydedilmiş tek seferlik testte bu başarıyı yeni telefonda üretilmiş Gemini görsellerine taşıyamamıştır. Bu durumun bir uyarı işareti kalibrasyonda vardı: telefonla kaydedilmiş Gemini/ChatGPT alt gruplarında yakalama ortalamanın belirgin biçimde altındaydı ve aile ortalamasını web kaynaklı alt gruplar yükseltiyordu (ör. proje telefon setindeki Gemini görsellerinde " + gr.gemini.yakalanan + "/" + gr.gemini.n + ", OpenFake'in GPT Image 1.5 görsellerinde " + gr["hf_gpt-image-1.5"].yakalanan + "/" + gr["hf_gpt-image-1.5"].n + "). Kilitli test 4'ün yapayları, gerçek fotoğraflara benzeyen gündelik sahneler için telefonda üretilmiştir; bu, kalibrasyondaki yapaylardan daha zor ve gerçeklere daha yakın bir dağılımdır."),
  P("Bu sonuç bir başarısızlık olarak değil, bir bulgu olarak değerlendirilmelidir: **aynı kaynaktan gelen doğrulama ya da kalibrasyon verisindeki yüksek başarı, en yeni üreticilerin telefonda üretilmiş görsellerinde aynı başarı anlamına gelmemektedir.** Bu bulgu, Ren ve ark. {ren} ile Zhang ve ark.'nın {mllm} bağımsız kıyaslamalarıyla uyumludur. Ön kayıt ve tek seferlik test olmasaydı, aynı model kalibrasyon sonuçlarıyla (%90,9 gerçek, %86,4 yakalama, AUC 0,987) “hedefleri sağlayan” bir model olarak raporlanabilirdi."),
  H2("6.5. Sınırlılıklar"),
  MADDE("**Küçük ve dengesiz test seti:** Kilitli test 4'te 76 yapay görselin 70'i Gemini, 6'sı ChatGPT'dir; ChatGPT sonucu yalnızca betimleyicidir. 117 gerçek fotoğraf dört telefondan ve iki kişi klasöründen, 76 yapay görsel tek kişinin isteklerinden gelir; iPhone 13 sonucu yalnızca 7 fotoğrafa dayanır. Fotoğraflar bağımsız olmadıkları için güven aralıkları belirsizliği olduğundan az gösterebilir."),
  MADDE("**Küçültme oranı:** Ön işlem bütün görselleri aynı kısa kenara indirdiğinden kilitli test 4'te gerçek fotoğraflar yaklaşık 3,4–4,6 kat, Gemini görselleri 2,3–2,6 kat, ChatGPT görselleri 1,4–1,6 kat küçültülmektedir. Bu farkın etkisi ayrıca sınanmamıştır."),
  MADDE("**Kullanılmış testler:** Kilitli test 2 ve 3'ün gerçekleri son aşamada eğitim ve kalibrasyon verisine katıldığından, bu testlerin sonuçları yalnızca kendi aşamalarının sonucudur."),
  MADDE("**Kapsam:** Model kısmi düzenlemeleri, videoları ve internetten indirilmiş küçük boyutlu görselleri güvenilir biçimde değerlendirmek için eğitilmemiştir. Gösterilen puan bir olasılık değildir."),
  MADDE("**Kalibrasyon iyimserliği:** Dokuz aday aynı kalibrasyon setinde karşılaştırıldığından seçilen modelin kalibrasyon değerleri bir ölçüde iyimserdir."),
  H2("6.6. Gelecek çalışmalar"),
  MADDE("Kalibrasyon ve eğitim verisinin, telefonda üretilip kaydedilmiş en yeni Gemini/ChatGPT görselleriyle ve gündelik sahnelerle güçlendirilmesi."),
  MADDE("Farklı kişilerden ve daha çok telefondan, üreticiler arasında dengeli yeni bir kilitli test toplanması."),
  MADDE("Piksel tabanlı tespitin C2PA ve SynthID gibi köken bilgileriyle birleştirilmesi; ancak bu bilgilerin silinebileceği göz önünde tutulmalıdır."),
  MADDE("Az örnekli uyarlama ile yeni bir üretici çıktığında modelin hızla güncellenmesi ve her güncellemenin yine ön kayıtlı bir testle ölçülmesi."),
];

function kaynakca() {
  return [H1("Kaynakça"), ...SIRA.map((k, i) => new Paragraph({ indent: { left: 567, hanging: 567 }, spacing: { after: 100, line: 276 }, alignment: AlignmentType.LEFT,
    children: [new TextRun({ text: `[${i + 1}]\t`, font: FONT, size: 22 }), new TextRun({ text: KAYNAK[k], font: FONT, size: 22 })],
    tabStops: [{ type: TabStopType.LEFT, position: 567 }] }))];
}
const ek = [
  H1("Ek: Yapay Zekâ Kullanım Beyanı"),
  P("Bu projede kod geliştirme, deney, kontrol ve raporlama betikleri ile bu belgenin ve sunumun taslakları Claude (Anthropic) yardımıyla hazırlanmış ve çalıştırılmıştır. Projenin yönü, telefon fotoğraflarının toplanması, kilitli testler için Gemini ve ChatGPT ile yapay görsellerin üretilmesi, kilitli testlerin onaylanması ve çalıştırılma kararları tarafımızca verilmiştir. Bütün sonuçlar ve yorumlar tarafımızca gözden geçirilmiştir; sorumluluk bize aittir."),
];

// içerik sırası: atıf numaraları metindeki ilk geçişe göre verilir; kaynakça en son üretilir
const govde = [...giris, ...literatur, ...bosluk, ...ozgun, ...yontem, ...sonuc];
const doc = new Document({
  creator: "İkra Aydoğan, Zeynep Aksu, Zafer Büyükyavuz", title: "Deepfake Görüntü Tespiti – GenAI: Proje Dosyası",
  styles: {
    default: { document: { run: { font: FONT, size: 24 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 32, bold: true, font: FONT, color: "1F3A5F" }, paragraph: { spacing: { before: 120, after: 200 }, outlineLevel: 0, keepNext: true } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 26, bold: true, font: FONT, color: "1F3A5F" }, paragraph: { spacing: { before: 220, after: 100 }, outlineLevel: 1, keepNext: true } },
    ],
  },
  numbering: { config: [
    { reference: "madde", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 567, hanging: 283 } } } }] },
    { reference: "bosluk", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 567, hanging: 340 } } } }] },
  ] },
  sections: [
    { properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1417, bottom: 1417, left: 1417, right: 1417 } } }, children: kapak },
    { properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1417, bottom: 1417, left: 1417, right: 1417 }, pageNumbers: { start: 2 } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20 })] })] }) },
      children: [...icindekiler, ...govde, ...kaynakca(), ...ek] },
  ],
});
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(OUT, b); console.log("yazıldı:", OUT, "kaynak sayısı:", SIRA.length); });
